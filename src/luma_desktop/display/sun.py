"""Offline sunrise and sunset estimates from the public NOAA equations."""

import calendar
from datetime import date, datetime, time, timedelta, timezone
from math import acos, cos, degrees, pi, radians, sin


def solar_events(day: date, latitude: float, longitude: float) -> tuple[datetime, datetime] | None:
    year_days = 366 if calendar.isleap(day.year) else 365
    angle = 2 * pi * (day.timetuple().tm_yday - 1) / year_days
    equation = 229.18 * (
        .000075 + .001868 * cos(angle) - .032077 * sin(angle)
        - .014615 * cos(2 * angle) - .040849 * sin(2 * angle)
    )
    declination = (
        .006918 - .399912 * cos(angle) + .070257 * sin(angle)
        - .006758 * cos(2 * angle) + .000907 * sin(2 * angle)
        - .002697 * cos(3 * angle) + .00148 * sin(3 * angle)
    )
    lat = radians(latitude)
    denominator = cos(lat) * cos(declination)
    if abs(denominator) < 1e-8:
        return None
    cosine = (cos(radians(90.833)) - sin(lat) * sin(declination)) / denominator
    if not -1 <= cosine <= 1:
        return None
    offset = 4 * degrees(acos(cosine))
    noon = 720 - 4 * longitude - equation
    midnight = datetime.combine(day, time(), tzinfo=timezone.utc)
    return midnight + timedelta(minutes=noon - offset), midnight + timedelta(minutes=noon + offset)


def solar_kelvin(now: datetime, latitude: float, longitude: float) -> int | None:
    events = solar_events(now.date(), latitude, longitude)
    if events is None:
        return None
    sunrise, sunset = events
    sunrise_min = (now - sunrise).total_seconds() / 60
    sunset_min = (now - sunset).total_seconds() / 60
    if sunrise_min < -25:
        return 3500
    if sunrise_min < 25:
        return _blend(3500, 6500, (sunrise_min + 25) / 50)
    if sunset_min < -45:
        return 6500
    if sunset_min < 0:
        return _blend(6500, 4500, (sunset_min + 45) / 45)
    if sunset_min < 90:
        return _blend(4500, 3500, sunset_min / 90)
    return 3500


def _blend(start: int, end: int, progress: float) -> int:
    eased = progress * progress * (3 - 2 * progress)
    return round(start + (end - start) * eased)
