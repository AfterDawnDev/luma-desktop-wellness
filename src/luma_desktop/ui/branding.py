"""Illustrations for Luma and its small Windows icon."""

from functools import lru_cache
from pathlib import Path

from PySide6.QtCore import QRect, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QImageReader, QPixmap
from PySide6.QtWidgets import QLabel


_ASSETS = Path(__file__).parent / "assets"
# The source PNGs retain their original transparency. Ignore their unused outer margins.
_FRAMES = {
    "head": QRect(206, 227, 873, 765),
    "sleep": QRect(204, 111, 1343, 720),
    "stretch": QRect(248, 123, 930, 837),
}


@lru_cache(maxsize=16)
def _pixmap(name: str, width: int, height: int, scale: float) -> QPixmap:
    reader = QImageReader(str(_ASSETS / f"cat-{name}.png"))
    reader.setClipRect(_FRAMES[name])
    image = reader.read()
    pixmap = QPixmap.fromImage(image).scaled(
        round(width * scale), round(height * scale),
        Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation,
    )
    pixmap.setDevicePixelRatio(scale)
    return pixmap


def mascot(name: str, width: int, height: int) -> QLabel:
    label = QLabel()
    label.setFixedSize(width, height)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setPixmap(_pixmap(name, width, height, QGuiApplication.instance().devicePixelRatio()))
    return label


def app_icon() -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64, 128):
        icon.addPixmap(_pixmap("head", size, size, 1.0))
    return icon
