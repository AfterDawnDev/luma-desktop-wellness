"""Runs the update check off the UI thread and reports back to the window."""

from pathlib import Path
import threading

from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QMessageBox

from luma_desktop import __version__
from luma_desktop.core.updater import (
    Release, UpdateError, Updater, install_directory, launch_installer,
)


class UpdateRuntime(QObject):
    """Owns the update flow; `synchronous` exists for tests."""

    installing = Signal()
    failed = Signal(str)

    def __init__(self, window, updater: Updater, *, synchronous: bool = False) -> None:
        super().__init__(window)
        self.window = window
        self.updater = updater
        self._synchronous = synchronous
        self._release: Release | None = None
        window.check_updates_requested.connect(self.check)
        window.install_update_requested.connect(self.install)
        window.set_update_status(f"当前版本 {__version__}")

    def check(self) -> None:
        self.window.set_update_busy(True)
        if self._synchronous:
            self._checked(*self._run_check())
        else:
            threading.Thread(target=self._thread_check, daemon=True).start()

    def install(self) -> None:
        release = self._release
        if release is None:
            return
        if not self._confirm(release):
            return
        target = install_directory()
        self.window.set_update_busy(True)
        if self._synchronous:
            self._installed(*self._run_install(release, target))
        else:
            threading.Thread(target=self._thread_install, args=(release, target), daemon=True).start()

    def _confirm(self, release: Release) -> bool:
        answer = QMessageBox.question(
            self.window,
            "安装更新",
            f"现在安装 {release.label}？\n\n"
            "Luma 会先退出，再静默覆盖到原来的安装目录，完成后可以重新打开。\n"
            "如果 Windows 弹出“已保护你的电脑”，请选择「更多信息」→「仍要运行」。",
        )
        return answer == QMessageBox.StandardButton.Yes

    # worker bodies

    def _run_check(self) -> tuple[Release | None, str | None]:
        try:
            return self.updater.check(), None
        except UpdateError as error:
            return None, str(error)

    def _run_install(self, release: Release, target: Path | None) -> tuple[bool, str | None]:
        if target is None:
            return False, "开发运行没有安装目录，请手动下载新版本。"
        try:
            setup = self.updater.prepare(release)
            launch_installer(setup, target, setup.parent)
        except (UpdateError, OSError) as error:
            return False, str(error) or "无法启动安装程序。"
        return True, None

    def _thread_check(self) -> None:
        self._checked(*self._run_check())

    def _thread_install(self, release: Release, target: Path | None) -> None:
        self._installed(*self._run_install(release, target))

    # main-thread reactions

    def _checked(self, release: Release | None, error: str | None) -> None:
        self.window.set_update_busy(False)
        if error:
            self.window.set_update_status(error)
            self.failed.emit(error)
            return
        if release is None:
            self.window.set_update_status(f"已是最新版本 {__version__}")
            self.window.set_update_available(None)
            return
        self._release = release
        self.window.set_update_status(f"发现新版本 {release.label}，下载后会退出并自动安装。")
        self.window.set_update_available(release.label)

    def _installed(self, started: bool, error: str | None) -> None:
        self.window.set_update_busy(False)
        if not started:
            message = error or "无法启动安装程序。"
            self.window.set_update_status(message)
            self.failed.emit(message)
            return
        self.window.set_update_status("安装程序已启动，Luma 即将退出。")
        self.installing.emit()
