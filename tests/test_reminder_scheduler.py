from dataclasses import replace
from datetime import datetime, time, timedelta, timezone
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase

from luma_desktop.platform.windows_events import system_event
from luma_desktop.reminders.policy import ActivityPolicy, BreakPolicy, HydrationPolicy, WorkHours
from luma_desktop.reminders.scheduler import Action, Kind, ReminderScheduler
from luma_desktop.storage.history import ReminderHistory


BASE = datetime(2026, 11, 30, 9, tzinfo=timezone(timedelta(hours=8)))


class SchedulerTests(TestCase):
    def setUp(self):
        self.breaks = BreakPolicy(
            short_interval=timedelta(seconds=10),
            short_duration=timedelta(seconds=2),
            long_interval=timedelta(seconds=30),
            long_duration=timedelta(seconds=5),
        )
        self.water = HydrationPolicy(interval=timedelta(seconds=10))
        self.scheduler = ReminderScheduler(self.breaks, self.water)

    def step(self, seconds, **kwargs):
        return self.scheduler.tick(seconds, BASE + timedelta(seconds=seconds), **kwargs)

    def test_simultaneous_due_reminders_share_one_priority_order(self):
        self.step(0)
        self.assertEqual(self.step(10).pending, ())
        self.assertEqual(self.step(17).pending, ())
        self.assertEqual(self.step(18).pending, (Kind.SHORT_BREAK, Kind.HYDRATION))
        self.assertEqual(self.step(30).pending, (Kind.LONG_BREAK, Kind.HYDRATION))

    def test_a_pending_break_needs_a_completed_rest_timer(self):
        self.step(0)
        self.step(10)
        self.step(18)
        self.assertFalse(self.scheduler.can_resolve(Kind.SHORT_BREAK, Action.COMPLETE))
        self.assertTrue(self.scheduler.start_rest(Kind.SHORT_BREAK))
        self.assertEqual(self.step(19).rest_seconds, 1)
        self.assertFalse(self.scheduler.can_resolve(Kind.SHORT_BREAK, Action.COMPLETE))
        self.assertEqual(self.step(20).rest_seconds, 0)
        self.scheduler.resolve(Kind.SHORT_BREAK, Action.COMPLETE)
        self.assertEqual(self.scheduler.snapshot().pending, (Kind.HYDRATION,))

    def test_snoozing_one_reminder_leaves_the_other_available(self):
        self.step(0)
        self.step(10)
        self.step(18)
        self.scheduler.resolve(Kind.HYDRATION, Action.SNOOZE)
        self.assertEqual(self.scheduler.snapshot().pending, (Kind.SHORT_BREAK,))
        self.assertEqual(self.scheduler.snapshot().seconds_to_water, 5 * 60)
        self.scheduler.resolve(Kind.SHORT_BREAK, Action.SKIP)
        self.assertEqual(self.scheduler.snapshot().seconds_to_break, 10)

    def test_work_counters_pause_while_away_without_catchup(self):
        self.step(0)
        self.assertEqual(self.step(5).seconds_to_water, 5)
        self.assertEqual(self.step(10, idle=120).seconds_to_water, 5)
        self.assertEqual(self.step(600, idle=600).pending, ())
        self.assertEqual(self.step(601).seconds_to_water, 5)
        self.assertEqual(self.step(603).seconds_to_water, 3)

    def test_fullscreen_defers_until_new_merge_window(self):
        self.step(0, suppress=True)
        self.step(10, suppress=True)
        self.assertEqual(self.step(18, suppress=True).pending, ())
        self.assertEqual(self.step(19).pending, ())
        self.assertEqual(self.step(27).pending, (Kind.SHORT_BREAK, Kind.HYDRATION))

    def test_large_sleep_gap_is_not_counted(self):
        self.step(0)
        self.step(4)
        state = self.step(3600)
        self.assertEqual(state.pending, ())
        self.assertEqual(state.seconds_to_water, 6)
        self.assertEqual(self.step(3601).seconds_to_water, 5)

    def test_clock_jump_is_not_counted(self):
        self.step(0)
        self.step(4)
        weekend = BASE + timedelta(days=2)
        state = self.scheduler.tick(7, weekend)
        self.assertEqual(state.seconds_to_water, 6)
        state = self.scheduler.tick(9, weekend + timedelta(seconds=2))
        self.assertEqual(state.seconds_to_water, 4)

    def test_invalidation_restarts_the_merge_window_after_resume(self):
        self.step(0)
        self.step(10)
        self.step(14)
        self.scheduler.invalidate_sample()
        self.assertEqual(self.step(17).pending, ())
        self.assertEqual(self.step(18).pending, ())
        self.assertEqual(self.step(25).pending, (Kind.SHORT_BREAK, Kind.HYDRATION))

    def test_hydration_window_closure_discards_yesterdays_prompt(self):
        limited = replace(self.water, work_hours=WorkHours(time(8), time(9, 0, 20)))
        self.scheduler.configure(self.breaks, limited)
        self.step(0)
        self.step(10)
        self.assertIn(Kind.HYDRATION, self.step(18).pending)
        self.assertNotIn(Kind.HYDRATION, self.step(20).pending)
        self.assertIsNone(self.scheduler.snapshot().seconds_to_water)
        state = self.scheduler.tick(30, BASE + timedelta(days=1))
        self.assertEqual(state.seconds_to_water, 10)

    def test_activity_uses_the_merge_window_and_completes_without_a_rest(self):
        activity = ActivityPolicy(True, timedelta(seconds=10))
        scheduler = ReminderScheduler(
            replace(self.breaks, enabled=False), replace(self.water, enabled=False), activity,
        )
        self.assertEqual(scheduler.tick(0, BASE).pending, ())
        self.assertEqual(scheduler.tick(10, BASE + timedelta(seconds=10)).pending, ())
        state = scheduler.tick(18, BASE + timedelta(seconds=18))
        self.assertEqual(state.pending, (Kind.ACTIVITY,))
        self.assertEqual(state.seconds_to_activity, 0)
        self.assertFalse(scheduler.start_rest(Kind.ACTIVITY))
        self.assertTrue(scheduler.can_resolve(Kind.ACTIVITY, Action.COMPLETE))
        scheduler.resolve(Kind.ACTIVITY, Action.COMPLETE)
        self.assertEqual(scheduler.snapshot().pending, ())
        self.assertEqual(scheduler.snapshot().seconds_to_activity, 10)

    def test_disabled_activity_stays_idle_and_hides_its_countdown(self):
        scheduler = ReminderScheduler(
            replace(self.breaks, enabled=False), replace(self.water, enabled=False),
            ActivityPolicy(False, timedelta(seconds=10)),
        )
        scheduler.tick(0, BASE)
        state = scheduler.tick(30, BASE + timedelta(seconds=30))
        self.assertEqual(state.pending, ())
        self.assertIsNone(state.seconds_to_activity)

    def test_configure_resets_the_activity_countdown(self):
        self.scheduler.tick(0, BASE)
        self.scheduler.tick(30, BASE + timedelta(seconds=30))
        self.scheduler.configure(
            self.breaks, self.water, ActivityPolicy(True, timedelta(seconds=45)),
        )
        self.assertEqual(self.scheduler.snapshot().seconds_to_activity, 45)


