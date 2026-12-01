"""The main overview, showing live reminders, records and quick actions."""

from html import escape

from PySide6.QtCore import QRectF, QSignalBlocker, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QSpacerItem, QVBoxLayout, QWidget,
)

from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.icons import glyph
from luma_desktop.ui.theme import ACCENT, ACTIVITY, CARD, RING, WATER


class _RecordRing(QWidget):
    def __init__(self, icon: str, accent: str) -> None:
        super().__init__()
        self.setFixedSize(68, 68)
        self._symbol = glyph(icon, 26)
        self._accent = QColor(accent)
        self._arc = 0.0

    def set_arc(self, fraction: float) -> None:
        arc = min(1.0, max(0.0, fraction))
        if self._arc != arc:
            self._arc = arc
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        circle = QRectF(5, 5, self.width() - 10, self.height() - 10)
        painter.setPen(QPen(QColor(RING), 7))
        painter.drawEllipse(circle)
        if self._arc:
            pen = QPen(self._accent, 7)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawArc(circle, 90 * 16, -round(360 * 16 * self._arc))
        inset = (self.width() - 26) // 2
        painter.drawPixmap(inset, inset, self._symbol)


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
        self._values = dict.fromkeys(("display", "rest", "water", "activity", "today"), "—")
        self._times = {}
        self._records = {}

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)
        layout.addWidget(self._upcoming())
        layout.addSpacing(30)
        layout.addWidget(_label("今日记录", "section"))
        layout.addSpacing(14)
        layout.addLayout(self._today())

        self.history_status = _label(role="alert")
        self.history_status.setWordWrap(True)
        self.history_status.setTextFormat(Qt.TextFormat.PlainText)
        self.history_status.hide()
        layout.addWidget(self.history_status)
        self._quick_gap = QSpacerItem(0, 49)
        layout.addItem(self._quick_gap)
        layout.addWidget(self._quick_actions())
        layout.addStretch()

    def _upcoming(self) -> QFrame:
        frame = _frame("upcoming")
        frame.setMinimumHeight(142)
        layout = QHBoxLayout(frame)
        layout.setContentsMargins(29, 25, 24, 22)
        layout.setSpacing(24)
        for key, title, icon in (
            ("rest", "下次休息", "Break"),
            ("water", "喝水", "Hydration"),
            ("activity", "活动", "Activity"),
        ):
            group = QHBoxLayout()
            group.setSpacing(20)
            if key == "rest":
                group.addWidget(_mark(icon, 60, "breakMark", CARD))
            else:
                layout.addWidget(_rule(74), alignment=Qt.AlignmentFlag.AlignVCenter)
            info = QVBoxLayout()
            info.setSpacing(2)
            heading = QHBoxLayout()
            heading.setSpacing(6)
            if key != "rest":
                heading.addWidget(_mark(icon, 28, "hintMark", ACCENT))
            heading.addWidget(_label(title, "reminderLabel"))
            heading.addStretch()
            info.addLayout(heading)
            value = _label("—")
            value.setWordWrap(True)
            info.addWidget(value)
            self._times[key] = value
            group.addLayout(info)
            layout.addLayout(group, stretch=2 if key == "rest" else 1)
        return frame

    def _today(self) -> QHBoxLayout:
        layout = QHBoxLayout()
        layout.setSpacing(24)
        for icon, title, accent in (
            ("Break", "休息", RING), ("Hydration", "喝水", WATER), ("Activity", "活动", ACTIVITY),
        ):
            if self._records:
                layout.addWidget(_rule(54), alignment=Qt.AlignmentFlag.AlignVCenter)
            group = QHBoxLayout()
            group.setSpacing(16)
            ring = _RecordRing(icon, accent)
            group.addWidget(ring)
            details = QVBoxLayout()
            details.setSpacing(1)
            details.addStretch()
            details.addWidget(_label(title, "reminderLabel"))
            count = _label("—")
            details.addWidget(count)
            details.addStretch()
            group.addLayout(details)
            group.addStretch()
            layout.addLayout(group, stretch=1)
            self._records[icon] = (ring, count)
        return layout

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
        self, display: str, rest: str, water: str, activity: str, *,
        rests: int, drinks: int, goal: int, moves: int, history_issue: str = "",
    ) -> None:
        self._values.update(display=display, rest=rest, water=water, activity=activity)
        for name, label in self._times.items():
            _number(label, self._values[name], 56 if name == "rest" else 38)
        temperature = display.removeprefix("色温目标 ").removeprefix("色温 ").partition("（")[0]
        _number(self._temperature, temperature, 29)
        self._temperature.setToolTip(display)

        _, rest_label = self._records["Break"]
        water_ring, water_label = self._records["Hydration"]
        activity_ring, activity_label = self._records["Activity"]
        _number(rest_label, f"{rests} 次", 33)
        _number(water_label, f"{drinks}/{goal} 次", 33)
        _number(activity_label, f"{moves} 次", 33)
        water_ring.set_arc(drinks / goal)
        activity_ring.set_arc(0.20 if moves else 0.0)
        self._values["today"] = f"休息 {rests} 次  ·  喝水 {drinks}/{goal} 次  ·  活动 {moves} 次"
        if self.history_status.text() != history_issue:
            self.history_status.setText(history_issue)
            self.history_status.setVisible(bool(history_issue))
            self._quick_gap.changeSize(0, 10 if history_issue else 49)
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
