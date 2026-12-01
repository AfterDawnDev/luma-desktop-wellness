"""Controls for opt-in color temperature and independent software dimming."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QSpinBox, QVBoxLayout, QWidget,
)

from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.page import card


class DisplayPage(QWidget):
    save_requested = Signal()
    restore_requested = Signal()
    inspect_requested = Signal()

    def __init__(self, preferences: DisplayPreferences) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        panel = QWidget()
        content = QVBoxLayout(panel)
        content.setContentsMargins(0, 0, 0, 0)
        content.setSpacing(12)

        fields = QWidget()
        form = QFormLayout(fields)
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(8)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.enabled = QCheckBox("本次运行启用色温")
        self.enabled.setToolTip("开启前，请先关闭 Windows 夜间模式和其他调色软件。")
        form.addRow(self.enabled)
        self.automatic = QCheckBox("按本地日出日落调节")
        self.automatic.setChecked(preferences.automatic)
        form.addRow(self.automatic)
        self._kelvin = self._number(form, "手动色温", 2500, 6500, preferences.manual_kelvin, " K")
        self._minimum = self._number(form, "最暖限制", 2500, 6500, preferences.min_kelvin, " K")
        self._maximum = self._number(form, "最冷限制", 2500, 6500, preferences.max_kelvin, " K")
        self._latitude = self._coordinate(form, "纬度（北纬为正）", preferences.latitude)
        self._longitude = self._coordinate(form, "经度（东经为正）", preferences.longitude)
        self.dim_enabled = QCheckBox("本次运行启用软件调暗")
        self.dim_enabled.setToolTip("降低画面视觉亮度，显示器背光保持原值。")
        form.addRow(self.dim_enabled)
        self._dim = self._number(form, "软件调暗", 0, 60, preferences.dim_percent, "%")
        content.addWidget(card(fields, max_width=560))
        content.addStretch()
        scroll.setWidget(panel)
        outer.addWidget(scroll, stretch=1)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.save_button = QPushButton("保存显示设置")
        self.save_button.setProperty("role", "primary")
        self.save_button.clicked.connect(self.save_requested.emit)
        buttons.addWidget(self.save_button)
        inspect = QPushButton("检查显示器支持")
        inspect.clicked.connect(self.inspect_requested.emit)
        buttons.addWidget(inspect)
        restore = QPushButton("尝试恢复色温改动")
        restore.clicked.connect(self.restore_requested.emit)
        buttons.addWidget(restore)
        buttons.addStretch()
        outer.addLayout(buttons)

        self.status = QLabel()
        self.status.setTextFormat(Qt.TextFormat.PlainText)
        self.status.setProperty("role", "caption")
        self.status.setWordWrap(True)
        outer.addWidget(self.status)

    @staticmethod
    def _number(form, label, minimum, maximum, value, suffix) -> QSpinBox:
        field = QSpinBox()
        field.setRange(minimum, maximum)
        field.setValue(value)
        field.setSuffix(suffix)
        field.setMinimumWidth(132)
        form.addRow(label, field)
        return field

    @staticmethod
    def _coordinate(form, label: str, value: float | None) -> QLineEdit:
        field = QLineEdit("" if value is None else str(value))
        field.setMaxLength(24)
        field.setMinimumWidth(132)
        form.addRow(label, field)
        return field

    def values(self) -> DisplayPreferences:
        lat, lon = self._latitude.text().strip(), self._longitude.text().strip()
        try:
            preferences = DisplayPreferences(
                self._kelvin.value(), self._minimum.value(), self._maximum.value(),
                self.automatic.isChecked(), float(lat) if lat else None,
                float(lon) if lon else None, self._dim.value(),
            )
        except ValueError as error:
            raise ValueError("经纬度请填写数字。") from error
        preferences.validate()
        return preferences
