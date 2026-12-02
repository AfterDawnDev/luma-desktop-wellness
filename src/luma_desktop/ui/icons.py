"""Small, single-stroke icons for the navigation and overview."""

from PySide6.QtCore import QByteArray, QRectF, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QPainter, QPixmap
from PySide6.QtSvg import QSvgRenderer

from luma_desktop.ui.theme import ACCENT, TEXT


PATHS = {
    "Overview": "M3 10.5 12 3l9 7.5 M5 9v11h5v-6h4v6h5V9",
    "Display": "M3 4h18v13H3z M8 21h8 M12 17v4",
    "Focus": "M5 21V4m0 1c5-4 9 4 14 0v10c-5 4-9-4-14 0",
    "Break": "M4 7h12v6a5 5 0 0 1-5 5H9a5 5 0 0 1-5-5z M16 8h2a2 2 0 1 1 0 4h-2 M3 21h17",
    "Hydration": "M12 3c3 4.5 6 7.5 6 11a6 6 0 1 1-12 0c0-3.5 3-6.5 6-11Z",
    "Insights": "M3 20h18 M5 20v-7h3v7 M11 20V5h3v15 M17 20v-9h3v9",
    "Settings": "M10 3h4l.6 2.6 1.8 1 2.5-.7 2 3.4-1.8 1.9v2l1.8 1.9-2 3.4-2.5-.7-1.8 1L14 21h-4"
                "l-.6-2.2-1.8-1-2.5.7-2-3.4 1.8-1.9v-2L3.1 9.3l2-3.4 2.5.7 1.8-1z "
                "M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0",
    "pause": "M9 5v14 M15 5v14",
    "resume": "M8 5l11 7-11 7z",
}


def glyph(name: str, size: int, color: str = TEXT) -> QPixmap:
    svg = QSvgRenderer(QByteArray(
        (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
         f'<path d="{PATHS[name]}" fill="none" stroke="{color}" stroke-width="1.8" '
         'stroke-linecap="round" stroke-linejoin="round"/></svg>').encode("ascii"),
    ))
    scale = QGuiApplication.instance().devicePixelRatio()
    pixmap = QPixmap(round(size * scale), round(size * scale))
    pixmap.setDevicePixelRatio(scale)
    pixmap.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pixmap)
    svg.render(painter, QRectF(0, 0, size, size))
    painter.end()
    return pixmap


def section_icon(name: str) -> QIcon:
    if name not in PATHS:
        return QIcon()
    icon = QIcon(glyph(name, 21))
    icon.addPixmap(glyph(name, 21, ACCENT), QIcon.Mode.Selected)
    return icon
