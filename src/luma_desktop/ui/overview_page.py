"""The overview for live reminders, today's counts, and quick actions."""

from html import escape

from PySide6.QtCore import QSignalBlocker, QSize, Qt
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QFrame, QGraphicsDropShadowEffect, QGridLayout, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QVBoxLayout, QWidget,
)

from luma_desktop.reminders.scheduler import Snapshot
from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.icons import glyph
from luma_desktop.ui.overview_graphics import CountdownRing, RestCard, TemperaturePreview
from luma_desktop.ui.page import card
from luma_desktop.ui.theme import ACCENT, ACTION_GAP, ACTION_INSET, ACTION_MARK, MUTED, TIMER_ORANGE, WATER


def _label(text: str = "", role: str = "") -> QLabel:
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    return label


def _mark(icon: str, size: int, role: str, color: str) -> QFrame:
    frame = QFrame()
    frame.setProperty("role", role)
    frame.setFixedSize(size, size)
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(0, 0, 0, 0)
    symbol = QLabel()
    symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)
    symbol.setPixmap(glyph(icon, 30 if size >= 50 else 23, color))
    layout.addWidget(symbol)
    return frame


def _progress(name: str, role: str) -> QProgressBar:
    progress = QProgressBar()
    progress.setProperty("role", role)
    progress.setTextVisible(False)
    progress.setAccessibleName(name)
    progress.setMinimumWidth(38)
    return progress


