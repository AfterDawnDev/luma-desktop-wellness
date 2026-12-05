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
    short_interval: timedelta = timedelta(minutes=30)
    short_duration: timedelta = timedelta(minutes=1)
    long_every: int = 0
    long_duration: timedelta = timedelta(minutes=1)
    work_hours: WorkHours = WorkHours()

    def __post_init__(self) -> None:
        if min(self.short_interval, self.short_duration, self.long_duration) <= timedelta(0):
            raise ValueError("休息间隔和时长必须大于零。")
        if type(self.long_every) is not int or self.long_every == 1 or self.long_every < 0:
            raise ValueError("长休息应安排在每轮第 2 次或之后。")
        if self.long_every and self.long_duration <= self.short_duration:
            raise ValueError("长休息要比普通休息更长。")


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
