"""Application startup, shutdown, and coordination of desktop services."""

from dataclasses import replace
import logging
from logging.handlers import RotatingFileHandler

from PySide6.QtWidgets import QApplication

from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.settings import Settings, SettingsError, SettingsStore
from luma_desktop.system.instance import SingleInstance
from luma_desktop.system.tray import TrayIcon
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.window import MainWindow


log = logging.getLogger("luma_desktop")


def _tray_available(tray: TrayIcon) -> bool:
    return tray.isSystemTrayAvailable() and tray.isVisible()


def run_application(app: QApplication, paths: AppPaths) -> int:
    paths.instance_lock.parent.mkdir(parents=True, exist_ok=True)
    instance = SingleInstance(paths.instance_lock)
    if not instance.start():
        return 0

    try:
        paths.log.parent.mkdir(parents=True, exist_ok=True)
        handler = RotatingFileHandler(
            paths.log, maxBytes=1_048_576, backupCount=2, encoding="utf-8",
        )
        handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
        log.addHandler(handler)
        log.setLevel(logging.INFO)
        try:
            return _run_session(app, paths, instance)
        finally:
            log.removeHandler(handler)
            handler.close()
    finally:
        instance.close()


def _run_session(app: QApplication, paths: AppPaths, instance: SingleInstance) -> int:
    app.setQuitOnLastWindowClosed(False)
    icon = app_icon()
    app.setWindowIcon(icon)
    store = SettingsStore(paths.settings)

    def can_hide() -> bool:
        return _tray_available(tray)

    window = MainWindow(icon, can_hide)
    tray = TrayIcon(icon, window, window.show_front, app.quit)
    tray.show()
    if can_hide():
        base_status = "关闭或最小化窗口后，Luma 会继续留在任务栏右下角的托盘。"
    else:
        base_status = "当前找不到系统托盘。关闭窗口会退出 Luma。"

    try:
        settings = store.initialize()
        window.status.setText(base_status)
    except (OSError, SettingsError):
        log.warning("Could not open Luma settings", exc_info=True)
        settings = Settings()
        window.start_in_tray.setEnabled(False)
        window.status.setText(f"无法读取配置，正在使用默认设置。原文件保留在\n{paths.settings}")
    window.set_start_in_tray(settings.start_in_tray)

    def save_start_preference(enabled: bool) -> None:
        nonlocal settings
        updated = replace(settings, start_in_tray=enabled)
        try:
            store.save(updated)
        except (OSError, SettingsError):
            log.warning("Could not save the tray startup preference", exc_info=True)
            window.set_start_in_tray(settings.start_in_tray)
            window.status.setText("无法保存设置，请检查配置文件和目录的写入权限。")
            return
        settings = updated
        window.status.setText(base_status)

    def reopen() -> None:
        window.show_front()
        log.info("Luma window reopened (visible=%s)", window.isVisible())

    instance.activation_requested.connect(reopen)
    window.start_in_tray_changed.connect(save_start_preference)
    window.exit_requested.connect(app.quit)
    if not settings.start_in_tray or not can_hide():
        window.show_front()
    log.info("Luma started")
    try:
        return app.exec()
    finally:
        tray.hide()
        log.info("Luma stopped")
