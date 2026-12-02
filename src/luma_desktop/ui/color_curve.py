"""An editable daily colour curve with four vertically draggable targets."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, STAGE_NAMES, Schedule, kelvin_at_minute
from luma_desktop.ui.theme import ACCENT, CARD, MUTED, TEXT


_WARM, _COOL, _STEP = 2500, 6500, 50
_MINUTES = 24 * 60


class ColorCurve(QWidget):
    target_changed = Signal(int, int)
    edit_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._schedule = GUANGDONG_SCHEDULE
        self._limits = (_WARM, _COOL)
        self._selected = 0
        self._dragging = False
        self._changed_in_drag = False
        self.setMinimumHeight(188)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip("上下拖动圆点改变色温。用左右键切换时段，上下键调节。")
        self._describe_selection()

    def sizeHint(self) -> QSize:
        return QSize(510, 196)

    def set_profile(self, schedule: Schedule, minimum: int, maximum: int) -> None:
        self._schedule = schedule
        self._limits = (minimum, maximum)
        self._describe_selection()
        self.update()

    def _area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(58, 14, -15, -32)

    def _point(self, minute: int, kelvin: int, area: QRectF) -> QPointF:
        effective = min(self._limits[1], max(self._limits[0], kelvin))
        return QPointF(
            area.left() + minute * area.width() / _MINUTES,
            area.top() + (effective - _WARM) * area.height() / (_COOL - _WARM),
        )

    def _handle(self, index: int, area: QRectF) -> QPointF:
        _, end, kelvin = self._schedule[index]
        return self._point(end, kelvin, area)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = self._area()
        background = QLinearGradient(area.topLeft(), area.bottomLeft())
        background.setColorAt(0, QColor("#FFE5C9"))
        background.setColorAt(.5, QColor("#FFF9EF"))
        background.setColorAt(1, QColor("#E5F0FF"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(background)
        painter.drawRoundedRect(area, 12, 12)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        for kelvin in range(_WARM, _COOL + 1, 1000):
            y = area.top() + (kelvin - _WARM) * area.height() / (_COOL - _WARM)
            painter.setPen(QPen(QColor("#99796044"), 1))
            painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            painter.setPen(QColor(MUTED))
            label = QRectF(0, y - 9, area.left() - 8, 18)
            painter.drawText(label, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f"{kelvin} K")

        for minute in range(0, _MINUTES + 1, 6 * 60):
            x = area.left() + minute * area.width() / _MINUTES
            label = QRectF(min(x - 23, self.width() - 46), area.bottom() + 6, 46, 18)
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, f"{minute // 60:02d}:00")

        path = QPainterPath()
        boundaries = {time for stage in self._schedule for time in stage[:2]}
        samples = sorted(boundaries | set(range(0, _MINUTES + 1, 6)))
        for minute in samples:
            point = self._point(minute, kelvin_at_minute(minute, self._schedule), area)
            if minute:
                path.lineTo(point)
            else:
                path.moveTo(point)
        line = QLinearGradient(area.topLeft(), area.bottomLeft())
        line.setColorAt(0, QColor(ACCENT))
        line.setColorAt(.45, QColor("#B86D16"))
        line.setColorAt(1, QColor("#3773B1"))
        painter.setPen(QPen(QBrush(line), 2.5))
        painter.drawPath(path)

        for index in range(len(self._schedule)):
            center = self._handle(index, area)
            selected = index == self._selected and self.hasFocus()
            if selected:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#FAD5AF"))
                painter.drawEllipse(center, 12, 12)
            painter.setPen(QPen(QColor(ACCENT), 2.5))
            painter.setBrush(QColor(CARD))
            painter.drawEllipse(center, 7, 7)

        if self._dragging or self.hasFocus():
            point = self._handle(self._selected, area)
            _, _, kelvin = self._schedule[self._selected]
            label = QRectF(
                min(area.right() - 72, max(area.left(), point.x() - 36)),
                max(area.top() + 2, point.y() - 34), 72, 20,
            )
            painter.setBrush(QColor(CARD))
            painter.setPen(Qt.PenStyle.NoPen)
            painter.drawRoundedRect(label, 7, 7)
            painter.setPen(QColor(TEXT))
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, f"{kelvin} K")

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            area = self._area()
            position = event.position()
            nearest = min(range(len(self._schedule)), key=lambda index:
                          (self._handle(index, area) - position).manhattanLength())
            if (self._handle(nearest, area) - position).manhattanLength() <= 19:
                self._selected = nearest
                self._dragging = True
                self._changed_in_drag = False
                self.setFocus(Qt.FocusReason.MouseFocusReason)
                self.setCursor(Qt.CursorShape.SizeVerCursor)
                self._describe_selection()
                self.update()
                return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._dragging:
            area = self._area()
            relative = (event.position().y() - area.top()) / area.height()
            changed = self._set_target(_WARM + round(relative * (_COOL - _WARM) / _STEP) * _STEP)
            self._changed_in_drag |= changed
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        if self._dragging and event.button() == Qt.MouseButton.LeftButton:
            self._dragging = False
            self.unsetCursor()
            if self._changed_in_drag:
                self.edit_finished.emit()
            self.update()
            return
        super().mouseReleaseEvent(event)

    def keyPressEvent(self, event) -> None:
        key = event.key()
        if key in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            shift = -1 if key == Qt.Key.Key_Left else 1
            self._selected = (self._selected + shift) % len(self._schedule)
            self._describe_selection()
            self.update()
        elif key in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            _, _, current = self._schedule[self._selected]
            shift = -_STEP if key == Qt.Key.Key_Up else _STEP
            if self._set_target(current + shift):
                self.edit_finished.emit()
        else:
            super().keyPressEvent(event)

    def _set_target(self, kelvin: int) -> bool:
        start, end, current = self._schedule[self._selected]
        kelvin = min(self._limits[1], max(self._limits[0], kelvin))
        if current == kelvin:
            return False
        stages = list(self._schedule)
        stages[self._selected] = start, end, kelvin
        self._schedule = tuple(stages)
        self._describe_selection()
        self.target_changed.emit(self._selected, kelvin)
        self.update()
        return True

    def _describe_selection(self) -> None:
        stage = STAGE_NAMES[self._selected]
        self.setAccessibleName(f"作息色温曲线，{stage} {self._schedule[self._selected][2]} K")
