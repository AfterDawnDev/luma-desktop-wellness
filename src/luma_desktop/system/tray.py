"""The resident application menu."""

from collections.abc import Callable

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from luma_desktop import APP_NAME


class TrayIcon(QSystemTrayIcon):
    def __init__(
        self, icon: QIcon, window: QWidget, open_window: Callable, quit_app: Callable,
    ) -> None:
        super().__init__(icon, window)
        self._open_window = open_window
        self.setToolTip(APP_NAME)
        self._menu = QMenu(window)
        self._menu.setWindowFlag(Qt.WindowType.FramelessWindowHint)
        self._menu.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._menu.addAction("打开 Luma", open_window)
        self._menu.addSeparator()
        self._menu.addAction("退出 Luma", quit_app)
        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

    @Slot(QSystemTrayIcon.ActivationReason)
    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self._open_window()
