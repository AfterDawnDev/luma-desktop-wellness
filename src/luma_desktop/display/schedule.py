"""A daily colour schedule evaluated against the local wall clock."""

from datetime import datetime


Schedule = tuple[tuple[int, int, int], ...]
STAGE_NAMES = ("早晨", "白天", "傍晚", "夜间")
GUANGDONG_SCHEDULE: Schedule = (
    (7 * 60, 8 * 60 + 30, 5500),
    (10 * 60 + 30, 11 * 60 + 30, 6500),
    (17 * 60 + 30, 19 * 60, 4500),
    (20 * 60 + 30, 22 * 60, 3500),
)


def validate_schedule(schedule: Schedule) -> None:
    if type(schedule) is not tuple or len(schedule) != len(STAGE_NAMES):
        raise ValueError("作息色温需要四段时间。")
    previous_end = 0
    for stage in schedule:
        if type(stage) is not tuple or len(stage) != 3 or any(type(value) is not int for value in stage):
            raise ValueError("作息色温的时间或温度格式无效。")
        start, end, kelvin = stage
        if not previous_end <= start < end < 24 * 60:
            raise ValueError("四个渐变时段须按顺序排列，结束时间晚于开始时间且时段不重叠。")
        if not 2500 <= kelvin <= 6500:
            raise ValueError("作息色温的目标范围为 2500–6500 K。")
        previous_end = end


def blend_kelvin(start: int, end: int, progress: float) -> int:
    eased = progress * progress * (3 - 2 * progress)
    return round(start + (end - start) * eased)


def scheduled_kelvin(local: datetime, schedule: Schedule) -> int:
    return kelvin_at_minute(local.hour * 60 + local.minute, schedule)


def kelvin_at_minute(minute: int, schedule: Schedule) -> int:
    """Evaluate the display profile on a local day, including its level stretches."""
    previous = schedule[-1][2]
    for start, end, target in schedule:
        if minute < start:
            break
        if minute < end:
            return blend_kelvin(previous, target, (minute - start) / (end - start))
        previous = target
    return previous
