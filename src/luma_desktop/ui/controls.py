"""Keyboard-operable compact controls shared by the desktop pages."""

from PySide6.QtCore import QRectF, QSignalBlocker, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton, QComboBox, QDoubleSpinBox, QHBoxLayout, QWidget

from luma_desktop.ui.theme import ACCENT, CARD, FIELD_BORDER, MUTED, PRIMARY, SELECTED


class _AmountSpinBox(QDoubleSpinBox):
    def textFromValue(self, value: float) -> str:
        text = super().textFromValue(value)
        decimal = self.locale().decimalPoint()
        return text.rstrip("0").rstrip(decimal) if decimal in text else text


class DurationField(QWidget):
    """Edit a duration in two units while returning the original whole-unit value."""

    valueChanged = Signal(int)

    def __init__(self, label: str, minimum: int, maximum: int, units: tuple[str, str]) -> None:
        super().__init__()
        self._minimum, self._maximum = minimum, maximum
        self._factor = 1
        self._number = _AmountSpinBox()
        self._number.setAccessibleName(label)
        self._number.setKeyboardTracking(False)
        self._number.setDecimals(0)
        self._number.setRange(minimum, maximum)
        self._number.setMinimumHeight(38)
        self.setFocusProxy(self._number)
        self._unit = QComboBox()
        self._unit.setProperty("role", "timeChoice")
        self._unit.setAccessibleName(f"{label}单位")
        self._unit.addItems(units)
        self._unit.setFixedSize(86, 38)
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self._number, stretch=1)
        row.addWidget(self._unit)
        self._number.valueChanged.connect(lambda _: self.valueChanged.emit(self.value()))
        self._unit.currentIndexChanged.connect(self._change_unit)

    def value(self) -> int:
        return round(self._number.value() * self._factor)

    def setValue(self, value: int) -> None:
        self._number.setValue(value / self._factor)

    def setMinimum(self, value: int) -> None:
        self._minimum = value
        self._number.setMinimum(value / self._factor)

    def _change_unit(self, index: int) -> None:
        duration = self.value()
        self._factor = 60 if index else 1
        with QSignalBlocker(self._number):
            self._number.setDecimals(2 if index else 0)
            self._number.setRange(self._minimum / self._factor, self._maximum / self._factor)
            self.setValue(duration)


class ToggleSwitch(QAbstractButton):
    """An on/off switch with the usual checked and toggled button API."""

    def __init__(self, label: str) -> None:
        super().__init__()
        self.setAccessibleName(label)
        self.setToolTip(label)
        self.setCheckable(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setFixedSize(62, 38)

    def mousePressEvent(self, event) -> None:
        if self.focusPolicy() == Qt.FocusPolicy.TabFocus and event.button() == Qt.MouseButton.LeftButton:
            self.clearFocus()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        track = QRectF(2, 2, 58, 34)
        if self.hasFocus():
            painter.setPen(QPen(QColor(ACCENT), 1))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawRoundedRect(QRectF(0.5, 0.5, 61, 37), 18, 18)
        painter.setPen(Qt.PenStyle.NoPen)
        if self.isEnabled():
            track_color = PRIMARY if self.isChecked() else MUTED
        else:
            track_color = SELECTED if self.isChecked() else FIELD_BORDER
        painter.setBrush(QColor(track_color))
        painter.drawRoundedRect(track, 17, 17)
        painter.setBrush(QColor(CARD))
        knob_left = track.right() - 29 if self.isChecked() else track.left() + 4
        painter.drawEllipse(QRectF(knob_left, track.top() + 4, 26, 26))
