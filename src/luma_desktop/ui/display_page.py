"""Controls for opt-in colour temperature and independent software dimming."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QScrollArea,
    QSlider, QVBoxLayout, QWidget,
)

from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.page import card


class DisplayPage(QWidget):
    """Edits preview live; only Save persists and only Cancel reverts."""

    save_requested = Signal()
    cancel_requested = Signal()
    restore_requested = Signal()
    inspect_requested = Signal()
    changed = Signal()

    def __init__(self, preferences: DisplayPreferences) -> None:
        super().__init__()
        self._loading = False
        self._editable = True
        self._dirty = False
        self._labels: dict[QSlider, tuple[QLabel, str]] = {}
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
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.enabled = ToggleSwitch("本次运行启用色温")
        self.enabled.setToolTip("打开后立即生效，关闭会恢复原始色彩曲线。")
        form.addRow(self.enabled.accessibleName(), self.enabled)
        self._manual = QPushButton("手动")
        self.automatic = QPushButton("日出日落")
        modes = QButtonGroup(self)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        for button in (self._manual, self.automatic):
            button.setProperty("role", "mode")
            button.setCheckable(True)
            modes.addButton(button)
            mode_row.addWidget(button)
        form.addRow("调节方式", mode_row)
        self._kelvin = self._slider(form, "手动色温", 2500, 6500, 50, " K")
        self._minimum = self._slider(form, "最暖限制", 2500, 6500, 50, " K")
        self._maximum = self._slider(form, "最冷限制", 2500, 6500, 50, " K")
        self._latitude = self._coordinate(form, "纬度（北纬为正）", preferences.latitude)
        self._longitude = self._coordinate(form, "经度（东经为正）", preferences.longitude)
        self.dim_enabled = ToggleSwitch("本次运行启用软件调暗")
        self.dim_enabled.setToolTip("降低画面视觉亮度，显示器背光保持原值。")
        content.addWidget(card(fields, max_width=620))

        dimming = QFormLayout()
        dimming.setHorizontalSpacing(20)
        dimming.setVerticalSpacing(10)
        dimming.addRow(self.dim_enabled.accessibleName(), self.dim_enabled)
        self._dim = self._slider(dimming, "调暗强度", 0, 60, 1, "%")
        content.addWidget(card(dimming, max_width=620))
        content.addStretch()
        scroll.setWidget(panel)
        outer.addWidget(scroll, stretch=1)

        buttons = QHBoxLayout()
        buttons.setSpacing(10)
        self.save_button = QPushButton("保存显示")
        self.save_button.setProperty("role", "primary")
        self.save_button.clicked.connect(self.save_requested.emit)
        buttons.addWidget(self.save_button)
        self.cancel_button = QPushButton("取消")
        self.cancel_button.clicked.connect(self.cancel_requested.emit)
        buttons.addWidget(self.cancel_button)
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

        self.automatic.toggled.connect(self._mark_changed)
        self._latitude.textChanged.connect(self._mark_changed)
        self._longitude.textChanged.connect(self._mark_changed)
        self.load(preferences)

    def _slider(self, form, label, minimum, maximum, step, suffix) -> QSlider:
        row = QWidget()
        layout = QHBoxLayout(row)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)
        slider = QSlider(Qt.Orientation.Horizontal)
        slider.setRange(minimum, maximum)
        slider.setSingleStep(step)
        slider.setPageStep(step * 5)
        slider.setMinimumWidth(260)
        slider.setMinimumHeight(24)
        value = QLabel()
        value.setMinimumWidth(66)
        value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        value.setProperty("role", "value")
        layout.addWidget(slider, stretch=1)
        layout.addWidget(value)
        form.addRow(label, row)
        self._labels[slider] = (value, suffix)
        slider.valueChanged.connect(self._sync_labels)
        slider.valueChanged.connect(self._mark_changed)
        return slider

    @staticmethod
    def _coordinate(form, label: str, value: float | None) -> QLineEdit:
        field = QLineEdit("" if value is None else str(value))
        field.setMaxLength(24)
        field.setMinimumWidth(132)
        form.addRow(label, field)
        return field

    def _sync_labels(self) -> None:
        for slider, (label, suffix) in self._labels.items():
            label.setText(f"{slider.value()}{suffix}")

    def _mark_changed(self) -> None:
        if self._loading:
            return
        self.set_dirty(True)
        self.changed.emit()

    def set_dirty(self, dirty: bool) -> None:
        self._dirty = dirty
        self.save_button.setEnabled(dirty and self._editable)
        self.cancel_button.setEnabled(dirty and self._editable)

    def set_editable(self, editable: bool) -> None:
        self._editable = editable
        self.set_dirty(self._dirty)

    def load(self, preferences: DisplayPreferences) -> None:
        self._loading = True
        try:
            mode = self.automatic if preferences.automatic else self._manual
            mode.setChecked(True)
            self._kelvin.setValue(preferences.manual_kelvin)
            self._minimum.setValue(preferences.min_kelvin)
            self._maximum.setValue(preferences.max_kelvin)
            self._latitude.setText("" if preferences.latitude is None else str(preferences.latitude))
            self._longitude.setText(
                "" if preferences.longitude is None else str(preferences.longitude),
            )
            self._dim.setValue(preferences.dim_percent)
            self._sync_labels()
        finally:
            self._loading = False
        self.set_dirty(False)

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
