import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless
from unittest.mock import patch

from PySide6.QtCore import QProcess, QProcessEnvironment, QTimer
from PySide6.QtTest import QSignalSpy
from PySide6.QtWidgets import QApplication

from luma_desktop.core.application import run_application
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.settings import Settings, SettingsStore
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.window import MainWindow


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
