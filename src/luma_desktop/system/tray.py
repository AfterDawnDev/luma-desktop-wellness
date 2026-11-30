"""The resident application menu."""

from collections.abc import Callable

from PySide6.QtCore import Signal, Slot
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon, QWidget

from luma_desktop import APP_NAME


class TrayIcon(QSystemTrayIcon):
    pause_requested = Signal(bool)
    def __init__(
        self, icon: QIcon, window: QWidget, open_window: Callable, quit_app: Callable,
    ) -> None:
        super().__init__(icon, window)
        self._open_window = open_window
        self.setToolTip(APP_NAME)
        self._menu = QMenu(window)
        self._menu.addAction("打开 Luma", open_window)
        self.next_reminder = self._menu.addAction("正在读取提醒状态…")
        self.next_reminder.setEnabled(False)
        self.pause = self._menu.addAction("暂停提醒")
        self.pause.setCheckable(True)
        self.pause.toggled.connect(self.pause_requested.emit)
        self.color = self._menu.addAction("本次运行启用色温")
        self.color.setCheckable(True)
        self._menu.addSeparator()
        self._menu.addAction("退出 Luma", quit_app)
        self.setContextMenu(self._menu)
        self.activated.connect(self._on_activated)

    @Slot(QSystemTrayIcon.ActivationReason)
    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self._open_window()
