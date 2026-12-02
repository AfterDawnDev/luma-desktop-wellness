"""The main overview, showing live reminders, records and quick actions."""

from html import escape

from PySide6.QtCore import QSignalBlocker, Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton, QSpacerItem, QVBoxLayout, QWidget,
)

from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.icons import glyph
from luma_desktop.ui.theme import ACCENT, CARD, WATER


def _label(text: str = "", role: str = "") -> QLabel:
    label = QLabel(text)
    if role:
        label.setProperty("role", role)
    return label


def _frame(role: str) -> QFrame:
    frame = QFrame()
    frame.setProperty("role", role)
    return frame


def _rule(height: int) -> QFrame:
    frame = _frame("rule")
    frame.setFixedSize(1, height)
    return frame


def _mark(icon: str, size: int, role: str, color: str) -> QFrame:
    frame = _frame(role)
    frame.setFixedSize(size, size)
    layout = QHBoxLayout(frame)
    layout.setContentsMargins(0, 0, 0, 0)
    symbol = _label()
    symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)
    symbol.setPixmap(glyph(icon, 28 if size > 30 else 18, color))
    layout.addWidget(symbol)
    return frame


def _number(label: QLabel, value: str, size: int) -> None:
    """Use a smaller unit or fallback status next to the prominent number."""
    number, separator, unit = value.partition(" ")
    if number.replace("/", "").isdigit() and separator:
        numerator, _, denominator = number.partition("/")
        if len(numerator) > 2 and unit != "K":
            size = max(17, size * 2 // len(numerator))
        suffix = f"/{denominator} {unit}" if denominator else f" {unit}"
        html = (f'<nobr><span style="font-size:{size}px; font-weight:700">{escape(numerator)}</span>'
                f'<span style="font-size:16px; font-weight:600">{escape(suffix)}</span></nobr>')
    else:
        html = f'<span style="font-size:16px; font-weight:600">{escape(value)}</span>'
    if label.text() != html:
        label.setText(html)
        label.setAccessibleName(value)


class OverviewPage(QWidget):
    """Receives formatted reminder times and the underlying daily counts."""

    def __init__(self) -> None:
        super().__init__()
        self._values = dict.fromkeys(("display", "rest", "water", "today"), "—")
        self._times = {}
        self._records = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._upcoming())
        layout.addSpacing(24)
        layout.addWidget(_label("今日记录", "section"))
        layout.addSpacing(14)
        layout.addWidget(self._today())

        self.history_status = _label(role="alert")
        self.history_status.setWordWrap(True)
        self.history_status.setTextFormat(Qt.TextFormat.PlainText)
        self.history_status.hide()
        layout.addWidget(self.history_status)
        self._quick_gap = QSpacerItem(0, 24)
        layout.addItem(self._quick_gap)
        layout.addWidget(self._quick_actions())
        layout.addStretch()

    def _upcoming(self) -> QFrame:
        frame = _frame("upcoming")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(14, 14, 15, 14)
        layout.setSpacing(14)
        for key, title, icon in (
            ("rest", "休息", "Break"),
            ("water", "喝水", "Hydration"),
        ):
            group = _frame("breakFocus") if key == "rest" else QWidget()
            row = QHBoxLayout(group)
            row.setSpacing(12)
            if key == "rest":
                row.setContentsMargins(12, 12, 16, 12)
                row.addWidget(_mark(icon, 62, "breakMark", CARD))
            else:
                row.setContentsMargins(0, 0, 0, 0)
                layout.addWidget(_rule(46), alignment=Qt.AlignmentFlag.AlignVCenter)
                row.addWidget(_mark(icon, 44, "waterMark", WATER))
            info = QVBoxLayout()
            info.setSpacing(2)
            info.addWidget(_label(title, "reminderLabel"))
            value = _label("—")
            value.setWordWrap(True)
            info.addWidget(value)
            self._times[key] = value
            row.addLayout(info, stretch=1)
            layout.addWidget(group, stretch=3 if key == "rest" else 2)
        layout.addWidget(_rule(46), alignment=Qt.AlignmentFlag.AlignVCenter)
        focus = QHBoxLayout()
        focus.setSpacing(8)
        focus.addWidget(_mark("Focus", 35, "focusMark", "#5F783E"))
        self._focus = _label("继续专注", "reminderLabel")
        self._focus.setMinimumWidth(78)
        focus.addWidget(self._focus)
        layout.addLayout(focus, stretch=1)
        return frame

    def _today(self) -> QFrame:
        frame = _frame("recordStrip")
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(18, 13, 18, 13)
        layout.setSpacing(18)
        for icon, title, accent in (
            ("Break", "休息", ACCENT), ("Hydration", "喝水", WATER),
        ):
            if self._records:
                layout.addWidget(_rule(62), alignment=Qt.AlignmentFlag.AlignVCenter)
            column = QVBoxLayout()
            column.setSpacing(7)
            group = QHBoxLayout()
            group.setSpacing(12)
            role = "waterMark" if icon == "Hydration" else "recordBreak"
            group.addWidget(_mark(icon, 43, role, accent))
            details = QVBoxLayout()
            details.setSpacing(0)
            details.addWidget(_label(title, "reminderLabel"))
            count = _label("—")
            details.addWidget(count)
            group.addLayout(details, stretch=1)
            column.addLayout(group)
            if icon == "Hydration":
                self._water_progress = QProgressBar()
                self._water_progress.setProperty("role", "waterProgress")
                self._water_progress.setTextVisible(False)
                self._water_progress.setAccessibleName("今日喝水进度")
                column.addWidget(self._water_progress)
            else:
                column.addStretch()
            layout.addLayout(column, stretch=1)
            self._records[icon] = count
        return frame

    def _quick_actions(self) -> QFrame:
        frame = _frame("quickActions")
        frame.setMinimumHeight(100)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)
        screen = _label()
        screen.setPixmap(glyph("Display", 32))
        layout.addWidget(screen)
        details = QVBoxLayout()
        details.setSpacing(2)
        details.addWidget(_label("屏幕色温", "quickLabel"))
        self._temperature = _label("—")
        self._temperature.setWordWrap(True)
        details.addWidget(self._temperature)
        layout.addLayout(details, stretch=1)
        self.color = ToggleSwitch("本次运行启用色温")
        layout.addWidget(self.color)
        layout.addSpacing(48)
        layout.addWidget(_rule(44), alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addSpacing(20)
        self.pause = QPushButton()
        self.pause.setProperty("role", "pause")
        self.pause.setCheckable(True)
        self.pause.setMinimumHeight(44)
        self.pause.setMinimumWidth(148)
        self.pause.toggled.connect(self._set_pause_label)
        self._pause_icons = QIcon(glyph("pause", 18)), QIcon(glyph("resume", 18))
        self._set_pause_label(False)
        layout.addWidget(self.pause)
        return frame

    def _set_pause_label(self, paused: bool) -> None:
        self.pause.setText("恢复提醒" if paused else "暂停提醒")
        self.pause.setIcon(self._pause_icons[paused])

    def present(
        self, display: str, rest: str, water: str, *,
        rests: int, drinks: int, goal: int, history_issue: str = "", focus: str = "继续专注",
    ) -> None:
        self._values.update(display=display, rest=rest, water=water)
        for name, label in self._times.items():
            _number(label, self._values[name], 48 if name == "rest" else 36)
        if self._focus.text() != focus:
            self._focus.setText(focus)
        temperature = display.removeprefix("色温目标 ").removeprefix("色温 ").partition("（")[0]
        _number(self._temperature, temperature, 29)
        self._temperature.setToolTip(display)

        _number(self._records["Break"], f"{rests} 次", 29)
        _number(self._records["Hydration"], f"{drinks}/{goal} 次", 29)
        self._water_progress.setMaximum(goal)
        self._water_progress.setValue(min(drinks, goal))
        self._values["today"] = f"休息 {rests} 次  ·  喝水 {drinks}/{goal} 次"
        if self.history_status.text() != history_issue:
            self.history_status.setText(history_issue)
            self.history_status.setVisible(bool(history_issue))
            self._quick_gap.changeSize(0, 10 if history_issue else 24)
            self.layout().invalidate()

    def value(self, key: str) -> str:
        return self._values[key]

    def set_color(self, enabled: bool) -> None:
        with QSignalBlocker(self.color):
            self.color.setChecked(enabled)

    def set_paused(self, paused: bool) -> None:
        with QSignalBlocker(self.pause):
            self.pause.setChecked(paused)
        self._set_pause_label(paused)