class HistoryTests(TestCase):
    def test_only_completions_count_and_survive_reopening_database(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "luma.db"
            history = ReminderHistory(path)
            try:
                history.record(Kind.HYDRATION, Action.COMPLETE, BASE)
                history.record(Kind.HYDRATION, Action.SNOOZE, BASE)
                history.record(Kind.SHORT_BREAK, Action.SKIP, BASE)
                history.record(Kind.LONG_BREAK, Action.COMPLETE, BASE + timedelta(days=1))
            finally:
                history.close()
            history = ReminderHistory(path)
            try:
                self.assertEqual(history.completed(BASE.date()), {Kind.HYDRATION: 1})
                self.assertEqual(
                    history.completed((BASE + timedelta(days=1)).date()),
                    {Kind.LONG_BREAK: 1},
                )
            finally:
                history.close()

    def test_future_database_version_is_preserved(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "luma.db"
            db = sqlite3.connect(path)
            db.execute("PRAGMA user_version = 99")
            db.close()
            with self.assertRaises(sqlite3.DatabaseError):
                ReminderHistory(path)
            db = sqlite3.connect(path)
            try:
                self.assertEqual(db.execute("PRAGMA user_version").fetchone(), (99,))
            finally:
                db.close()


class WindowsEventTranslationTests(TestCase):
    def test_power_and_clock_messages_translate_to_runtime_events(self):
        for message, parameter, expected in (
            (0x001E, 0, "clock"), (0x0218, 4, "suspend"), (0x0218, 7, "resume"),
            (0x0218, 18, "resume"), (0x0218, 10, None), (0x001A, 0, None),
        ):
            with self.subTest(message=message, parameter=parameter):
                self.assertEqual(system_event(message, parameter), expected)
