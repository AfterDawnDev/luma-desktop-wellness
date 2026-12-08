"""The native main window with a navigation rail and section pages."""

from collections.abc import Callable

from PySide6.QtCore import QEvent, QSignalBlocker, QSize, Qt, Signal
from PySide6.QtGui import QCloseEvent, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QListWidget, QListWidgetItem, QPushButton, QScrollArea,
    QSlider, QStackedWidget, QVBoxLayout, QWidget,
)

from luma_desktop import APP_NAME, __version__
from luma_desktop.platform.windows_events import is_nonclient_activation
from luma_desktop.ui.branding import mascot
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.icons import glyph, section_icon
from luma_desktop.ui.overview_page import OverviewPage
from luma_desktop.ui.page import Page, card
from luma_desktop.ui.theme import TIMER_ORANGE


_NAVIGATION = {
    "Overview": "首页", "Display": "显示", "Break": "休息",
    "Hydration": "喝水", "Insights": "统计", "Settings": "设置",
}


class MainWindow(QWidget):
    start_in_tray_changed = Signal(bool)
    start_on_login_changed = Signal(bool)
    dim_level_changed = Signal(int)
    check_updates_requested = Signal()
    install_update_requested = Signal()
    exit_requested = Signal()

    def __init__(self, icon: QIcon, can_hide: Callable[[], bool]) -> None:
        super().__init__()
        self._can_hide = can_hide
        self._settings_section = None
        self.setObjectName("mainWindow")
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(icon)
        integrated_caption = QGuiApplication.platformName() == "windows"
        if integrated_caption:
            window_type = Qt.WindowType
            controls = (
                window_type.CustomizeWindowHint | window_type.WindowMinimizeButtonHint
                | window_type.WindowMaximizeButtonHint | window_type.WindowCloseButtonHint
            )
            self.setWindowFlags(
                self.windowFlags() | controls
                | window_type.ExpandedClientAreaHint | window_type.NoTitleBarBackgroundHint
            )
            self.setAttribute(Qt.WidgetAttribute.WA_ContentsMarginsRespectsSafeArea, False)
        self.setMinimumSize(780, 560)
        self.resize(900, 640)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        rail = QFrame()
        rail.setObjectName("navigationRail")
        rail.setFixedWidth(148)
        navigation = QVBoxLayout(rail)
        navigation.setContentsMargins(13, 24, 13, 20)
        navigation.setSpacing(12)
        brand = QHBoxLayout()
        brand.setContentsMargins(0, 7, 0, 7)
        brand.setSpacing(7)
        brand.addWidget(mascot("head", 32, 36))
        name = QLabel(APP_NAME)
        name.setProperty("role", "brandName")
        brand.addWidget(name, alignment=Qt.AlignmentFlag.AlignVCenter)
        brand.addStretch()
        navigation.addLayout(brand)
        navigation.addSpacing(6)
        self.sections = QListWidget()
        self.sections.setObjectName("sections")
        self.sections.setIconSize(QSize(21, 21))
        self.sections.setAccessibleName("页面导航")
        self.sections.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        navigation.addWidget(self.sections, stretch=1)
        navigation.addWidget(mascot("sleep", 111, 64), alignment=Qt.AlignmentFlag.AlignHCenter)
        root.addWidget(rail)

        content = QVBoxLayout()
        content.setContentsMargins(26, 20, 24, 18)
        content.setSpacing(12)
        self.pages = QStackedWidget()
        content.addWidget(self.pages, stretch=1)
        root.addLayout(content, 1)
        self.sections.currentRowChanged.connect(self.pages.setCurrentIndex)

        self.overview = OverviewPage()
        self.pause = self.overview.pause
        overview_scroll = QScrollArea()
        overview_scroll.setWidgetResizable(True)
        overview_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        overview_scroll.setWidget(self.overview)
        self.add_section(
            "Overview", overview_scroll, title="小主，该休息一下了~", fill=True,
        )

        preferences = QVBoxLayout()
        preferences.setSpacing(14)
        self.start_in_tray = ToggleSwitch("启动 Luma 时收起到托盘")
        self.start_in_tray.toggled.connect(self.start_in_tray_changed.emit)
        self.start_on_login = ToggleSwitch("登录 Windows 后自动启动 Luma")
        self.start_on_login.toggled.connect(self.start_on_login_changed.emit)
        for switch in (self.start_in_tray, self.start_on_login):
            row = QHBoxLayout()
            row.addWidget(QLabel(switch.accessibleName()), stretch=1)
            row.addWidget(switch)
            preferences.addLayout(row)
        self.tray_hint = QLabel()
        self.tray_hint.setWordWrap(True)
        self.tray_hint.setProperty("role", "caption")
        preferences.addWidget(self.tray_hint)
        quit_button = QPushButton("退出 Luma")
        quit_button.clicked.connect(self.exit_requested.emit)
        preferences.addWidget(quit_button, alignment=Qt.AlignmentFlag.AlignLeft)
        self.dim_enabled = ToggleSwitch("本次运行启用软件调暗")
        self.dim_enabled.setToolTip("降低画面的视觉亮度，不改动显示器背光。")
        dim_header = QHBoxLayout()
        dim_header.addWidget(QLabel("软件调暗"), stretch=1)
        dim_header.addWidget(self.dim_enabled)
        dim_row = QHBoxLayout()
        self.dim_level = QSlider(Qt.Orientation.Horizontal)
        self.dim_level.setAccessibleName("软件调暗强度")
        self.dim_level.setMinimumHeight(24)
        self.dim_level.setRange(0, 60)
        self.dim_level.setTracking(False)
        dim_row.addWidget(self.dim_level, stretch=1)
        self._dim_value = QLabel("0%")
        self._dim_value.setMinimumWidth(44)
        self._dim_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._dim_value.setProperty("role", "value")
        dim_row.addWidget(self._dim_value)
        self.dim_level.sliderMoved.connect(self._show_dim_level)
        self.dim_level.valueChanged.connect(self._show_dim_level)
        self.dim_level.valueChanged.connect(self.dim_level_changed.emit)
        self.settings_page = QWidget()
        settings_body = QVBoxLayout(self.settings_page)
        settings_body.setContentsMargins(0, 0, 0, 0)
        settings_body.addWidget(card(preferences, max_width=560))
        settings_body.addWidget(card(dim_header, dim_row, max_width=560))

        update_header = QHBoxLayout()
        update_header.addWidget(QLabel("更新"), stretch=1)
        self.update_version = QLabel(f"当前版本 {__version__}")
        self.update_version.setProperty("role", "caption")
        update_header.addWidget(self.update_version)
        self.update_status = QLabel()
        self.update_status.setProperty("role", "caption")
        self.update_status.setWordWrap(True)
        self.check_updates = QPushButton("检查更新")
        self.check_updates.clicked.connect(self.check_updates_requested.emit)
        self.install_update = QPushButton("安装更新")
        self.install_update.setProperty("role", "primary")
        self.install_update.clicked.connect(self.install_update_requested.emit)
        self.install_update.hide()
        update_actions = QHBoxLayout()
        update_actions.setSpacing(10)
        update_actions.addWidget(self.check_updates)
        update_actions.addWidget(self.install_update)
        update_actions.addStretch()
        settings_body.addWidget(
            card(update_header, self.update_status, update_actions, max_width=560),
        )
        self.add_section("Settings", self.settings_page, "启动方式与显示偏好")

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setProperty("role", "alert")
        self.status.hide()
        content.addWidget(self.status)

        self.sections.setCurrentRow(0)
        self.setFocus()
        if integrated_caption:
            self.winId()
            handle = self.windowHandle()
            # QWidget adds the title hint back when caption buttons are enabled.
            handle.setFlag(Qt.WindowType.WindowTitleHint, False)

            def reserve_caption_space(margins) -> None:
                navigation.setContentsMargins(13, margins.top() + 9, 13, 20)
                content.setContentsMargins(26, margins.top() + 2, 24, 6)

            handle.safeAreaMarginsChanged.connect(reserve_caption_space)
            reserve_caption_space(handle.safeAreaMargins())

    def add_section(
        self, name: str, page: QWidget, description: str = "", *, index: int | None = None,
        fill: bool = False, title: str | None = None,
    ) -> None:
        page_name = _NAVIGATION.get(name, name)
        artwork = None
        title_art = None
        if name == "Overview":
            title_art = QLabel()
            title_art.setPixmap(glyph("Greeting", 27, TIMER_ORANGE))
        elif name == "Display":
            artwork = mascot("sleep", 108, 59)
            title = title or "屏幕色温"
        section = Page(title or page_name, description, artwork, title_art=title_art)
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
        item = QListWidgetItem(section_icon(name), page_name)
        item.setData(Qt.ItemDataRole.UserRole, name)
        self.sections.insertItem(index, item)
        if name == "Settings":
            self._settings_section = section

    def show_front(self) -> None:
        if self.isVisible() and self.isActiveWindow() and not self.isMinimized():
            return
        if self.isMinimized():
            self.showNormal()
        else:
            self.show()
        self.raise_()
        self.activateWindow()

    def nativeEvent(self, event_type, message):
        # Activation otherwise lets Windows paint its caption over Qt's integrated one.
        if is_nonclient_activation(event_type, message):
            return True, 1
        return super().nativeEvent(event_type, message)

    def set_status(self, message: str) -> None:
        self.status.setText(message)
        self.status.setVisible(bool(message))

    def set_start_in_tray(self, enabled: bool) -> None:
        self.start_in_tray.blockSignals(True)
        self.start_in_tray.setChecked(enabled)
        self.start_in_tray.blockSignals(False)

    def set_start_on_login(self, enabled: bool) -> None:
        self.start_on_login.blockSignals(True)
        self.start_on_login.setChecked(enabled)
        self.start_on_login.blockSignals(False)

    def _show_dim_level(self, value: int) -> None:
        self._dim_value.setText(f"{value}%")

    def set_dim_level(self, value: int) -> None:
        with QSignalBlocker(self.dim_level):
            self.dim_level.setValue(value)
        self._show_dim_level(value)

    def set_update_status(self, message: str) -> None:
        self.update_status.setText(message)

    def set_update_available(self, label: str | None) -> None:
        if label is None:
            self.install_update.hide()
            return
        self.install_update.setText(f"安装 {label}")
        self.install_update.show()

    def set_update_busy(self, busy: bool) -> None:
        self.check_updates.setEnabled(not busy)
        self.install_update.setEnabled(not busy)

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
