from unittest import TestCase
from unittest.mock import patch

from PySide6.QtWidgets import QApplication, QMessageBox

from luma_desktop.core.update_runtime import UpdateRuntime
from luma_desktop.core.updater import Release, UpdateError
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.window import MainWindow

_APP = None
RELEASE = Release("v1.2.0", (1, 2, 0), "https://example.invalid/setup.exe", None)
ACCEPT = QMessageBox.StandardButton.Yes
DECLINE = QMessageBox.StandardButton.No


def qt_app() -> QApplication:
    global _APP
    _APP = QApplication.instance() or QApplication(["luma-test", "-platform", "offscreen"])
    return _APP


class FakeUpdater:
    def __init__(self, result=None, error: UpdateError | None = None) -> None:
        self.result = result
        self.error = error
        self.current = (1, 1, 0)
        self.prepared = 0

    def check(self):
        if self.error is not None:
            raise self.error
        return self.result

    def prepare(self, release):
        self.prepared += 1
        return None


class UpdateRuntimeTests(TestCase):
    def setUp(self):
        qt_app()
        self.window = MainWindow(app_icon(), lambda: True)
        self.addCleanup(self.window.deleteLater)

    def make(self, **kwargs) -> UpdateRuntime:
        return UpdateRuntime(self.window, FakeUpdater(**kwargs), synchronous=True)

    def test_no_release_reports_the_current_version(self):
        runtime = self.make(result=None)
        runtime.check()
        self.assertIn("已是最新版本", self.window.update_status.text())
        self.assertTrue(self.window.install_update.isHidden())

    def test_a_newer_release_offers_the_install_button(self):
        runtime = self.make(result=RELEASE)
        runtime.check()
        self.assertIn("1.2.0", self.window.update_status.text())
        self.assertFalse(self.window.install_update.isHidden())
        self.assertEqual(self.window.install_update.text(), "安装 1.2.0")

    def test_a_check_failure_is_shown(self):
        notes = []
        runtime = self.make(error=UpdateError("无法连接 GitHub，请检查网络后重试。"))
        runtime.failed.connect(notes.append)
        runtime.check()
        self.assertEqual(self.window.update_status.text(), "无法连接 GitHub，请检查网络后重试。")
        self.assertEqual(notes, ["无法连接 GitHub，请检查网络后重试。"])

    def test_installing_without_an_install_directory_explains_why(self):
        runtime = self.make(result=RELEASE)
        runtime.check()
        with patch("luma_desktop.core.update_runtime.install_directory", return_value=None), \
                patch("luma_desktop.core.update_runtime.QMessageBox.question", return_value=ACCEPT):
            self.window.install_update.click()
        self.assertIn("开发运行", self.window.update_status.text())
        self.assertTrue(self.window.check_updates.isEnabled())

    def test_declining_the_confirmation_installs_nothing(self):
        runtime = self.make(result=RELEASE)
        runtime.check()
        with patch("luma_desktop.core.update_runtime.install_directory") as directory, \
                patch("luma_desktop.core.update_runtime.QMessageBox.question", return_value=DECLINE):
            self.window.install_update.click()
        directory.assert_not_called()
        self.assertIn("1.2.0", self.window.update_status.text())

    def test_the_initial_status_names_the_running_version(self):
        runtime = self.make()
        self.assertIn("当前版本", self.window.update_status.text())
