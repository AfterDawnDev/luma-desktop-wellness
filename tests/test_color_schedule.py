from datetime import datetime, timedelta, timezone
from unittest import TestCase

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, scheduled_kelvin


class ColorScheduleTests(TestCase):
    def test_guangdong_schedule_transitions_and_holds_across_midnight(self):
        for hour, minute, expected in (
            (0, 0, 4000), (6, 29, 4000), (6, 30, 4000), (7, 15, 4600),
            (8, 0, 5200), (10, 30, 5200), (11, 0, 5850), (12, 0, 6500),
            (14, 0, 6150), (14, 30, 5800), (17, 30, 5150),
            (18, 0, 4500), (19, 0, 4500), (19, 30, 4250),
            (20, 0, 4000), (23, 59, 4000),
        ):
            with self.subTest(hour=hour, minute=minute):
                local = datetime(2026, 12, 2, hour, minute)
                self.assertEqual(scheduled_kelvin(local, GUANGDONG_SCHEDULE), expected)

    def test_same_instant_uses_the_supplied_local_clock(self):
        utc = datetime(2026, 12, 2, 4, 0, tzinfo=timezone.utc)
        china = utc.astimezone(timezone(timedelta(hours=8)))
        self.assertEqual(scheduled_kelvin(china, GUANGDONG_SCHEDULE), 6500)
        self.assertEqual(scheduled_kelvin(utc, GUANGDONG_SCHEDULE), 4000)
