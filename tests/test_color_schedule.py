from datetime import datetime, timedelta, timezone
from unittest import TestCase

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, scheduled_kelvin


class ColorScheduleTests(TestCase):
    def test_guangdong_schedule_transitions_and_holds_across_midnight(self):
        for hour, minute, expected in (
            (0, 0, 3500), (6, 59, 3500), (7, 0, 3500), (7, 45, 4500),
            (8, 30, 5500), (10, 30, 5500), (11, 0, 6000), (12, 0, 6500),
            (17, 30, 6500), (18, 15, 5500), (19, 0, 4500),
            (21, 15, 4000), (22, 0, 3500), (23, 59, 3500),
        ):
            with self.subTest(hour=hour, minute=minute):
                local = datetime(2026, 12, 2, hour, minute)
                self.assertEqual(scheduled_kelvin(local, GUANGDONG_SCHEDULE), expected)

    def test_same_instant_uses_the_supplied_local_clock(self):
        utc = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)
        china = utc.astimezone(timezone(timedelta(hours=8)))
        self.assertEqual(scheduled_kelvin(china, GUANGDONG_SCHEDULE), 6500)
        self.assertEqual(scheduled_kelvin(utc, GUANGDONG_SCHEDULE), 3500)
