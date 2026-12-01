"""The main window: header, section list and the page stack."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, Qt, Signal
from PySide6.QtGui import QCloseEvent, QIcon
from PySide6.QtWidgets import (
    QCheckBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QStackedWidget, QVBoxLayout,
    QWidget,
)

from luma_desktop import APP_NAME, PRODUCT_NAME
from luma_desktop.ui.overview_page import OverviewPage
from luma_desktop.ui.page import Page, card


class MainWindow(QWidget):
    start_in_tray_changed = Signal(bool)
    start_on_login_changed = Signal(bool)
    exit_requested = Signal()

    def __init__(self, icon: QIcon, can_hide: Callable[[], bool]) -> None:
        super().__init__()
        self._can_hide = can_hide
        self._settings_section = None
        self.setObjectName("mainWindow")
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icon)
        self.setMinimumSize(780, 560)
        self.resize(900, 640)

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 16)
        root.setSpacing(16)

        header = QHBoxLayout()
        header.setSpacing(10)
        mark = QLabel()
        mark.setPixmap(icon.pixmap(28, 28))
        header.addWidget(mark)
        name = QLabel(PRODUCT_NAME)
        name.setProperty("role", "value")
        font = name.font()
        font.setBold(True)
        name.setFont(font)
        header.addWidget(name)
        header.addStretch()
        root.addLayout(header)

        content = QHBoxLayout()
        content.setSpacing(24)
        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setFixedWidth(156)
        self.sections.setAccessibleName("页面导航")
        self.sections.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.sections.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        content.addWidget(self.sections)
        self.pages = QStackedWidget()
        content.addWidget(self.pages, stretch=1)
        root.addLayout(content, stretch=1)
        self.sections.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.overview = OverviewPage()
        self.pause = self.overview.pause
        self.add_section("Overview", self.overview, "当前状态与今天的完成情况")

        preferences = QVBoxLayout()
        preferences.setSpacing(12)
        self.start_in_tray = QCheckBox("启动 Luma 时收起到托盘")
        self.start_in_tray.toggled.connect(self.start_in_tray_changed.emit)
        preferences.addWidget(self.start_in_tray)
        self.start_on_login = QCheckBox("登录 Windows 后自动启动 Luma")
        self.start_on_login.toggled.connect(self.start_on_login_changed.emit)
        preferences.addWidget(self.start_on_login)
        self.settings_page = card(preferences, max_width=560)
        self.add_section("Settings", self.settings_page, "启动方式与系统集成")

        footer = QHBoxLayout()
        footer.setSpacing(12)
        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setProperty("role", "caption")
        footer.addWidget(self.status, stretch=1)
        quit_button = QPushButton("退出 Luma")
        quit_button.setProperty("role", "ghost")
        quit_button.clicked.connect(self.exit_requested.emit)
        footer.addWidget(quit_button)
        root.addLayout(footer)

        self.sections.setCurrentRow(0)

    def add_section(
        self, name: str, page: QWidget, description: str = "", *, index: int | None = None,
        fill: bool = False,
    ) -> None:
        section = Page(name, description)
        if fill:
            section.body.addWidget(page)
        else:
            section.body.addWidget(page, alignment=Qt.AlignmentFlag.AlignTop)
            section.body.addStretch()
        if index is None:
            index = (
                self.pages.count() if self._settings_section is None
                else self.pages.indexOf(self._settings_section)
            )
        self.pages.insertWidget(index, section)
        self.sections.insertItem(index, name)
        if name == "Settings":
            self._settings_section = section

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
