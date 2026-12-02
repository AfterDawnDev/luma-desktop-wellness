"""Five evenly spaced temperature controls for the daily stages."""

from PySide6.QtCore import QPointF, QRectF, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QFont, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, STAGE_NAMES, Schedule
from luma_desktop.ui.theme import MUTED, TEXT


_WARM, _COOL, _STEP = 2500, 6500, 50
_STAGE_COLORS = ("#479DDC", "#66B8E8", "#F0BE32", "#F2A43A", "#F18B4D")
_TRACK_INSET = 17


class ColorCurve(QWidget):
    edit_finished = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._schedule = GUANGDONG_SCHEDULE
        self._limits = (_WARM, _COOL)
        self._selected = 0
        self._dragging = False
        self._changed_in_drag = False
        self.setMinimumHeight(199)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setToolTip("上下拖动圆点改变色温。用左右键切换时段，上下键调节。")
        self._describe_selection()

    def sizeHint(self) -> QSize:
        return QSize(560, 212)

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
        return QRectF(self.rect()).adjusted(53, 6, -8, -56)

    def _temperature(self, index: int) -> int:
        kelvin = self._schedule[index][2]
        return min(self._limits[1], max(self._limits[0], kelvin))

    @staticmethod
    def _y(kelvin: int, area: QRectF) -> float:
        return (area.top() + _TRACK_INSET + (kelvin - _WARM) *
                (area.height() - 2 * _TRACK_INSET) / (_COOL - _WARM))

    def _handle(self, index: int, area: QRectF) -> QPointF:
        return QPointF(
            area.left() + (index + 0.5) * area.width() / len(STAGE_NAMES),
            self._y(self._temperature(index), area),
        )

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = self._area()
        background = QLinearGradient(area.topLeft(), area.topRight())
        background.setColorAt(0, QColor("#E2EFFA"))
        background.setColorAt(.18, QColor("#DAEBFA"))
        background.setColorAt(.49, QColor("#FFF8DF"))
        background.setColorAt(.73, QColor("#FFF0DC"))
        background.setColorAt(1, QColor("#FAE4D8"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(background)
        painter.drawRoundedRect(area, 12, 12)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        axis_font = QFont(self.font())
        axis_font.setPixelSize(12)
        painter.setFont(axis_font)
        painter.setPen(QColor(MUTED))
        for kelvin in range(_WARM, _COOL + 1, 1000):
            label = QRectF(0, self._y(kelvin, area) - 9, area.left() - 9, 18)
            painter.drawText(label, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
                             f"{kelvin} K")

        points = [self._handle(index, area) for index in range(len(STAGE_NAMES))]
        guide = QPen(QColor("#38677788"), 1, Qt.PenStyle.DashLine)
        guide.setDashPattern([2, 3])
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
        line = QLinearGradient(points[0].x(), 0, points[-1].x(), 0)
        for index, color in enumerate(_STAGE_COLORS):
            line.setColorAt(index / (len(_STAGE_COLORS) - 1), QColor(color))
        painter.setPen(QPen(QColor("#CCFFFFFF"), 4.5,
                            Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(path)
        painter.setPen(QPen(QBrush(line), 2.2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(path)

        stage_font = QFont(self.font())
        stage_font.setPixelSize(14)
        stage_font.setWeight(QFont.Weight.DemiBold)
        value_font = QFont(self.font())
        value_font.setPixelSize(13)
        for index, (name, center) in enumerate(zip(STAGE_NAMES, points)):
            selected = index == self._selected and self.hasFocus()
            color = QColor(_STAGE_COLORS[index])
            halo = QColor(color)
            halo.setAlpha(60 if selected else 24)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(halo)
            painter.drawEllipse(center, 11 if selected else 9.6, 11 if selected else 9.6)
            painter.setBrush(QColor("#FFFFFF"))
            painter.setPen(QPen(color, 2.5))
            painter.drawEllipse(center, 6.8, 6.8)
            self._draw_drag_arrows(painter, center)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FBE4CC" if selected else "#FAEDE2"))
            value = QRectF(center.x() - 34, area.bottom() + 28, 68, 23)
            painter.drawRoundedRect(value, 11.5, 11.5)
            painter.setPen(QColor(TEXT))
            label = QRectF(center.x() - 36, area.bottom() + 5, 72, 21)
            painter.setFont(stage_font)
            painter.drawText(label, Qt.AlignmentFlag.AlignCenter, name)
            painter.setFont(value_font)
            painter.drawText(value, Qt.AlignmentFlag.AlignCenter, f"{self._temperature(index)} K")

    @staticmethod
    def _draw_drag_arrows(painter: QPainter, center: QPointF) -> None:
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#8D9293"))
        for direction in (-1, 1):
            x, y = center.x(), center.y() + 12 * direction
            arrow = QPolygonF([
                QPointF(x - 3.5, y), QPointF(x + 3.5, y), QPointF(x, y + 4 * direction),
            ])
            painter.drawPolygon(arrow)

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
            top, bottom = self._y(_WARM, area), self._y(_COOL, area)
            relative = (event.position().y() - top) / (bottom - top)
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
