from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from luma_desktop.core.reminder_runtime import ReminderRuntime
from luma_desktop.reminders.scheduler import Action, Kind
from luma_desktop.storage.history import ReminderHistory
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.preferences import ReminderPreferences
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.reminder_popup import BREAK_PROMPTS
from luma_desktop.ui.window import MainWindow


class ReminderPopupTests(TestCase):
    def test_overview_counts_down_by_seconds_and_pauses_on_the_actual_scheduler(self):
        app = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            window = MainWindow(app_icon(), lambda: False)
            self.addCleanup(window.deleteLater)
            window.show()
            app.processEvents()
            start = datetime(2026, 12, 3, 12).astimezone()
            elapsed = 0
            runtime = ReminderRuntime(
                paths, ReminderPreferences(short_minutes=1), window, clock=lambda: elapsed,
                calendar=lambda: start + timedelta(seconds=elapsed),
                sample_attention=lambda: (0, False),
            )
            runtime.timer.stop()
            try:
                self.assertEqual(runtime.timer.interval(), 1000)
                self.assertEqual(window.overview.value("rest"), "01:00")
                elapsed = 1
                runtime.refresh()
                self.assertEqual(window.overview.value("rest"), "00:59")
                window.overview._hero_pause.click()
                elapsed = 9
                runtime.refresh()
                self.assertTrue(runtime.scheduler.paused)
                self.assertEqual(window.overview.value("rest"), "00:59")

                window.pause.click()
                elapsed = 10
                runtime.refresh()
                self.assertFalse(runtime.scheduler.paused)
                self.assertEqual(window.overview.value("rest"), "00:58")
                window.hide()
                runtime.refresh()
                self.assertEqual(runtime.timer.interval(), 2000)
            finally:
                runtime.close()

    def test_grouped_popup_completes_rest_and_water_and_saves_history(self):
        self.qt = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
        self.assertEqual(self.qt.platformName(), "offscreen")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            icon = app_icon()
            window = MainWindow(icon, lambda: False)
            preferences = ReminderPreferences(short_minutes=1, short_seconds=20, water_minutes=1)
            start = datetime(2026, 11, 30, 12, 30).astimezone()
            elapsed = 0
            runtime = ReminderRuntime(
                paths, preferences, window, clock=lambda: elapsed,
                calendar=lambda: start + timedelta(seconds=elapsed),
                sample_attention=lambda: (0, False),
            )
            runtime.timer.stop()
            try:
                for elapsed in range(2, 69, 2):
                    runtime.refresh()
                popup = runtime.popup
                self.assertTrue(popup.isVisible())
                rest, _, start_rest = popup.rows[Kind.SHORT_BREAK]
                finish_rest = popup._finish_buttons[Kind.SHORT_BREAK]
                water, _, drink = popup.rows[Kind.HYDRATION]
                self.assertTrue(rest.isVisible() and water.isVisible())
                self.assertFalse(finish_rest.isEnabled())
                merged_height = popup.height()
                QTest.mouseClick(drink, Qt.MouseButton.LeftButton)
                self.assertFalse(water.isVisible())
                self.qt.processEvents()
                self.assertLess(popup.height(), merged_height)
                self.assertLess(popup.frameGeometry().bottom(), popup.screen().availableGeometry().bottom())
                QTest.mouseClick(start_rest, Qt.MouseButton.LeftButton)
                self.assertFalse(start_rest.isEnabled())
                self.assertFalse(finish_rest.isEnabled())
                for elapsed in range(70, 89, 2):
                    runtime.refresh()
                self.assertTrue(finish_rest.isEnabled())
                QTest.mouseClick(finish_rest, Qt.MouseButton.LeftButton)
                self.assertFalse(popup.isVisible())
            finally:
                runtime.close()
                window.deleteLater()
            reopened = ReminderHistory(paths.database)
            try:
                self.assertEqual(reopened.completed(start.date()), {
                    Kind.SHORT_BREAK: 1,
                    Kind.HYDRATION: 1,
                })
            finally:
                reopened.close()

    def test_break_prompt_rotates_and_legacy_activity_counts_as_rest(self):
        self.qt = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            icon = app_icon()
            window = MainWindow(icon, lambda: False)
            preferences = ReminderPreferences(short_minutes=1, water_enabled=False)
            start = datetime(2026, 11, 30, 12, 30).astimezone()
            history = ReminderHistory(paths.database)
            try:
                history.record(Kind.ACTIVITY, Action.COMPLETE, start)
            finally:
                history.close()
            elapsed = 0
            runtime = ReminderRuntime(
                paths, preferences, window, clock=lambda: elapsed,
                calendar=lambda: start + timedelta(seconds=elapsed),
                sample_attention=lambda: (0, False),
            )
            runtime.timer.stop()
            try:
                for elapsed in range(2, 70, 2):
                    runtime.refresh()
                popup = runtime.popup
                group, detail, _ = popup.rows[Kind.SHORT_BREAK]
                self.assertTrue(popup.isVisible() and group.isVisible())
                self.assertEqual(detail.text(), BREAK_PROMPTS[0])
                runtime.refresh()
                self.assertEqual(detail.text(), BREAK_PROMPTS[0])
                runtime._respond(Kind.SHORT_BREAK, Action.SKIP)
                for elapsed in range(70, 137, 2):
                    runtime.refresh()
                self.assertTrue(group.isVisible())
                self.assertEqual(detail.text(), BREAK_PROMPTS[1])
                self.assertNotIn(Kind.ACTIVITY, popup.rows)
                self.assertIn("休息 1 次", window.overview.value("today"))
                self.assertEqual(window.overview.value("display"), "色温关闭")
            finally:
                runtime.close()
                window.deleteLater()
            reopened = ReminderHistory(paths.database)
            try:
                self.assertEqual(reopened.completed(start.date()), {Kind.ACTIVITY: 1})
            finally:
                reopened.close()
