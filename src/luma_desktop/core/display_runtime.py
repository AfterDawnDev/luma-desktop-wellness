"""Serialize native color changes off the GUI thread."""

from concurrent.futures import Future, ThreadPoolExecutor
from datetime import datetime
import logging
from time import monotonic

from PySide6.QtCore import QTimer

from luma_desktop.display.gamma import DisplayStatus, GammaBackend, GammaService
from luma_desktop.display.schedule import scheduled_kelvin
from luma_desktop.display.sun import solar_kelvin
from luma_desktop.platform.windows_display import WindowsGammaBackend
from luma_desktop.ui.dimmer import SoftwareDimmer


log = logging.getLogger("luma_desktop")


class _UnavailableDisplay:
    def monitors(self) -> list:
        return []


class DisplayRuntime:
    def __init__(self, app, page, paths, preferences, publish_summary, *,
                 backend: GammaBackend | None = None,
                 calendar=lambda: datetime.now().astimezone()) -> None:
        self.page = page
        self.preferences = preferences
        self.saved = preferences
        self.publish_summary = publish_summary
        self.calendar = calendar
        selected = backend or (WindowsGammaBackend() if app.platformName() == "windows"
                               else _UnavailableDisplay())
        self.gamma = GammaService(selected, paths.display_recovery)
        self.dimmer = SoftwareDimmer(app)
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="luma-display")
        self._future: Future | None = None
        self._job = ""
        self._running = False
        self._restore_requested = False
        self._restore_explicit = False
        self._inspect_requested = False
        self._preview_restore: tuple[bool, bool] | None = None
        self._instant = False
        self._kelvin = 6500
        self._next_tick = 0.0
        self._no_sun = False
        self._failure_detail = ""
        self.timer = QTimer(page)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self._advance)
        page.enabled.toggled.connect(self._toggle)
        page.dim_enabled.toggled.connect(self._set_dim)
        page.restore_requested.connect(self.request_restore)
        page.inspect_requested.connect(self._inspect)
        start_message = "色温已关闭。"
        if self.gamma.needs_recovery:
            start_message = "上次的显示设置可能仍待恢复。请先尝试恢复。"
        self._publish(start_message, "色温关闭")

    def preview(self, preferences) -> None:
        """Applies values live without persisting them."""
        if self._preview_restore is None:
            self._preview_restore = (self._running, self.page.dim_enabled.isChecked())
        self.preferences = preferences
        self._instant = True
        if not self._running:
            self._running = True
            self._set_checked(self.page.enabled, True)
        if preferences.dim_percent and not self.page.dim_enabled.isChecked():
            self._set_checked(self.page.dim_enabled, True)
        self._set_dim(self.page.dim_enabled.isChecked())
        self._next_tick = 0.0
        self.timer.start()
        self._advance()

    def commit(self, preferences) -> None:
        """Keeps the current values and makes them the saved baseline."""
        self.saved = preferences
        self.preferences = preferences
        self._preview_restore = None
        self._instant = True
        self._set_dim(self.page.dim_enabled.isChecked())
        self._next_tick = 0.0
        self.timer.start()
        self._advance()

    def cancel_preview(self) -> None:
        """Drops the preview and returns to the saved baseline."""
        restore = self._preview_restore
        self._preview_restore = None
        self.preferences = self.saved
        self._instant = True
        if restore is not None:
            color_was_running, dim_was_enabled = restore
            if not color_was_running:
                self._running = False
                self._set_checked(self.page.enabled, False)
                self._restore_requested = True
            if not dim_was_enabled:
                self._set_checked(self.page.dim_enabled, False)
        self._set_dim(self.page.dim_enabled.isChecked())
        self._next_tick = 0.0
        self.timer.start()
        self._advance()

    def _toggle(self, enabled: bool) -> None:
        self._failure_detail = ""
        self._running = enabled
        self._next_tick = 0.0
        if not enabled:
            self._restore_requested = True
        self.timer.start()
        self._advance()

    def request_restore(self) -> None:
        self._failure_detail = ""
        self._running = False
        self._uncheck_color()
        self._restore_requested = True
        self._restore_explicit = True
        self.timer.start()
        self._advance()

    def _inspect(self) -> None:
        self._inspect_requested = True
        self.timer.start()
        self._advance()

    def system_event(self, event: str) -> None:
        if event in ("clock", "resume") and self._running and self.preferences.work_time:
            self._next_tick = 0.0
            self._advance()

    @staticmethod
    def _set_checked(widget, checked: bool) -> None:
        previous = widget.blockSignals(True)
        widget.setChecked(checked)
        widget.blockSignals(previous)

    def _uncheck_color(self) -> None:
        self._set_checked(self.page.enabled, False)

    def _set_dim(self, enabled: bool) -> None:
        self.dimmer.set_level(self.preferences.dim_percent if enabled else 0)

    def _advance(self) -> None:
        if self._future is not None:
            if not self._future.done():
                return
            self._complete()
        if self._restore_requested:
            explicit = self._restore_explicit
            self._restore_requested = self._restore_explicit = False
            self._job = "restore"
            self._future = self._executor.submit(self.gamma.restore, explicit=explicit)
            self.timer.start()
            return
        if self._inspect_requested:
            self._inspect_requested = False
            self._job = "inspect"
            self._future = self._executor.submit(self.gamma.inspect)
            return
        if not self._running:
            self.timer.stop()
            return
        now = monotonic()
        if now < self._next_tick:
            return
        preferred = self.preferences
        target = preferred.manual_kelvin
        self._no_sun = False
        if preferred.work_time:
            target = scheduled_kelvin(self.calendar(), preferred.schedule)
            target = max(preferred.min_kelvin, min(preferred.max_kelvin, target))
        elif preferred.automatic:
            solar = solar_kelvin(self.calendar(), preferred.latitude, preferred.longitude)
            if solar is not None:
                target = max(preferred.min_kelvin, min(preferred.max_kelvin, solar))
            else:
                self._no_sun = True
        difference = target - self._kelvin
        if self._instant and not preferred.work_time:
            self._kelvin = target
        else:
            step = 50 if preferred.work_time else 300
            self._kelvin += max(-step, min(step, difference))
        self._instant = False
        settled_interval = 60 if preferred.work_time else 5
        self._next_tick = now + (settled_interval if self._kelvin == target else 1)
        self._job = "apply"
        self._future = self._executor.submit(self.gamma.apply, self._kelvin)

    def _complete(self) -> None:
        try:
            status = self._future.result()
        except (OSError, ValueError):
            log.warning("Display operation could not be verified", exc_info=True)
            status = DisplayStatus("无法核对显示状态。可尝试恢复或通过 Windows 设置调整。", blocked=True)
        finally:
            self._future = None
        if self._job == "inspect":
            self.page.status.setText(status.message)
            return
        detail = status.message
        if self._job == "apply" and status.applied and not status.blocked:
            summary = f"色温目标 {self._kelvin} K（{status.applied} 台）"
            if self._no_sun:
                detail += " 当地今天没有可计算的日出日落，已使用手动色温。"
        else:
            summary = "色温关闭" if not status.blocked else "色温未确认"
        if status.blocked:
            self._running = False
            self._uncheck_color()
            if self._job == "apply" and not status.recovery_pending:
                self._failure_detail = detail
                self._restore_requested = True
        if self._job == "restore" and self._failure_detail:
            detail = f"{self._failure_detail}\n{detail}"
            self._failure_detail = ""
        if self._job == "restore" and not status.blocked:
            self._kelvin = 6500
        self._publish(detail, summary)

    def _publish(self, detail: str, summary: str) -> None:
        self.page.status.setText(detail)
        self.publish_summary(summary)

    def close(self) -> None:
        self.timer.stop()
        self.dimmer.close()
        try:
            result = self._executor.submit(self.gamma.restore).result()
            if result.recovery_pending:
                log.warning("Display recovery is still pending")
        except (OSError, ValueError):
            log.warning("Could not restore Luma display settings", exc_info=True)
        finally:
            self._executor.shutdown()
