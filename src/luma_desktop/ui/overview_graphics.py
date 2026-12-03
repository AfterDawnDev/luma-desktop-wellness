"""Paint the overview's countdown ring and small temperature chart."""

from math import cos, sin, tau

from PySide6.QtCore import QPointF, QRectF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QPixmap
from PySide6.QtWidgets import QFrame, QWidget

from luma_desktop.display.schedule import LOWEST_KELVIN, NEUTRAL_KELVIN
from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.color_curve import smooth_path
from luma_desktop.ui.theme import CARD, TIMER_ORANGE, WATER_FILL


class RestCard(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setProperty("role", "overviewRest")

    def paintEvent(self, event) -> None:
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        bounds = QRectF(self.rect()).adjusted(1, 1, -1, -1)
        clip = QPainterPath()
        clip.addRoundedRect(bounds, 22, 22)
        painter.setClipPath(clip)
        painter.setPen(Qt.PenStyle.NoPen)
        width, bottom = bounds.width(), bounds.bottom()
        for rise, color in ((39, "#44FFBA61"), (21, "#36FFD08A")):
            wave = QPainterPath(QPointF(0, bottom))
            wave.cubicTo(width * .34, bottom - rise * .6, width * .47, bottom + rise * .25,
                         width * .67, bottom - rise * .62)
            wave.cubicTo(width * .83, bottom - rise * 1.5, width * .94, bottom - rise * 1.08,
                         width + 1, bottom - rise * .89)
            wave.lineTo(width + 1, bottom)
            wave.closeSubpath()
            painter.setBrush(QColor(color))
            painter.drawPath(wave)


class CountdownRing(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._progress = 0.0
        self.setMinimumSize(164, 192)

    def sizeHint(self) -> QSize:
        return QSize(210, 208)

    def set_progress(self, progress: float) -> None:
        if self._progress != progress:
            self._progress = progress
            self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        center = QRectF(self.rect()).center()
        radius = min(self.width(), self.height()) / 2 - 9
        circle = QRectF(center.x() - radius, center.y() - radius, 2 * radius, 2 * radius)
        track = QLinearGradient(circle.topLeft(), circle.bottomRight())
        track.setColorAt(0, QColor("#FDE4CB"))
        track.setColorAt(1, QColor("#FFFDFA"))
        painter.setPen(QPen(QBrush(track), 9))
        painter.drawEllipse(circle)

        if self._progress > 0:
            fraction = min(1.0, self._progress)
            painter.setPen(QPen(QColor(TIMER_ORANGE), 9, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
            painter.drawArc(circle, 90 * 16, round(-360 * 16 * fraction))
            angle = tau * fraction
            end = center + QPointF(radius * sin(angle), -radius * cos(angle))
            painter.setPen(QPen(QColor(TIMER_ORANGE), 2.5))
            painter.setBrush(QColor(CARD))
            painter.drawEllipse(end, 5.5, 5.5)


class TemperaturePreview(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self._temperatures: tuple[int, ...] = ()
        self.setMinimumSize(116, 56)

    def sizeHint(self) -> QSize:
        return QSize(258, 65)

    def set_preferences(self, preferences: DisplayPreferences) -> None:
        if preferences.work_time:
            temperatures = tuple(preferences.effective_kelvin(kelvin) for _, _, kelvin in preferences.schedule)
        elif preferences.automatic:
            temperatures = ()
        else:
            target = preferences.effective_kelvin(preferences.manual_kelvin)
            temperatures = (target, target)
        if temperatures != self._temperatures:
            self._temperatures = temperatures
            self.setAccessibleName("色温预览，" + "，".join(f"{kelvin} K" for kelvin in temperatures)
                                   if temperatures else "")
            self.update()

    def paintEvent(self, event) -> None:
        if not self._temperatures:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        area = QRectF(self.rect()).adjusted(8, 9, -8, -16)
        points = [
            QPointF(area.left() + index * area.width() / (len(self._temperatures) - 1),
                    area.bottom() - (kelvin - LOWEST_KELVIN) * area.height() / (NEUTRAL_KELVIN - LOWEST_KELVIN))
            for index, kelvin in enumerate(self._temperatures)
        ]
        path = smooth_path(points)
        fill = QPainterPath(path)
        fill.lineTo(area.right(), self.height() - 2)
        fill.lineTo(area.left(), self.height() - 2)
        fill.closeSubpath()
        tint = QLinearGradient(area.topLeft(), area.topRight())
        tint.setColorAt(0, QColor("#60439CFA"))
        tint.setColorAt(.62, QColor("#65FFB24F"))
        tint.setColorAt(1, QColor("#38FFB24F"))
        scale = self.devicePixelRatioF()
        shade = QPixmap(self.size() * scale)
        shade.setDevicePixelRatio(scale)
        shade.fill(Qt.GlobalColor.transparent)
        wash = QPainter(shade)
        wash.setRenderHint(QPainter.RenderHint.Antialiasing)
        wash.fillPath(fill, tint)
        fade = QLinearGradient(0, area.top(), 0, self.height())
        fade.setColorAt(0, Qt.GlobalColor.black)
        fade.setColorAt(1, Qt.GlobalColor.transparent)
        wash.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
        wash.fillRect(self.rect(), fade)
        wash.end()
        painter.drawPixmap(0, 0, shade)

        stroke = QLinearGradient(area.topLeft(), area.topRight())
        stroke.setColorAt(0, QColor(WATER_FILL))
        stroke.setColorAt(.32, QColor("#60AEF5"))
        stroke.setColorAt(.60, QColor(TIMER_ORANGE))
        stroke.setColorAt(1, QColor("#FFB34D"))
        painter.setPen(QPen(QBrush(stroke), 2.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawPath(path)
        if len(points) > 2:
            painter.setBrush(QColor(CARD))
            for point in points:
                painter.drawEllipse(point, 4.2, 4.2)