def _number(label: QLabel, value: str, size: int) -> None:
    number, separator, unit = value.partition(" ")
    if number.replace("/", "").isdigit() and separator:
        numerator, _, denominator = number.partition("/")
        if len(numerator) > 2 and unit != "K":
            size = max(16, size * 2 // len(numerator))
        suffix = f" / {denominator} {unit}" if denominator else f" {unit}"
        html = (f'<nobr><span style="font-size:{size}px; font-weight:700">{escape(numerator)}</span>'
                f'<span style="font-size:14px; font-weight:600">{escape(suffix)}</span></nobr>')
    else:
        html = f'<span style="font-size:15px; font-weight:600">{escape(value)}</span>'
    if label.text() != html:
        label.setText(html)
        label.setAccessibleName(value)


def _rest_time(seconds: int | None) -> str:
    if seconds is None:
        return "—"
    minutes, remainder = divmod(seconds, 60)
    if minutes >= 60:
        hours, minutes = divmod(minutes, 60)
        return f"{hours}:{minutes:02d}:{remainder:02d}"
    return f"{minutes:02d}:{remainder:02d}"


def _water_time(seconds: int | None) -> str:
    if seconds is None:
        return "时段外或停用"
    if seconds == 0:
        return "该喝水了"
    if seconds < 60:
        return f"{seconds} 秒"
    return f"{(seconds + 59) // 60} 分钟"


class OverviewPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._values = dict.fromkeys(("display", "rest", "water", "today"), "—")
        self._records: dict[str, QLabel] = {}
        self._pause_icons = tuple(glyph(name, 23, TIMER_ORANGE, 3.4) for name in ("pause", "resume"))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 2, 7, 14)
        layout.setSpacing(16)
        dashboard = QHBoxLayout()
        dashboard.setContentsMargins(0, 0, 0, 0)
        dashboard.setSpacing(17)
        rest_card = self._rest_card()
        dashboard.addWidget(rest_card, stretch=1)
        right = QVBoxLayout()
        right.setSpacing(16)
        hydration_card, today_card = self._hydration_card(), self._today_card()
        right.addWidget(hydration_card)
        right.addWidget(today_card, stretch=1)
        dashboard.addLayout(right, stretch=1)
        layout.addLayout(dashboard, stretch=3)
        display_card, pause = self._display_card(), self._pause_action()
        layout.addWidget(display_card)
        layout.addWidget(pause)
        for panel in (rest_card, hydration_card, today_card, display_card, pause):
            shadow = QGraphicsDropShadowEffect(panel)
            shadow.setBlurRadius(19)
            shadow.setOffset(0, 5)
            shadow.setColor(QColor("#283F2718"))
            panel.setGraphicsEffect(shadow)

        self.history_status = _label(role="alert")
        self.history_status.setWordWrap(True)
        self.history_status.setTextFormat(Qt.TextFormat.PlainText)
        self.history_status.hide()
        layout.addWidget(self.history_status)
        layout.addStretch(1)
        self._set_pause_label(False)

    def _rest_card(self) -> QFrame:
        frame = RestCard()
        row = QHBoxLayout(frame)
        row.setContentsMargins(15, 12, 17, 12)
        row.setSpacing(12)
        self._ring = CountdownRing()
        contents = QVBoxLayout(self._ring)
        contents.setContentsMargins(0, 0, 0, 0)
        contents.setSpacing(3)
        contents.addStretch()
        symbol = QLabel()
        symbol.setPixmap(glyph("Break", 33))
        contents.addWidget(symbol, alignment=Qt.AlignmentFlag.AlignHCenter)
        self._rest_title = _label("下次休息", "reminderLabel")
        contents.addWidget(self._rest_title, alignment=Qt.AlignmentFlag.AlignHCenter)
        self._rest_value = _label("—", "countdown")
        contents.addWidget(self._rest_value, alignment=Qt.AlignmentFlag.AlignHCenter)
        self._focus = _label("继续专注", "caption")
        contents.addWidget(self._focus, alignment=Qt.AlignmentFlag.AlignHCenter)
        contents.addStretch()
        row.addWidget(self._ring, stretch=1)
        rule = QFrame()
        rule.setProperty("role", "rule")
        rule.setFixedSize(1, 106)
        row.addWidget(rule, alignment=Qt.AlignmentFlag.AlignVCenter)
        self._hero_pause = QPushButton()
        self._hero_pause.setProperty("role", "ringPause")
        self._hero_pause.setFixedSize(43, 43)
        self._hero_pause.setIconSize(QSize(24, 24))
        row.addWidget(self._hero_pause, alignment=Qt.AlignmentFlag.AlignVCenter)
        return frame

    def _hydration_card(self) -> QFrame:
        row = QHBoxLayout()
        row.setSpacing(9)
        row.addWidget(_mark("Hydration", 44, "overviewWaterMark", WATER))
        details = QVBoxLayout()
        details.setSpacing(1)
        details.addWidget(_label("补水", "reminderLabel"))
        self._water_value = _label("—", "homeNumber")
        details.addWidget(self._water_value)
        row.addLayout(details)
        self._water_timer_progress = _progress("距离下次喝水的进度", "waterProgress")
        row.addWidget(self._water_timer_progress, stretch=1)
        frame = card(row)
        frame.setProperty("role", "overviewWater")
        frame.setMinimumHeight(90)
        return frame

    def _today_card(self) -> QFrame:
        self._rest_progress = _progress("今日已完成休息占已处理休息的比例", "restProgress")
        self._water_progress = _progress("今日喝水目标进度", "waterProgress")
        rows = QGridLayout()
        rows.setHorizontalSpacing(8)
        rows.setVerticalSpacing(8)
        rows.setColumnStretch(3, 1)
        for index, (icon, name, role, accent, progress) in enumerate((
            ("Break", "休息", "overviewWarmMark", ACCENT, self._rest_progress),
            ("Hydration", "补水", "overviewWaterMark", WATER, self._water_progress),
        )):
            rows.addWidget(_mark(icon, 34, role, accent), index, 0)
            rows.addWidget(_label(name), index, 1)
            self._records[icon] = _label("—", "homeNumber")
            rows.addWidget(self._records[icon], index, 2)
            rows.addWidget(progress, index, 3)
        frame = card(_label("今日记录", "section"), rows)
        frame.setProperty("role", "overviewGlass")
        frame.layout().setContentsMargins(18, 10, 18, 10)
        return frame

    def _display_card(self) -> QFrame:
        row = QHBoxLayout()
        row.setSpacing(ACTION_GAP)
        row.addWidget(_mark("Display", ACTION_MARK, "overviewWarmMark", TIMER_ORANGE),
                      alignment=Qt.AlignmentFlag.AlignVCenter)
        details = QVBoxLayout()
        details.setSpacing(2)
        details.addWidget(_label("屏幕色温", "reminderLabel"))
        self._temperature = _label("", "homeNumber")
        self._temperature.setMinimumHeight(44)
        self._temperature.hide()
        details.addWidget(self._temperature)
        row.addLayout(details)
        rule = QFrame()
        rule.setProperty("role", "rule")
        rule.setFixedSize(1, 43)
        row.addWidget(rule, alignment=Qt.AlignmentFlag.AlignVCenter)
        self._temperature_preview = TemperaturePreview()
        row.addWidget(self._temperature_preview, stretch=1)
        self.color = ToggleSwitch("启用色温")
        self.color.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.color.toggled.connect(self._hide_temperature_when_off)
        row.addWidget(self.color)
        frame = card(row)
        frame.setProperty("role", "overviewGlass")
        frame.layout().setContentsMargins(ACTION_INSET - 1, 11, ACTION_INSET - 1, 11)
        return frame

    def _pause_action(self) -> QPushButton:
        self.pause = QPushButton()
        self.pause.setCheckable(True)
        self.pause.setProperty("role", "overviewPause")
        self.pause.setMinimumHeight(63)
        self.pause.toggled.connect(self._set_pause_label)
        self._hero_pause.clicked.connect(self.pause.click)
        overlay = QHBoxLayout(self.pause)
        overlay.setContentsMargins(ACTION_INSET, 0, ACTION_INSET, 0)
        self._pause_mark = QLabel()
        self._pause_mark.setFixedSize(ACTION_MARK, ACTION_MARK)
        self._pause_mark.setProperty("role", "pauseMark")
        self._pause_mark.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._pause_mark.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        overlay.addWidget(self._pause_mark, alignment=Qt.AlignmentFlag.AlignVCenter)
        overlay.addStretch()
        arrow = QLabel()
        arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        arrow.setPixmap(glyph("next", 16, MUTED))
        overlay.addWidget(arrow)
        return self.pause

    def _set_pause_label(self, paused: bool) -> None:
        text = "恢复提醒" if paused else "暂停提醒"
        self.pause.setText(text)
        self._pause_mark.setPixmap(self._pause_icons[paused])
        self._hero_pause.setIcon(QIcon(self._pause_icons[paused]))
        self._hero_pause.setAccessibleName(text)
        self._hero_pause.setToolTip(text)

    def present(
        self, display: str, state: Snapshot, *, rests: int, drinks: int, goal: int,
        responded_rests: int = 0, history_issue: str = "", focus: str = "继续专注",
    ) -> None:
        resting = state.resting is not None
        rest = _rest_time(state.rest_seconds if resting else state.seconds_to_break)
        water = _water_time(state.seconds_to_water)
        self._values.update(display=display, rest=rest, water=water)
        self._rest_value.setText(rest)
        self._rest_title.setText("本次休息剩余" if resting else "下次休息")
        if resting:
            focus = "休息结束" if state.rest_seconds == 0 else "休息中"
        elif state.seconds_to_break is None and focus == "继续专注":
            focus = "休息提醒已停用"
        elif state.seconds_to_break == 0 and focus == "继续专注":
            focus = "该休息了"
        self._focus.setText(focus)
        self._ring.set_progress(state.break_progress)

        _number(self._water_value, water, 32)
        self._water_timer_progress.setValue(round(100 * state.water_progress))
        if self.color.isChecked() and display.startswith(("色温目标 ", "色温 ")):
            reading = display.removeprefix("色温目标 ").removeprefix("色温 ").partition("（")[0]
            _number(self._temperature, reading, 33)
            self._temperature.setVisible(True)
        else:
            self._temperature.hide()

        _number(self._records["Break"], f"{rests} 次", 23)
        _number(self._records["Hydration"], f"{drinks}/{goal} 次", 23)
        self._rest_progress.setMaximum(max(responded_rests, 1))
        self._rest_progress.setValue(min(rests, responded_rests))
        self._water_progress.setMaximum(goal)
        self._water_progress.setValue(min(drinks, goal))
        self._values["today"] = f"休息 {rests} 次  ·  喝水 {drinks}/{goal} 次"
        if self.history_status.text() != history_issue:
            self.history_status.setText(history_issue)
            self.history_status.setVisible(bool(history_issue))

    def set_display_preferences(self, preferences: DisplayPreferences) -> None:
        self._temperature_preview.set_preferences(preferences)

    def value(self, key: str) -> str:
        return self._values[key]

    def set_color(self, enabled: bool) -> None:
        with QSignalBlocker(self.color):
            self.color.setChecked(enabled)
        self._hide_temperature_when_off(enabled)

    def _hide_temperature_when_off(self, enabled: bool) -> None:
        if not enabled:
            self._temperature.hide()

    def set_paused(self, paused: bool) -> None:
        with QSignalBlocker(self.pause):
            self.pause.setChecked(paused)
        self._set_pause_label(paused)
