"""Keyboard-operable compact controls shared by the desktop pages."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractButton

from luma_desktop.ui.theme import ACCENT, CARD, FIELD_BORDER, MUTED, PRIMARY, SELECTED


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
