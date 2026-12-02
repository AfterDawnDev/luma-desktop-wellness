"""Five evenly spaced temperature controls for the daily stages."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import QWidget

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, STAGE_NAMES, Schedule
from luma_desktop.ui.theme import ACCENT, CARD, MUTED, TEXT


_WARM, _COOL, _STEP = 2500, 6500, 50


class ColorCurve(QWidget):
    edit_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._schedule = GUANGDONG_SCHEDULE
        self._limits = (_WARM, _COOL)
        self._selected = 0
        self._dragging = False
        self._changed_in_drag = False
        self.setMinimumHeight(194)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip("上下拖动圆点改变色温。用左右键切换时段，上下键调节。")
        self._describe_selection()

    def sizeHint(self) -> QSize:
        return QSize(510, 196)

    @property
    def schedule(self) -> Schedule:
        return self._schedule

    def set_schedule(self, schedule: Schedule) -> None:
        self._schedule = schedule
        self._describe_selection()
        self.update()

    def set_limits(self, minimum: int, maximum: int) -> None:
        self._limits = (minimum, maximum)
        self._describe_selection()
        self.update()

    def _area(self) -> QRectF:
        return QRectF(self.rect()).adjusted(54, 10, -12, -64)

    def _temperature(self, index: int) -> int:
        kelvin = self._schedule[index][2]
        return min(self._limits[1], max(self._limits[0], kelvin))

    def _handle(self, index: int, area: QRectF) -> QPointF:
        return QPointF(
            area.left() + (index + 0.5) * area.width() / len(STAGE_NAMES),
            area.top() + (self._temperature(index) - _WARM) * area.height() / (_COOL - _WARM),
        )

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
            painter.setPen(QPen(QColor("#40796044"), 1))
            painter.drawLine(QPointF(area.left(), y), QPointF(area.right(), y))
            painter.setPen(QColor(MUTED))
            label = QRectF(0, y - 9, area.left() - 8, 18)
            painter.drawText(label, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f"{kelvin} K")

        points = [self._handle(index, area) for index in range(len(STAGE_NAMES))]
        guide = QPen(QColor("#55796044"), 1, Qt.PenStyle.DashLine)
        painter.setPen(guide)
        for point in points:
            painter.drawLine(QPointF(point.x(), area.top() + 3),
                             QPointF(point.x(), area.bottom() - 3))

        path = QPainterPath(points[0])
        for start, end in zip(points, points[1:]):
            distance = (end.x() - start.x()) / 3
            path.cubicTo(
                QPointF(start.x() + distance, start.y()),
                QPointF(end.x() - distance, end.y()),
                end,
            )
        line = QLinearGradient(area.topLeft(), area.bottomLeft())
        line.setColorAt(0, QColor(ACCENT))
        line.setColorAt(.45, QColor("#B86D16"))
        line.setColorAt(1, QColor("#3773B1"))
        painter.setPen(QPen(QBrush(line), 2.5))
        painter.drawPath(path)

        for index, (name, center) in enumerate(zip(STAGE_NAMES, points)):
            selected = index == self._selected and self.hasFocus()
            if selected:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor("#FAD5AF"))
                painter.drawEllipse(center, 12, 12)
            painter.setPen(QPen(QColor(ACCENT), 2.5))
            painter.setBrush(QColor(CARD))
            painter.drawEllipse(center, 7, 7)

            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FAD5AF" if selected else "#FCF0E3"))
            value = QRectF(center.x() - 32, area.bottom() + 28, 64, 24)
            painter.drawRoundedRect(value, 10, 10)
            painter.setPen(QColor(TEXT))
            label = QRectF(center.x() - 36, area.bottom() + 5, 72, 21)
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, name)
            painter.drawText(value, Qt.AlignmentFlag.AlignCenter, f"{self._temperature(index)} K")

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
            current = self._temperature(self._selected)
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
        self.update()
        return True

    def _describe_selection(self) -> None:
        stage = STAGE_NAMES[self._selected]
        self.setAccessibleName(f"作息色温曲线，{stage} {self._temperature(self._selected)} K")
