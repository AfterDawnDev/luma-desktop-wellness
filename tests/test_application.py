import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import Mock, patch

from PySide6.QtCore import QProcess, QProcessEnvironment, Qt, QTimer
from PySide6.QtGui import QColor
from PySide6.QtTest import QSignalSpy, QTest
from PySide6.QtWidgets import QApplication, QSystemTrayIcon

from luma_desktop.core.application import _run_session, run_application
from luma_desktop.display.schedule import GUANGDONG_SCHEDULE
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.settings import Settings, SettingsStore
from luma_desktop.system.tray import TrayIcon
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.display_page import DisplayPage
from luma_desktop.ui.reminder_settings import ReminderSettings
from luma_desktop.ui.theme import CARD, apply_theme
from luma_desktop.ui.window import MainWindow
from luma_desktop.ui.work_hours import WorkHoursField
from tests.test_display_page import FakeBackend


class DesktopApplicationTests(TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication(["luma-tests", "-platform", "offscreen"])

    def test_window_hides_when_tray_is_available_and_reopens(self):
        window = MainWindow(app_icon(), can_hide=lambda: True)
        self.addCleanup(window.deleteLater)
        exit_requests = QSignalSpy(window.exit_requested)
        window.show_front()
        self.assertTrue(window.isVisible())

        window.close()
        self.assertTrue(window.isHidden())
        self.assertEqual(exit_requests.count(), 0)

        window.show_front()
        self.assertTrue(window.isVisible())

    def test_tray_menu_has_a_rounded_light_card_and_only_opens_or_exits(self):
        self.addCleanup(self.app.setStyleSheet, self.app.styleSheet())
        apply_theme(self.app)
        icon = app_icon()
        window = MainWindow(icon, can_hide=lambda: True)
        self.addCleanup(window.deleteLater)
        open_window, quit_app = Mock(), Mock()
        tray = TrayIcon(icon, window, open_window, quit_app)
        menu = tray.contextMenu()
        menu.ensurePolished()
        menu.resize(menu.sizeHint())
        background = menu.grab().toImage()
        self.assertEqual(background.pixelColor(0, 0).alpha(), 0)
        self.assertEqual(background.pixelColor(8, 8), QColor(CARD))
        open_action, divider, exit_action = menu.actions()
        self.assertTrue(divider.isSeparator())
        self.assertEqual((open_action.text(), exit_action.text()), ("打开 Luma", "退出 Luma"))
        tray.activated.emit(QSystemTrayIcon.ActivationReason.Trigger)
        tray.activated.emit(QSystemTrayIcon.ActivationReason.DoubleClick)
        open_action.trigger()
        exit_action.trigger()
        self.assertEqual(open_window.call_count, 3)
        quit_app.assert_called_once_with()

    def test_display_edits_persist_independently_with_color_and_dimming_off(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "config", root / "local")
            store = SettingsStore(paths.settings)
            previous_windows = set(self.app.topLevelWidgets())
            errors = []

            def edit_display():
                try:
                    window = next(
                        widget for widget in self.app.topLevelWidgets()
                        if isinstance(widget, MainWindow) and widget not in previous_windows
                    )
                    self.addCleanup(window.deleteLater)
                    page = window.findChild(DisplayPage)
                    QTest.keyClick(page._curve, Qt.Key.Key_Up)
                    self.assertEqual(store.load().display.schedule[0][2], GUANGDONG_SCHEDULE[0][2] - 50)
                    page._manual.click()
                    page._kelvin.setValue(3900)
                    self.assertFalse(store.load().display.work_time)
                    self.assertEqual(store.load().display.manual_kelvin, 3900)
                    window.dim_level.setValue(30)
                    page._reset.click()
                    saved = store.load().display
                    self.assertTrue(saved.work_time)
                    self.assertEqual(saved.schedule, GUANGDONG_SCHEDULE)
                    self.assertEqual(saved.manual_kelvin, 3900)
                    self.assertEqual(saved.dim_percent, 30)
                    self.assertFalse(page.enabled.isChecked())
                    self.assertFalse(window.dim_enabled.isChecked())
                except Exception as error:
                    errors.append(error)
                finally:
                    self.app.quit()

            QTimer.singleShot(0, edit_display)
            with patch("luma_desktop.core.application.StartupEntry"):
                self.assertEqual(_run_session(self.app, paths, Mock()), 0)
            if errors:
                raise errors[0]

    def test_color_defaults_on_and_turning_it_off_survives_another_session(self):
        with TemporaryDirectory() as directory:
            paths = AppPaths(Path(directory) / "config", Path(directory) / "local")
            backend = FakeBackend()
            errors = []

            def run_session(initially_on):
                previous = set(self.app.topLevelWidgets())

                def observe():
                    try:
                        window = next(
                            widget for widget in self.app.topLevelWidgets()
                            if isinstance(widget, MainWindow) and widget not in previous
                        )
                        self.addCleanup(window.deleteLater)
                        page = window.findChild(DisplayPage)
                        self.assertEqual(page.enabled.isChecked(), initially_on)
                        self.assertEqual(window.overview.color.isChecked(), initially_on)
                        if initially_on:
                            QTest.mouseClick(window.overview.color, Qt.MouseButton.LeftButton)
                            self.assertFalse(page.enabled.isChecked())
                            self.assertFalse(window.overview.color.hasFocus())
                        self.assertFalse(SettingsStore(paths.settings).load().display_enabled)
                    except Exception as error:
                        errors.append(error)
                    finally:
                        self.app.quit()

                QTimer.singleShot(0, observe)
                self.assertEqual(_run_session(self.app, paths, Mock()), 0)
                if errors:
                    raise errors[0]

            with (
                patch.object(self.app, "platformName", return_value="windows"),
                patch("luma_desktop.core.application.StartupEntry"),
                patch("luma_desktop.core.display_runtime.WindowsGammaBackend", return_value=backend),
            ):
                run_session(True)
                run_session(False)

    def test_break_settings_reveal_and_save_a_long_break_sequence(self):
        preferences = Settings().reminders
        controls = ReminderSettings(preferences)
        page = controls.break_page
        self.addCleanup(page.deleteLater)
        saved = QSignalSpy(page.save_requested)
        self.assertTrue(page._long_options.isHidden())
        self.assertEqual(controls.proposed(page), preferences)
        page._fields["short_minutes"].setValue(20)
        interval = page._fields["short_minutes"]
        interval._unit.setCurrentIndex(1)
        self.assertEqual(interval.value(), 20)
        page._fields["short_seconds"].setValue(20)
        page._long_enabled.click()
        self.assertFalse(page._long_options.isHidden())
        self.assertTrue(page._long_preview.isVisibleTo(page))
        self.assertEqual(page._long_preview.text(), "前 2 次各 20 秒  →  第 3 次 1 分钟")
        advanced = controls.proposed(page)
        self.assertEqual((advanced.short_minutes, advanced.long_every, advanced.long_rest_seconds), (20, 3, 60))
        self.assertEqual(saved.count(), 3)
        page._long_duration._unit.setCurrentIndex(1)
        self.assertEqual(page._long_duration.value(), 60)
        self.assertEqual(saved.count(), 3)
        page._fields["short_seconds"].setValue(61)
        self.assertEqual(controls.proposed(page).long_rest_seconds, 120)
        self.assertEqual(saved.count(), 4)
        page._long_enabled.click()
        self.assertTrue(page._long_options.isHidden())
        self.assertFalse(page._long_preview.isVisibleTo(page))
        self.assertEqual(controls.proposed(page).long_every, 0)
        self.assertEqual(saved.count(), 5)

    def test_hydration_controls_keep_custom_hours_when_all_day_is_toggled(self):
        controls = ReminderSettings(Settings().reminders)
        page = controls.water_page
        self.addCleanup(page.deleteLater)
        hours = page.findChild(WorkHoursField)
        saved = QSignalSpy(page.save_requested)
        hours._all_day.click()
        self.assertTrue(controls.proposed(page).water_all_day)
        self.assertFalse(hours._start_button.isEnabled())
        hours._all_day.click()
        self.assertEqual(controls.proposed(page), Settings().reminders)
        self.assertTrue(hours._start_button.isEnabled())
        self.assertEqual(saved.count(), 2)

    @skipUnless(sys.platform == "win32", "The command-line application currently targets Windows")
    def test_second_launch_reopens_existing_window_and_exit_releases_lock(self):
        for start_in_tray in (False, True):
            with self.subTest(start_in_tray=start_in_tray):
                self._assert_repeat_launch(start_in_tray)

    def _assert_repeat_launch(self, start_in_tray):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            paths = AppPaths(root / "Roaming" / "Luma", root / "Local" / "Luma")
            SettingsStore(paths.settings).save(Settings(start_in_tray=start_in_tray))
            child = QProcess()
            env = QProcessEnvironment.systemEnvironment()
            env.insert("APPDATA", str(paths.config.parent))
            env.insert("LOCALAPPDATA", str(paths.local.parent))
            env.insert("QT_QPA_PLATFORM", "offscreen")
            child.setProcessEnvironment(env)
            watchdog = QTimer()
            watchdog.setSingleShot(True)
            watchdog.timeout.connect(self.app.quit)
            failures = []
            reopened = []
            previous_windows = set(self.app.topLevelWidgets())

            def start_again():
                try:
                    window = next(
                        widget for widget in self.app.topLevelWidgets()
                        if isinstance(widget, MainWindow) and widget not in previous_windows
                    )
                    self.assertEqual(window.isVisible(), not start_in_tray)
                    window.start_in_tray.setChecked(True)
                    window.hide()
                    child.finished.connect(lambda code, status: child_finished(window, code, status))
                    child.start(sys.executable, ["-B", "-c", (
                        "import runpy; from unittest.mock import patch; "
                        "patch('luma_desktop.core.application.StartupEntry').start(); "
                        "runpy.run_module('luma_desktop', run_name='__main__')"
                    )])
                except Exception as error:
                    failures.append(error)
                    self.app.quit()

            def child_finished(window, code, status):
                try:
                    diagnostics = bytes(child.readAllStandardError()).decode("utf-8", errors="replace")
                    self.assertEqual(status, QProcess.ExitStatus.NormalExit, diagnostics)
                    self.assertEqual(code, 0, diagnostics)
                    reopened.append(window.isVisible())
                except Exception as error:
                    failures.append(error)
                finally:
                    self.app.quit()

            watchdog.start(8000)
            QTimer.singleShot(0, start_again)
            try:
                with (
                    patch("luma_desktop.core.application._tray_available", return_value=True),
                    patch("luma_desktop.core.application.StartupEntry"),
                ):
                    self.assertEqual(run_application(self.app, paths), 0)
            finally:
                watchdog.stop()
                if child.state() != QProcess.ProcessState.NotRunning:
                    child.kill()
                    child.waitForFinished(2000)
            if failures:
                raise failures[0]
            self.assertEqual(reopened, [True], paths.log.read_text(encoding="utf-8"))
            self.assertTrue(SettingsStore(paths.settings).load().start_in_tray)
            self.assertFalse(paths.instance_lock.exists())
            self.assertIn("Luma stopped", paths.log.read_text(encoding="utf-8"))
