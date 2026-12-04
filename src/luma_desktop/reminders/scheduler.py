"""One reminder state machine driven by elapsed time and a local calendar."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import StrEnum

from .policy import BreakPolicy, HydrationPolicy


class Kind(StrEnum):
    LONG_BREAK = "long_break"
    SHORT_BREAK = "short_break"
    HYDRATION = "hydration"
    ACTIVITY = "activity"  # Historical records only.


BREAK_KINDS = (Kind.LONG_BREAK, Kind.SHORT_BREAK)


class Action(StrEnum):
    COMPLETE = "complete"
    SKIP = "skip"
    SNOOZE = "snooze"


@dataclass
class _Cycle:
    duration: float
    remaining: float = field(init=False)
    pending: bool = False

    def __post_init__(self) -> None:
        self.remaining = self.duration

    @property
    def progress(self) -> float:
        return 1 - self.remaining / self.duration


@dataclass(frozen=True)
class Snapshot:
    pending: tuple[Kind, ...]
    seconds_to_break: int | None
    seconds_to_water: int | None
    resting: Kind | None
    rest_seconds: int
    break_progress: float = 0.0
    water_progress: float = 0.0


class ReminderScheduler:
    MERGE_DELAY = 8
    SNOOZE_SECONDS = 5 * 60
    IDLE_LIMIT = 2 * 60
    MAX_TICK_GAP = 15

    def __init__(self, breaks: BreakPolicy, water: HydrationPolicy) -> None:
        self.breaks = breaks
        self.water = water
        self.paused = False
        self._cycles = {kind: _Cycle(self._interval(kind)) for kind in (*BREAK_KINDS, Kind.HYDRATION)}
        self._last: tuple[float, float] | None = None
        self._waiting_since: float | None = None
        self._showing = False
        self._may_count = False
        self._water_hours = False
        self._can_prompt = False
        self._rest: tuple[Kind, float] | None = None
        self._now = 0.0

    def _interval(self, kind: Kind) -> float:
        if kind == Kind.HYDRATION:
            return self.water.interval.total_seconds()
        if kind == Kind.LONG_BREAK:
            return self.breaks.long_interval.total_seconds()
        return self.breaks.short_interval.total_seconds()

    def invalidate_sample(self) -> None:
        self._last = None
        self._waiting_since = None
        self._showing = False

    def configure(self, breaks: BreakPolicy, water: HydrationPolicy) -> None:
        if breaks != self.breaks:
            self.breaks = breaks
            for kind in BREAK_KINDS:
                self._cycles[kind] = _Cycle(self._interval(kind))
            self._rest = None
        if water != self.water:
            timing_changed = (
                water.enabled, water.interval, water.work_hours,
            ) != (self.water.enabled, self.water.interval, self.water.work_hours)
            self.water = water
            if timing_changed:
                self._cycles[Kind.HYDRATION] = _Cycle(self._interval(Kind.HYDRATION))

    def tick(
        self, monotonic: float, local: datetime, *, idle: float = 0, suppress: bool = False,
    ) -> Snapshot:
        wall = local.timestamp()
        elapsed = 0.0
        if self._last is not None:
            previous_mono, previous_wall = self._last
            gap = monotonic - previous_mono
            if 0 <= gap <= self.MAX_TICK_GAP and abs((wall - previous_wall) - gap) <= 5:
                elapsed = gap
        self._last = (monotonic, wall)
        self._now = monotonic
        counting = not self.paused and idle < self.IDLE_LIMIT
        credit = elapsed if counting and self._may_count else 0.0
        self._may_count = counting
        self._can_prompt = counting and not suppress
        in_hours = self.water.work_hours.contains(local)
        if not in_hours and self._water_hours:
            self._cycles[Kind.HYDRATION] = _Cycle(self._interval(Kind.HYDRATION))

        if self.breaks.enabled and self._rest is None:
            for kind in BREAK_KINDS:
                self._advance(kind, credit)
            if self._cycles[Kind.LONG_BREAK].pending:
                self._cycles[Kind.SHORT_BREAK] = _Cycle(self._interval(Kind.SHORT_BREAK))
        if self.water.enabled and in_hours and self._water_hours:
            self._advance(Kind.HYDRATION, credit)
        self._water_hours = in_hours

        if any(cycle.pending for cycle in self._cycles.values()):
            if not self._can_prompt:
                self._waiting_since = None
                self._showing = False
            elif self._waiting_since is None:
                self._waiting_since = monotonic
            elif monotonic - self._waiting_since >= self.MERGE_DELAY:
                self._showing = True
        else:
            self._waiting_since = None
            self._showing = False
        return self.snapshot()

    def _advance(self, kind: Kind, elapsed: float) -> None:
        cycle = self._cycles[kind]
        if not cycle.pending:
            cycle.remaining = max(0, cycle.remaining - elapsed)
            cycle.pending = cycle.remaining == 0

    def snapshot(self) -> Snapshot:
        pending = tuple(kind for kind, cycle in self._cycles.items() if cycle.pending)
        resting, end = self._rest or (None, self._now)
        if resting is not None:
            pending = tuple(kind for kind in pending if kind != resting)
        next_break = min((self._cycles[kind] for kind in BREAK_KINDS), key=lambda cycle: cycle.remaining)
        next_water = self._cycles[Kind.HYDRATION]
        rest_seconds = max(0, int(end - self._now + 0.999))
        break_progress = next_break.progress
        if resting is not None and self._can_prompt:
            break_progress = 1 - max(0, end - self._now) / self._rest_duration(resting)
        show = self._can_prompt and (self._showing or resting is not None)
        in_water_cycle = self.water.enabled and self._water_hours
        return Snapshot(
            pending if show else (),
            round(next_break.remaining) if self.breaks.enabled else None,
            round(next_water.remaining) if in_water_cycle else None,
            resting if self._can_prompt else None,
            rest_seconds,
            break_progress if self.breaks.enabled else 0.0,
            next_water.progress if in_water_cycle else 0.0,
        )

    def _rest_duration(self, kind: Kind) -> float:
        duration = self.breaks.long_duration if kind == Kind.LONG_BREAK else self.breaks.short_duration
        return duration.total_seconds()

    def start_rest(self, kind: Kind) -> bool:
        if (kind not in BREAK_KINDS or self._rest
                or kind not in self.snapshot().pending):
            return False
        self._rest = (kind, self._now + self._rest_duration(kind))
        return True

    def can_resolve(self, kind: Kind, action: Action) -> bool:
        state = self.snapshot()
        if kind == state.resting:
            return action != Action.COMPLETE or state.rest_seconds == 0
        breaks = kind in BREAK_KINDS
        return kind in state.pending and (not breaks or action != Action.COMPLETE)

    def resolve(self, kind: Kind, action: Action) -> None:
        if not self.can_resolve(kind, action):
            raise ValueError("No matching reminder action")
        seconds = self.SNOOZE_SECONDS if action == Action.SNOOZE else self._interval(kind)
        self._cycles[kind] = _Cycle(seconds)
        if kind == Kind.LONG_BREAK:
            self._cycles[Kind.SHORT_BREAK] = _Cycle(self._interval(Kind.SHORT_BREAK))
        if self._rest is not None and kind == self._rest[0]:
            self._rest = None
