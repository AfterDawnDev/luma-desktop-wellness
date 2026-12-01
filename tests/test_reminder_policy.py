from datetime import datetime, time, timedelta
from unittest import TestCase

from luma_desktop.reminders.policy import (
    ActivityPolicy, BreakPolicy, HydrationPolicy, WorkHours,
)
from luma_desktop.storage.preferences import ReminderPreferences


def local_time(hour: int, minute: int = 0) -> datetime:
    return datetime(2026, 11, 30, hour, minute)


class ReminderPolicyTests(TestCase):
    def test_requested_default_cadences(self):
        rests, water = BreakPolicy(), HydrationPolicy()
        self.assertEqual(rests.short_interval, timedelta(minutes=20))
        self.assertEqual(rests.short_duration, timedelta(seconds=20))
        self.assertEqual(rests.long_interval, timedelta(hours=1))
        self.assertEqual(rests.long_duration, timedelta(minutes=5))
        self.assertEqual(water.interval, timedelta(minutes=45))
        self.assertEqual(water.daily_goal, 8)

    def test_work_hours_accept_start_and_exclude_end(self):
        hours = HydrationPolicy().work_hours
        self.assertFalse(hours.contains(local_time(8, 59)))
        self.assertTrue(hours.contains(local_time(9)))
        self.assertTrue(hours.contains(local_time(21, 59)))
        self.assertFalse(hours.contains(local_time(22)))

    def test_work_hours_wrap_at_midnight(self):
        hours = WorkHours(time(22), time(6))
        self.assertTrue(hours.contains(local_time(23)))
        self.assertTrue(hours.contains(local_time(0)))
        self.assertFalse(hours.contains(local_time(6)))

    def test_equal_times_allow_all_day(self):
        self.assertTrue(WorkHours(time(0), time(0)).contains(local_time(12)))

    def test_rejects_invalid_intervals_and_goal(self):
        with self.assertRaises(ValueError):
            BreakPolicy(short_interval=timedelta(seconds=10))
        with self.assertRaises(ValueError):
            HydrationPolicy(interval=timedelta(0))
        with self.assertRaises(ValueError):
            HydrationPolicy(daily_goal=0)

    def test_activity_defaults_to_fifty_minutes(self):
        activity = ActivityPolicy()
        self.assertTrue(activity.enabled)
        self.assertEqual(activity.interval, timedelta(minutes=50))
        with self.assertRaises(ValueError):
            ActivityPolicy(interval=timedelta(0))

    def test_reminder_preferences_build_the_activity_rule(self):
        _, _, activity = ReminderPreferences(activity_minutes=30).policies()
        self.assertEqual(activity, ActivityPolicy(True, timedelta(minutes=30)))
        with self.assertRaises(ValueError):
            ReminderPreferences(activity_minutes=0).policies()
        with self.assertRaises(ValueError):
            ReminderPreferences(activity_enabled="yes").policies()
