"""Software dimming overlays that pass mouse and keyboard input through."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QWidget


class SoftwareDimmer:
    def __init__(self, app: QGuiApplication) -> None:
        self.app = app
        self._overlays = {}
        self._percent = 0
        app.screenAdded.connect(self._screen_added)
        app.screenRemoved.connect(self._screen_removed)

    def set_level(self, percent: int) -> None:
        self._percent = percent
        if not percent:
            for overlay in self._overlays.values():
                overlay.hide()
            return
        for screen in self.app.screens():
            self._screen_added(screen)

    def _screen_added(self, screen) -> None:
        if not self._percent:
            return
        overlay = self._overlays.get(screen)
        if overlay is None:
            flags = (
                Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint
                | Qt.WindowType.WindowStaysOnTopHint | Qt.WindowType.WindowTransparentForInput
                | Qt.WindowType.WindowDoesNotAcceptFocus
            )
            overlay = QWidget(None, flags)
            overlay.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
            overlay.setStyleSheet("background: black;")
            overlay.winId()
            overlay.windowHandle().setScreen(screen)
            screen.geometryChanged.connect(overlay.setGeometry)
            self._overlays[screen] = overlay
        overlay.setGeometry(screen.geometry())
        overlay.setWindowOpacity(self._percent / 100)
        overlay.show()

    def _screen_removed(self, screen) -> None:
        overlay = self._overlays.pop(screen, None)
        if overlay is not None:
            overlay.hide()
            overlay.deleteLater()

    def close(self) -> None:
        self.app.screenAdded.disconnect(self._screen_added)
        self.app.screenRemoved.disconnect(self._screen_removed)
        for screen in tuple(self._overlays):
            self._screen_removed(screen)
