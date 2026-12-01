"""Reminder defaults and local work-hours rules."""

from dataclasses import dataclass
from datetime import datetime, time, timedelta


@dataclass(frozen=True)
class WorkHours:
    """Start is inclusive. End is exclusive. Equal times allow all day."""

    start: time = time(9, 0)
    end: time = time(22, 0)

    def __post_init__(self) -> None:
        if self.start.tzinfo is not None or self.end.tzinfo is not None:
            raise ValueError("Work hours must use local clock times")

    def contains(self, local_now: datetime) -> bool:
        current = local_now.time()
        if self.start == self.end:
            return True
        if self.start < self.end:
            return self.start <= current < self.end
        return current >= self.start or current < self.end


@dataclass(frozen=True)
class BreakPolicy:
    enabled: bool = True
    short_interval: timedelta = timedelta(minutes=20)
    short_duration: timedelta = timedelta(seconds=20)
    long_interval: timedelta = timedelta(hours=1)
    long_duration: timedelta = timedelta(minutes=5)

    def __post_init__(self) -> None:
        if not timedelta(0) < self.short_duration < self.short_interval:
            raise ValueError("Short break duration must be shorter than its interval")
        if not timedelta(0) < self.long_duration < self.long_interval:
            raise ValueError("Long break duration must be shorter than its interval")
        if self.long_interval < self.short_interval:
            raise ValueError("Long breaks cannot be scheduled more often than short breaks")


@dataclass(frozen=True)
class ActivityPolicy:
    """Stand-up and stretch prompts. Independent of breaks and hydration."""

    enabled: bool = True
    interval: timedelta = timedelta(minutes=50)

    def __post_init__(self) -> None:
        if self.interval <= timedelta(0):
            raise ValueError("Activity interval must be positive")


@dataclass(frozen=True)
class HydrationPolicy:
    enabled: bool = True
    interval: timedelta = timedelta(minutes=45)
    daily_goal: int = 8
    work_hours: WorkHours = WorkHours()

    def __post_init__(self) -> None:
        if self.interval <= timedelta(0):
            raise ValueError("Hydration interval must be positive")
        if type(self.daily_goal) is not int or self.daily_goal < 1:
            raise ValueError("Daily goal must be a positive whole number")
