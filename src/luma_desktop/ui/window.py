"""The foundation window and its startup preference."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QCloseEvent, QIcon
from PySide6.QtWidgets import QCheckBox, QLabel, QPushButton, QVBoxLayout, QWidget

from luma_desktop import APP_NAME, PRODUCT_NAME


class MainWindow(QWidget):
    start_in_tray_changed = Signal(bool)
    exit_requested = Signal()

    def __init__(self, icon: QIcon, can_hide: Callable[[], bool]) -> None:
        super().__init__()
        self._can_hide = can_hide
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icon)
        self.setMinimumWidth(360)
        self.resize(450, 310)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 24, 30, 24)
        layout.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(icon.pixmap(48, 48))
        layout.addWidget(mark)
        title = QLabel(PRODUCT_NAME)
        font = title.font()
        font.setPointSize(18)
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        layout.addWidget(QLabel("轻量桌面健康助手"))
        layout.addSpacing(12)

        self.start_in_tray = QCheckBox("启动 Luma 时收起到托盘")
        self.start_in_tray.toggled.connect(self.start_in_tray_changed.emit)
        layout.addWidget(self.start_in_tray)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        layout.addStretch()
        quit_button = QPushButton("退出 Luma")
        quit_button.clicked.connect(self.exit_requested.emit)
        layout.addWidget(quit_button, alignment=Qt.AlignmentFlag.AlignLeft)

    def show_front(self) -> None:
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def set_start_in_tray(self, enabled: bool) -> None:
        self.start_in_tray.blockSignals(True)
        self.start_in_tray.setChecked(enabled)
        self.start_in_tray.blockSignals(False)

    def closeEvent(self, event: QCloseEvent) -> None:
        if self._can_hide():
            self.hide()
            event.ignore()
        else:
            event.accept()
            self.exit_requested.emit()

    def changeEvent(self, event: QEvent) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange and self.isMinimized():
            if self._can_hide():
                self.hide()
