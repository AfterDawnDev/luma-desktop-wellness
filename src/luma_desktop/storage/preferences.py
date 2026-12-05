"""Values stored in the optional reminder and display sections of config.json."""

from dataclasses import dataclass
from datetime import time, timedelta

from luma_desktop.display.schedule import (
    GUANGDONG_SCHEDULE, LOWEST_KELVIN, NEUTRAL_KELVIN, Schedule, validate_schedule,
)
from luma_desktop.reminders.policy import BreakPolicy, HydrationPolicy, WorkHours


@dataclass(frozen=True)
class ReminderPreferences:
    break_enabled: bool = True
    short_minutes: int = 30
    short_seconds: int = 60
    long_every: int = 0
    long_rest_seconds: int = 60
    water_enabled: bool = True
    water_minutes: int = 45
    daily_goal: int = 8
    work_start: str = "09:00"
    work_end: str = "22:00"
    water_all_day: bool = False
    break_start: str = "09:00"
    break_end: str = "22:00"
    break_all_day: bool = False

    def policies(self) -> tuple[BreakPolicy, HydrationPolicy]:
        flags = (self.break_enabled, self.water_enabled, self.water_all_day, self.break_all_day)
        if any(type(value) is not bool for value in flags):
            raise ValueError("提醒开关的格式无效。")
        for value, maximum in (
            (self.short_minutes, 240), (self.short_seconds, 600),
            (self.long_rest_seconds, 3600), (self.water_minutes, 240), (self.daily_goal, 99),
        ):
            if type(value) is not int or not 1 <= value <= maximum:
                raise ValueError("提醒间隔、时长或每日目标超出允许范围。")
        if type(self.long_every) is not int or not 0 <= self.long_every <= 99:
            raise ValueError("每轮休息次数超出允许范围。")
        return (
            BreakPolicy(
                self.break_enabled, timedelta(minutes=self.short_minutes),
                timedelta(seconds=self.short_seconds), self.long_every,
                timedelta(seconds=self.long_rest_seconds),
                _work_hours(self.break_start, self.break_end, self.break_all_day),
            ),
            HydrationPolicy(
                self.water_enabled, timedelta(minutes=self.water_minutes), self.daily_goal,
                _work_hours(self.work_start, self.work_end, self.water_all_day),
            ),
        )


def _work_hours(start: str, end: str, all_day: bool) -> WorkHours:
    opening, closing = _parse_time(start), _parse_time(end)
    return WorkHours(opening, opening if all_day else closing)


def _parse_time(value: object) -> time:
    if isinstance(value, str):
        try:
            clock = time.fromisoformat(value)
            if value == clock.isoformat(timespec="minutes") and clock.tzinfo is None:
                return clock
        except ValueError:
            pass
    raise ValueError("工作时段请填写 24 小时制时间，例如 09:00。")


@dataclass(frozen=True)
class DisplayPreferences:
    manual_kelvin: int = 4500
    min_kelvin: int = LOWEST_KELVIN
    max_kelvin: int = NEUTRAL_KELVIN
    automatic: bool = False
    latitude: float | None = None
    longitude: float | None = None
    dim_percent: int = 0
    work_time: bool = False
    schedule: Schedule = GUANGDONG_SCHEDULE

    def effective_kelvin(self, kelvin: int) -> int:
        return max(LOWEST_KELVIN, min(self.max_kelvin, max(self.min_kelvin, kelvin)))

    def validate(self) -> None:
        # Older settings may be warmer than the current controls allow.
        values = (self.min_kelvin, self.manual_kelvin, self.max_kelvin)
        if any(type(value) is not int for value in values) or not (
            2500 <= self.min_kelvin <= self.manual_kelvin <= self.max_kelvin <= NEUTRAL_KELVIN
        ):
            raise ValueError("色温范围为 2500–6500 K，手动值须在自定义范围内。")
        if type(self.dim_percent) is not int or not 0 <= self.dim_percent <= 60:
            raise ValueError("软件调暗幅度须在 0–60% 之间。")
        if type(self.automatic) is not bool or type(self.work_time) is not bool:
            raise ValueError("自动色温开关的格式无效。")
        if self.automatic and self.work_time:
            raise ValueError("请只选择一种自动色温模式。")
        validate_schedule(self.schedule)
        for value, limit in ((self.latitude, 90), (self.longitude, 180)):
            if value is None and not self.automatic:
                continue
            if type(value) not in (int, float) or not -limit <= value <= limit:
                raise ValueError("自动色温需要填写有效的纬度（±90）和经度（±180）。")
