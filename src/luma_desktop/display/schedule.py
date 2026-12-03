"""A daily colour schedule evaluated against the local wall clock."""

from datetime import datetime


Schedule = tuple[tuple[int, int, int], ...]
STAGE_NAMES = ("早晨", "中午", "下午", "傍晚", "夜间")
LOWEST_KELVIN = 3500
NEUTRAL_KELVIN = 6500
GUANGDONG_SCHEDULE: Schedule = (
    (6 * 60 + 30, 8 * 60, 5200),
    (10 * 60 + 30, 11 * 60 + 30, NEUTRAL_KELVIN),
    (13 * 60 + 30, 14 * 60 + 30, 5800),
    (17 * 60, 18 * 60, 4500),
    (19 * 60, 20 * 60, 4000),
)


def validate_schedule(schedule: Schedule, *, stage_count: int = len(STAGE_NAMES)) -> None:
    if type(schedule) is not tuple or len(schedule) != stage_count:
        raise ValueError(f"作息色温需要 {stage_count} 个时段。")
    previous_end = 0
    for stage in schedule:
        if type(stage) is not tuple or len(stage) != 3 or any(type(value) is not int for value in stage):
            raise ValueError("作息色温的时间或温度格式无效。")
        start, end, kelvin = stage
        if not previous_end <= start < end < 24 * 60:
            raise ValueError("渐变时段须按顺序排列，结束时间晚于开始时间且时段不重叠。")
        if not 2500 <= kelvin <= 6500:
            raise ValueError("作息色温的目标范围为 2500–6500 K。")
        previous_end = end


def upgrade_schedule(schedule: Schedule) -> Schedule:
    """Keep the four old temperatures and introduce an afternoon target."""
    if len(schedule) != 4:
        return schedule
    validate_schedule(schedule, stage_count=4)
    morning, noon, evening, night = (kelvin for _, _, kelvin in schedule)
    temperatures = morning, noon, (noon + evening) // 2, evening, night
    return tuple((start, end, kelvin) for (start, end, _), kelvin in
                 zip(GUANGDONG_SCHEDULE, temperatures))


def blend_kelvin(start: int, end: int, progress: float) -> int:
    eased = progress * progress * (3 - 2 * progress)
    return round(start + (end - start) * eased)


def scheduled_kelvin(local: datetime, schedule: Schedule) -> int:
    minute = local.hour * 60 + local.minute
    previous = schedule[-1][2]
    for start, end, target in schedule:
        if minute < start:
            break
        if minute < end:
            return blend_kelvin(previous, target, (minute - start) / (end - start))
        previous = target
    return previous
