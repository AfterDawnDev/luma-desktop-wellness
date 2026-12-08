"""Application startup, shutdown, and coordination of desktop services."""

from dataclasses import replace
import logging
from logging.handlers import RotatingFileHandler

from PySide6.QtCore import QSignalBlocker
from PySide6.QtWidgets import QApplication

from luma_desktop.core.display_runtime import DisplayRuntime
from luma_desktop.core.reminder_runtime import ReminderRuntime
from luma_desktop.core.update_runtime import UpdateRuntime
from luma_desktop.core.updater import Updater
from luma_desktop.platform.windows_events import WindowsEvents
from luma_desktop.platform.windows_startup import StartupEntry
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.settings import Settings, SettingsError, SettingsStore
from luma_desktop.system.instance import SingleInstance
from luma_desktop.system.tray import TrayIcon
from luma_desktop.ui.branding import app_icon
from luma_desktop.ui.display_page import DisplayPage
from luma_desktop.ui.insights_page import InsightsPage
from luma_desktop.ui.reminder_settings import ReminderSettings
from luma_desktop.ui.theme import apply_theme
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
    apply_theme(app)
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
    window.tray_hint.setText(base_status)

    writable = True
    try:
        settings = store.initialize()
    except (OSError, SettingsError):
        log.warning("Could not open Luma settings", exc_info=True)
        settings = Settings()
        writable = False
        window.start_in_tray.setEnabled(False)
        window.set_status(f"无法读取配置，正在使用默认设置。原文件保留在\n{paths.settings}")
    window.set_start_in_tray(settings.start_in_tray)
    startup = StartupEntry()
    if not startup.supported:
        window.start_on_login.setEnabled(False)
        window.start_on_login.setToolTip("当前系统不支持 Windows 开机启动项。")
    elif writable:
        try:
            startup.set_enabled(settings.start_on_login)
        except OSError:
            log.warning("Could not reconcile the start-on-login entry", exc_info=True)
            window.start_on_login.setEnabled(False)
            window.set_status("无法写入开机启动项，请检查系统权限。")
    window.set_start_on_login(settings.start_on_login and startup.supported)
    controls = ReminderSettings(settings.reminders)
    window.add_section("Break", controls.break_page)
    window.add_section("Hydration", controls.water_page)
    reminders = ReminderRuntime(paths, settings.reminders, window)
    insights = InsightsPage(
        reminders.weekly_totals, lambda: reminders.scheduler.water.daily_goal,
    )
    window.add_section("Insights", insights, "今天与最近七天的完成情况", fill=True)
    reminders.history_changed = insights.refresh
    display_page = DisplayPage(settings.display)
    window.add_section("Display", display_page, index=1, fill=True)
    window.overview.set_display_preferences(settings.display)
    window.set_dim_level(settings.display.dim_percent)

    def show_display_summary(summary: str) -> None:
        enabled = display_page.enabled.isChecked()
        window.overview.set_color(enabled)
        display_page.set_summary(summary)
        reminders.display_status(summary)

    display = DisplayRuntime(app, display_page, window.dim_enabled, paths, settings.display, show_display_summary)
    window.overview.color.toggled.connect(display_page.enabled.setChecked)
    display_page.enabled.toggled.connect(window.overview.set_color)

    updates = UpdateRuntime(window, Updater(paths.local / "updates"))
    updates.installing.connect(app.quit)

    def save_preferences(updated: Settings) -> bool:
        nonlocal settings
        try:
            store.save(updated)
        except SettingsError as error:
            window.set_status(str(error))
            return False
        except OSError:
            log.warning("Could not save Luma preferences", exc_info=True)
            window.set_status("无法保存设置，请检查配置文件和目录的写入权限。")
            return False
        settings = updated
        window.set_status("")
        return True

    def save_start_preference(enabled: bool) -> None:
        if not save_preferences(replace(settings, start_in_tray=enabled)):
            window.set_start_in_tray(settings.start_in_tray)

    def save_display_enabled(enabled: bool) -> None:
        if enabled != settings.display_enabled:
            save_preferences(replace(settings, display_enabled=enabled))

    def save_startup_preference(enabled: bool) -> None:
        if not startup.supported:
            window.set_start_on_login(settings.start_on_login)
            return
        try:
            startup.set_enabled(enabled)
        except OSError:
            log.warning("Could not update the start-on-login entry", exc_info=True)
            window.set_start_on_login(settings.start_on_login)
            window.set_status("无法修改开机启动项，请检查系统权限。")
            return
        if not save_preferences(replace(settings, start_on_login=enabled)):
            window.set_start_on_login(settings.start_on_login)
            try:
                startup.set_enabled(settings.start_on_login)
            except OSError:
                log.warning("Could not restore the start-on-login entry", exc_info=True)

    def save_reminders(page) -> None:
        proposed = controls.proposed(page)
        if proposed == settings.reminders:
            return
        if save_preferences(replace(settings, reminders=proposed)):
            controls.accepted(proposed)
            reminders.configure(proposed)
        else:
            with QSignalBlocker(page):
                page.load(settings.reminders)

    for page in (controls.break_page, controls.water_page):
        page.setEnabled(writable)
        page.save_requested.connect(lambda page=page: save_reminders(page))

    def save_display(proposed) -> None:
        if proposed == settings.display:
            return
        if save_preferences(replace(settings, display=proposed)):
            display.configure(proposed)
            window.overview.set_display_preferences(proposed)
        display_page.load(settings.display)
        window.set_dim_level(settings.display.dim_percent)

    display_page.set_editable(writable)
    window.dim_enabled.setEnabled(writable)
    window.dim_level.setEnabled(writable)
    window.overview.color.setEnabled(writable)
    display_page.enabled.toggled.connect(save_display_enabled)
    display_page.changed.connect(lambda: save_display(
        replace(display_page.values(), dim_percent=settings.display.dim_percent)
    ))
    window.dim_level_changed.connect(
        lambda level: save_display(replace(settings.display, dim_percent=level))
    )

    def reopen() -> None:
        window.show_front()
        log.info("Luma window reopened (visible=%s)", window.isVisible())

    instance.activation_requested.connect(reopen)
    window.start_in_tray_changed.connect(save_start_preference)
    window.start_on_login_changed.connect(save_startup_preference)
    window.exit_requested.connect(app.quit)
    native_events = None
    if app.platformName() == "windows":
        window.winId()
        if writable and settings.display_enabled and not display.gamma.needs_recovery:
            display_page.enabled.setChecked(True)

        def notify_system_event(event: str) -> None:
            reminders.system_event(event)
            display.system_event(event)

        native_events = WindowsEvents(notify_system_event)
        app.installNativeEventFilter(native_events)
    if not settings.start_in_tray or not can_hide():
        window.show_front()
    log.info("Luma started")
    try:
        return app.exec()
    finally:
        if native_events is not None:
            app.removeNativeEventFilter(native_events)
        display.close()
        reminders.close()
        tray.hide()
        log.info("Luma stopped")
