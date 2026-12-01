from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from PySide6.QtCore import Qt
from PySide6.QtTest import QTest
from PySide6.QtWidgets import QApplication

from luma_desktop.core.reminder_runtime import ReminderRuntime
from luma_desktop.reminders.scheduler import Kind
from luma_desktop.storage.history import ReminderHistory
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.preferences import ReminderPreferences
from luma_desktop.system.tray import TrayIcon
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.window import MainWindow


class ReminderPopupTests(TestCase):
    def test_grouped_popup_completes_rest_and_water_and_saves_history(self):
        self.qt = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
        self.assertEqual(self.qt.platformName(), "offscreen")
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            icon = app_icon()
            window = MainWindow(icon, lambda: False)
            tray = TrayIcon(icon, window, window.show_front, self.qt.quit)
            preferences = ReminderPreferences(short_minutes=1, long_minutes=10, water_minutes=1)
            start = datetime(2026, 11, 30, 12, 30).astimezone()
            elapsed = 0
            runtime = ReminderRuntime(
                paths, preferences, window, tray, clock=lambda: elapsed,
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
                water, _, drink = popup.rows[Kind.HYDRATION]
                self.assertTrue(rest.isVisible() and water.isVisible())
                QTest.mouseClick(drink, Qt.MouseButton.LeftButton)
                self.assertFalse(water.isVisible())
                QTest.mouseClick(start_rest, Qt.MouseButton.LeftButton)
                self.assertFalse(start_rest.isEnabled())
                for elapsed in range(70, 89, 2):
                    runtime.refresh()
                self.assertTrue(start_rest.isEnabled())
                QTest.mouseClick(start_rest, Qt.MouseButton.LeftButton)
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

    def test_activity_prompt_completes_and_counts_for_today(self):
        self.qt = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            icon = app_icon()
            window = MainWindow(icon, lambda: False)
            tray = TrayIcon(icon, window, window.show_front, self.qt.quit)
            preferences = ReminderPreferences(
                break_enabled=False, water_enabled=False, activity_minutes=1,
            )
            start = datetime(2026, 11, 30, 12, 30).astimezone()
            elapsed = 0
            runtime = ReminderRuntime(
                paths, preferences, window, tray, clock=lambda: elapsed,
                calendar=lambda: start + timedelta(seconds=elapsed),
                sample_attention=lambda: (0, False),
            )
            runtime.timer.stop()
            try:
                for elapsed in range(2, 70, 2):
                    runtime.refresh()
                popup = runtime.popup
                group, detail, complete = popup.rows[Kind.ACTIVITY]
                self.assertTrue(popup.isVisible() and group.isVisible())
                self.assertTrue(detail.text())
                QTest.mouseClick(complete, Qt.MouseButton.LeftButton)
                self.assertFalse(group.isVisible())
                self.assertIn("活动 1 次", window.overview.value("today"))
                self.assertEqual(window.overview.value("display"), "色温关闭")
                self.assertIn("分钟", window.overview.value("activity"))
            finally:
                runtime.close()
                window.deleteLater()
            reopened = ReminderHistory(paths.database)
            try:
                self.assertEqual(reopened.completed(start.date()), {Kind.ACTIVITY: 1})
            finally:
                reopened.close()
