"""The foundation window and its startup preference."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QStackedWidget, QVBoxLayout, QWidget,
)

from luma_desktop import APP_NAME, PRODUCT_NAME


class MainWindow(QWidget):
    start_in_tray_changed = Signal(bool)
    start_on_login_changed = Signal(bool)
    exit_requested = Signal()

    def __init__(self, icon: QIcon, can_hide: Callable[[], bool]) -> None:
        super().__init__()
        self._can_hide = can_hide
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icon)
        self.setMinimumWidth(360)
        self.resize(620, 520)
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

        content = QHBoxLayout()
        self.sections = QListWidget()
        self.sections.setFixedWidth(105)
        self.sections.setAccessibleName("页面导航")
        self.sections.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content.addWidget(self.sections)
        self.pages = QStackedWidget()
        content.addWidget(self.pages, stretch=1)
        layout.addLayout(content, stretch=1)
        self.sections.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.overview = QWidget()
        summary = QVBoxLayout(self.overview)
        self.headline = QLabel()
        self.headline.setWordWrap(True)
        summary.addWidget(self.headline)
        self.pause = QCheckBox("暂停提醒")
        summary.addWidget(self.pause)
        summary.addStretch()
        self.add_section("Overview", self.overview)

        self.settings_page = QWidget()
        preferences = QVBoxLayout(self.settings_page)
        self.start_in_tray = QCheckBox("启动 Luma 时收起到托盘")
        self.start_in_tray.toggled.connect(self.start_in_tray_changed.emit)
        preferences.addWidget(self.start_in_tray)
        self.start_on_login = QCheckBox("登录 Windows 后自动启动 Luma")
        self.start_on_login.toggled.connect(self.start_on_login_changed.emit)
        preferences.addWidget(self.start_on_login)
        preferences.addStretch()
        self.add_section("Settings", self.settings_page)
        self.sections.setCurrentRow(0)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        layout.addWidget(self.status)
        quit_button = QPushButton("退出 Luma")
        quit_button.clicked.connect(self.exit_requested.emit)
        layout.addWidget(quit_button, alignment=Qt.AlignmentFlag.AlignLeft)

    def add_section(self, name: str, page: QWidget, *, index: int | None = None) -> None:
        if index is None:
            index = self.pages.indexOf(self.settings_page) if self.pages.count() > 1 else self.pages.count()
        self.pages.insertWidget(index, page)
        self.sections.insertItem(index, name)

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

    def set_start_on_login(self, enabled: bool) -> None:
        self.start_on_login.blockSignals(True)
        self.start_on_login.setChecked(enabled)
        self.start_on_login.blockSignals(False)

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
