from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PySide6.QtWidgets import QApplication

from luma_desktop.reminders.scheduler import Action, Kind
from luma_desktop.storage.history import DailyTotals, ReminderHistory
from luma_desktop.ui.insights_page import InsightsPage


BASE = datetime(2026, 12, 1, 10, tzinfo=timezone(timedelta(hours=8)))
_APP = None


def qt_app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
    return _APP


class DailyTotalsTests(TestCase):
    def test_daily_totals_count_completions_and_answered_prompts(self):
        with TemporaryDirectory() as directory:
            history = ReminderHistory(Path(directory) / "luma.db")
            try:
                history.record(Kind.HYDRATION, Action.COMPLETE, BASE)
                history.record(Kind.HYDRATION, Action.SNOOZE, BASE)
                history.record(Kind.ACTIVITY, Action.SKIP, BASE)
                history.record(Kind.SHORT_BREAK, Action.COMPLETE, BASE - timedelta(days=1))
                totals = history.daily_totals(BASE.date() - timedelta(days=6), BASE.date())
            finally:
                history.close()
        today = totals[BASE.date()]
        self.assertEqual(today.completed, {Kind.HYDRATION: 1})
        self.assertEqual(today.responded, {Kind.HYDRATION: 2, Kind.ACTIVITY: 1})
        self.assertAlmostEqual(today.completion_rate, 1 / 3)
        self.assertEqual(totals[(BASE - timedelta(days=1)).date()].completion_rate, 1.0)
        self.assertIsNone(DailyTotals().completion_rate)

    def test_range_leaves_out_days_beyond_the_window(self):
        with TemporaryDirectory() as directory:
            history = ReminderHistory(Path(directory) / "luma.db")
            try:
                history.record(Kind.HYDRATION, Action.COMPLETE, BASE)
                totals = history.daily_totals(
                    BASE.date() - timedelta(days=3), BASE.date() - timedelta(days=1),
                )
            finally:
                history.close()
        self.assertEqual(totals, {})


class InsightsPageTests(TestCase):
    def test_page_shows_today_totals_seven_rows_and_the_rate(self):
        qt_app()
        today = BASE.date()
        days = [(today - timedelta(days=offset), DailyTotals()) for offset in range(6, 0, -1)]
        days.append((today, DailyTotals(
            completed={Kind.HYDRATION: 2, Kind.SHORT_BREAK: 1, Kind.ACTIVITY: 1},
            responded={Kind.HYDRATION: 3, Kind.SHORT_BREAK: 1, Kind.ACTIVITY: 1},
        )))
        page = InsightsPage(lambda: days, lambda: 8)
        try:
            self.assertIn("休息 2 次", page.summary.text())
            self.assertIn("喝水 2/8 次", page.summary.text())
            self.assertEqual(page.days.columnCount(), 4)
            self.assertEqual(page.days.rowCount(), 7)
            self.assertEqual(page.days.item(6, 0).text(), "今天")
            self.assertEqual(page.days.item(5, 0).text(), "昨天")
            self.assertEqual(page.days.item(6, 1).text(), "2")
            self.assertEqual(page.days.item(6, 3).text(), "80%")
            self.assertEqual(page.days.item(0, 3).text(), "—")
            self.assertIn("完成 4 / 已响应 5", page.rate.text())
        finally:
            page.deleteLater()

    def test_page_reports_an_empty_state_without_records(self):
        qt_app()
        today = BASE.date()
        empty = [(today - timedelta(days=offset), DailyTotals()) for offset in range(6, -1, -1)]
        page = InsightsPage(lambda: empty, lambda: 8)
        try:
            self.assertIn("暂无记录", page.rate.text())
            self.assertEqual(page.days.rowCount(), 7)
            self.assertIn("喝水 0/8 次", page.summary.text())
        finally:
            page.deleteLater()
