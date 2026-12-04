"""Serialize native color changes off the GUI thread."""

from concurrent.futures import Future, ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime
import logging
from time import monotonic

from PySide6.QtCore import QTimer

from luma_desktop.display.gamma import DisplayStatus, GammaBackend, GammaService
from luma_desktop.display.schedule import NEUTRAL_KELVIN, scheduled_kelvin
from luma_desktop.display.sun import solar_kelvin
from luma_desktop.platform.windows_display import WindowsGammaBackend
from luma_desktop.ui.dimmer import SoftwareDimmer


log = logging.getLogger("luma_desktop")


class _UnavailableDisplay:
    def monitors(self) -> list:
        return []


class DisplayRuntime:
    def __init__(self, app, page, dim_switch, paths, preferences, publish_summary, *,
                 backend: GammaBackend | None = None,
                 calendar=lambda: datetime.now().astimezone()) -> None:
        self.page = page
        self.dim_switch = dim_switch
        self.preferences = preferences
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
        self._instant = False
        self._kelvin = NEUTRAL_KELVIN
        self._next_tick = 0.0
        self._no_sun = False
        self._failure_detail = ""
        self.timer = QTimer(page)
        self.timer.setInterval(250)
        self.timer.timeout.connect(self._advance)
        page.enabled.toggled.connect(self._toggle)
        dim_switch.toggled.connect(self._set_dim)
        page.restore_requested.connect(self.request_restore)
        start_message = ""
        if self.gamma.needs_recovery:
            start_message = "上次的显示设置待恢复。"
        self._publish(start_message, "色温关闭", self.gamma.needs_recovery)

    def configure(self, preferences) -> None:
        """Update the saved targets while respecting both independent switches."""
        previous = self.preferences
        self.preferences = preferences
        if preferences.dim_percent != previous.dim_percent:
            self._set_dim(self.dim_switch.isChecked())
        color_changed = replace(previous, dim_percent=preferences.dim_percent) != preferences
        if color_changed and self._running:
            self._instant = True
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
        if not self._running:
            self.timer.stop()
            return
        now = monotonic()
        if now < self._next_tick:
            return
        preferred = self.preferences
        target = preferred.manual_kelvin
        settled_interval = 5.0
        self._no_sun = False
        if preferred.work_time:
            local = self.calendar()
            target = scheduled_kelvin(local, preferred.schedule)
            settled_interval = 60 - local.second - local.microsecond / 1_000_000
        elif preferred.automatic:
            solar = solar_kelvin(self.calendar(), preferred.latitude, preferred.longitude)
            if solar is not None:
                target = solar
            else:
                self._no_sun = True
        target = preferred.effective_kelvin(target)
        difference = target - self._kelvin
        if self._instant and not preferred.work_time:
            self._kelvin = target
        else:
            step = 50 if preferred.work_time else 300
            self._kelvin += max(-step, min(step, difference))
        self._instant = False
        self._next_tick = now + (settled_interval if self._kelvin == target else 1)
        self._job = "apply"
        self._future = self._executor.submit(self.gamma.apply, self._kelvin)

    def _complete(self) -> None:
        try:
            status = self._future.result()
        except (OSError, ValueError):
            log.warning("Display operation could not be verified", exc_info=True)
            status = DisplayStatus("无法核对显示器状态。", recovery_pending=self.gamma.needs_recovery,
                                   blocked=True)
        finally:
            self._future = None
        detail = status.message if status.blocked or status.recovery_pending else ""
        if self._job == "apply" and status.applied and not status.blocked:
            low, high = min(status.verified_kelvins), max(status.verified_kelvins)
            reading = str(low) if low == high else f"{low}–{high}"
            summary = f"色温目标 {reading} K（{status.applied} 台）"
            detail = status.message.partition("\n")[2]
            if self._no_sun:
                detail = "\n".join(filter(None, (detail, "当地今天无法计算日出日落，已使用手动色温。")))
        else:
            summary = "色温关闭" if not status.blocked else "色温未确认"
        if status.blocked:
            self._running = False
            self._uncheck_color()
            if self._job == "apply" and not status.recovery_pending:
                self._failure_detail = detail
                self._restore_requested = True
        if self._job == "restore" and self._failure_detail:
            detail = "\n".join(filter(None, (self._failure_detail, detail)))
            self._failure_detail = ""
        if self._job == "restore" and not status.blocked:
            self._kelvin = NEUTRAL_KELVIN
        self._publish(detail, summary, status.recovery_pending)

    def _publish(self, detail: str, summary: str, recovery_pending: bool) -> None:
        self.page.set_display_notice(detail, recovery_pending)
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
