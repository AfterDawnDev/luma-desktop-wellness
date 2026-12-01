"""Drive reminder state and present it through one Qt timer."""

from collections.abc import Callable
from datetime import date, datetime, timedelta
import logging
import sqlite3
import time

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from luma_desktop.platform.windows_attention import attention
from luma_desktop.reminders.scheduler import Action, Kind, ReminderScheduler
from luma_desktop.storage.history import DailyTotals, ReminderHistory
from luma_desktop.storage.paths import AppPaths
from luma_desktop.storage.preferences import ReminderPreferences
from luma_desktop.ui.reminder_popup import ReminderPopup


log = logging.getLogger("luma_desktop")


class ReminderRuntime:
    def __init__(
        self, paths: AppPaths, preferences: ReminderPreferences, window, tray, *,
        sample_attention: Callable[[], tuple[float, bool]] | None = None,
        clock: Callable[[], float] = time.monotonic,
        calendar: Callable[[], datetime] = lambda: datetime.now().astimezone(),
    ) -> None:
        self.window = window
        self.tray = tray
        self.clock = clock
        self.calendar = calendar
        self.scheduler = ReminderScheduler(*preferences.policies())
        self.sample_attention = sample_attention or (
            attention if QApplication.platformName() == "windows" else lambda: (0, False)
        )
        self.popup = ReminderPopup(window)
        self.popup.respond.connect(self._respond)
        self.popup.start_rest.connect(self._start_rest)
        self.window.pause.toggled.connect(self._pause)
        self.tray.pause_requested.connect(self._pause)
        self._history = None
        self._day = None
        self._counts = {}
        self._history_issue = ""
        self._display_status = "色温关闭"
        self._suspended = False
        self.history_changed: Callable[[], None] | None = None
        try:
            self._history = ReminderHistory(paths.database)
        except (OSError, sqlite3.Error):
            log.warning("Could not open reminder history", exc_info=True)
            self._history_issue = "记录数据库无法打开，本次记录只保留到退出。"
        self.timer = QTimer(window)
        self.timer.setInterval(2000)
        self.timer.timeout.connect(self.refresh)
        self.refresh()
        self.timer.start()

    def configure(self, preferences: ReminderPreferences) -> None:
        self.scheduler.configure(*preferences.policies())
        self.refresh()

    def system_event(self, event: str) -> None:
        self.scheduler.invalidate_sample()
        if event == "suspend":
            self._suspended = True
        elif event == "resume":
            self._suspended = False
        self.refresh()

    def display_status(self, status: str) -> None:
        self._display_status = status
        self.refresh()

    def _pause(self, paused: bool) -> None:
        self.scheduler.paused = paused
        for control in (self.window.pause, self.tray.pause):
            previous = control.blockSignals(True)
            control.setChecked(paused)
            control.blockSignals(previous)
        self.refresh()

    def _start_rest(self, kind: Kind) -> None:
        if self.scheduler.start_rest(kind):
            self.refresh()

    def _respond(self, kind: Kind, action: Action) -> None:
        if not self.scheduler.can_resolve(kind, action):
            return
        now = self.calendar()
        self._load_day(now)
        if self._history is not None:
            try:
                self._history.record(kind, action, now)
            except sqlite3.Error:
                self._history_issue = "有提醒记录未能写入数据库。"
                log.warning("Could not record reminder outcome", exc_info=True)
        if action == Action.COMPLETE:
            self._counts[kind] = self._counts.get(kind, 0) + 1
        self.scheduler.resolve(kind, action)
        self.refresh()
        if self.history_changed is not None:
            self.history_changed()

    def weekly_totals(self, days: int = 7) -> list[tuple[date, DailyTotals]]:
        """One entry per day, oldest first, today last, empty days included."""
        today = self.calendar().date()
        first = today - timedelta(days=max(0, days - 1))
        found: dict[date, DailyTotals] = {}
        if self._history is not None:
            try:
                found = self._history.daily_totals(first, today)
            except sqlite3.Error:
                log.warning("Could not read reminder totals", exc_info=True)
        return [
            (first + timedelta(days=offset), found.get(first + timedelta(days=offset), DailyTotals()))
            for offset in range(max(0, days))
        ]

    def _load_day(self, now: datetime) -> None:
        if self._day == now.date():
            return
        self._day = now.date()
        self._counts = {}
        if self._history is not None:
            try:
                self._counts = self._history.completed(self._day)
            except sqlite3.Error:
                log.warning("Could not read reminder totals", exc_info=True)
                self._history_issue = "暂时无法读取已保存的提醒记录。"

    def refresh(self) -> None:
        now = self.calendar()
        idle, suppress = (float("inf"), True) if self._suspended else self.sample_attention()
        state = self.scheduler.tick(self.clock(), now, idle=idle, suppress=suppress)
        self._load_day(now)
        self.popup.present(state)
        rests = sum(self._counts.get(kind, 0) for kind in (Kind.SHORT_BREAK, Kind.LONG_BREAK))
        water = self._counts.get(Kind.HYDRATION, 0)
        activity = self._counts.get(Kind.ACTIVITY, 0)
        next_rest = _remaining(state.seconds_to_break)
        next_water = _remaining(state.seconds_to_water)
        next_activity = _remaining(state.seconds_to_activity)
        if self.scheduler.paused:
            summary = "提醒已暂停"
        elif idle >= self.scheduler.IDLE_LIMIT:
            summary = "离开电脑期间暂停计时"
        elif suppress:
            summary = "免打扰期间暂不弹出提醒"
        else:
            summary = f"下次休息 {next_rest}  ·  下次喝水 {next_water}"
            if state.seconds_to_activity is not None:
                summary += f"  ·  下次活动 {next_activity}"
        self.tray.next_reminder.setText(summary)
        text = (f"{self._display_status}\n\n{summary}\n\n"
                f"今天休息 {rests} 次  ·  喝水 {water}/{self.scheduler.water.daily_goal} 次"
                f"  ·  活动 {activity} 次")
        if self._history_issue:
            text += f"\n{self._history_issue}"
        if self.window.headline.text() != text:
            self.window.headline.setText(text)

    def close(self) -> None:
        self.timer.stop()
        self.popup.hide()
        if self._history is not None:
            self._history.close()


def _remaining(seconds: int | None) -> str:
    if seconds is None:
        return "停用或时段外"
    if seconds == 0:
        return "已到时间"
    return f"{(seconds + 59) // 60} 分钟"
