"""A scalable mark used by the window and the tray."""

from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap


def app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 128):
        raster = QPixmap(size, size)
        raster.fill(Qt.GlobalColor.transparent)
        painter = QPainter(raster)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.scale(size / 64, size / 64)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#5489C8"))
        painter.drawRoundedRect(QRectF(2, 2, 60, 60), 17, 17)
        pen = QPen(QColor("#FFFFFF"), 5.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawArc(QRectF(17, 17, 30, 30), 35 * 16, 278 * 16)
        painter.end()
        icon.addPixmap(raster)
    return icon
