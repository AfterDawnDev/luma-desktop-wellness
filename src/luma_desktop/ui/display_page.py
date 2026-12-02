"""Controls for opt-in colour temperature and independent software dimming."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QButtonGroup, QFormLayout, QFrame, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QScrollArea, QSlider, QVBoxLayout, QWidget,
)

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE
from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.color_curve import ColorCurve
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
        self._form = form
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(20)
        form.setVerticalSpacing(10)
        form.setLabelAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.FieldsStayAtSizeHint)
        form.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self.enabled = ToggleSwitch("本次运行启用色温")
        self.enabled.setToolTip("打开后开始应用当前模式，关闭会恢复原始色彩曲线。")
        color_row = QHBoxLayout()
        color_row.setSpacing(14)
        color_row.addWidget(self.enabled)
        self._current = QLabel("色温关闭")
        self._current.setProperty("role", "temperatureChip")
        color_row.addWidget(self._current)
        color_row.addStretch()
        form.addRow(self.enabled.accessibleName(), color_row)
        self._manual = QPushButton("手动")
        self.automatic = QPushButton("日出日落")
        self.work_time = QPushButton("随系统时间")
        modes = QButtonGroup(self)
        mode_row = QHBoxLayout()
        mode_row.setSpacing(6)
        for button in (self._manual, self.automatic, self.work_time):
            button.setProperty("role", "mode")
            button.setCheckable(True)
            modes.addButton(button)
            mode_row.addWidget(button)
        form.addRow("调节方式", mode_row)
        self._kelvin = self._slider(form, "手动色温", 2500, 6500, 50, " K")
        self._latitude = self._coordinate(form, "纬度（北纬为正）", preferences.latitude)
        self._longitude = self._coordinate(form, "经度（东经为正）", preferences.longitude)
        self.dim_enabled = ToggleSwitch("本次运行启用软件调暗")
        self.dim_enabled.setToolTip("降低画面视觉亮度，显示器背光保持原值。")
        content.addWidget(card(fields, max_width=620))
        self._schedule_card = self._schedule_panel()
        content.addWidget(self._schedule_card)

        limits = QFormLayout()
        limits.setHorizontalSpacing(20)
        limits.setVerticalSpacing(10)
        self._minimum = self._slider(limits, "最暖限制", 2500, 6500, 50, " K")
        self._maximum = self._slider(limits, "最冷限制", 2500, 6500, 50, " K")
        content.addWidget(card(limits, max_width=620))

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

        for button in modes.buttons():
            button.toggled.connect(self._mode_changed)
        self._latitude.textChanged.connect(self._mark_changed)
        self._longitude.textChanged.connect(self._mark_changed)
        self.load(preferences)

    def _schedule_panel(self) -> QFrame:
        layout = QVBoxLayout()
        header = QHBoxLayout()
        heading = QLabel("作息色温曲线")
        heading.setProperty("role", "section")
        header.addWidget(heading, stretch=1)
        reset = QPushButton("恢复默认")
        reset.clicked.connect(self._reset_schedule)
        header.addWidget(reset)
        layout.addLayout(header)
        self._curve = ColorCurve()
        self._curve.edit_finished.connect(self._mark_changed)
        layout.addWidget(self._curve)
        hint = QLabel("拖动圆点调节色温。向上更暖，向下更冷。")
        hint.setProperty("role", "caption")
        hint.setWordWrap(True)
        layout.addWidget(hint)
        return card(layout, max_width=620)

    def set_summary(self, summary: str) -> None:
        if summary.startswith("色温目标 "):
            kelvin = summary.removeprefix("色温目标 ").partition("（")[0]
            summary = f"当前色温  {kelvin}"
        self._current.setText(summary)

    def _sync_curve_limits(self) -> None:
        minimum, maximum = self._minimum.value(), self._maximum.value()
        if minimum <= maximum:
            self._curve.set_limits(minimum, maximum)

    def _reset_schedule(self) -> None:
        self._curve.set_schedule(GUANGDONG_SCHEDULE)
        self._mark_changed()

    def _mode_changed(self, checked: bool) -> None:
        if checked:
            self._update_mode_fields()
            self._mark_changed()

    def _update_mode_fields(self) -> None:
        self._form.setRowVisible(self._latitude, self.automatic.isChecked())
        self._form.setRowVisible(self._longitude, self.automatic.isChecked())
        self._form.setRowVisible(self._kelvin.parentWidget(), not self.work_time.isChecked())
        self._schedule_card.setVisible(self.work_time.isChecked())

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
        self._sync_curve_limits()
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
        self._baseline = preferences
        try:
            mode = self._manual
            if preferences.automatic:
                mode = self.automatic
            elif preferences.work_time:
                mode = self.work_time
            mode.setChecked(True)
            self._kelvin.setValue(preferences.manual_kelvin)
            self._minimum.setValue(preferences.min_kelvin)
            self._maximum.setValue(preferences.max_kelvin)
            self._latitude.setText("" if preferences.latitude is None else str(preferences.latitude))
            self._longitude.setText(
                "" if preferences.longitude is None else str(preferences.longitude),
            )
            self._dim.setValue(preferences.dim_percent)
            self._curve.set_schedule(preferences.schedule)
            self._sync_curve_limits()
            self._update_mode_fields()
            self._sync_labels()
        finally:
            self._loading = False
        self.set_dirty(False)

    def values(self) -> DisplayPreferences:
        latitude, longitude = self._baseline.latitude, self._baseline.longitude
        if self.automatic.isChecked():
            lat, lon = self._latitude.text().strip(), self._longitude.text().strip()
            try:
                latitude, longitude = float(lat) if lat else None, float(lon) if lon else None
            except ValueError as error:
                raise ValueError("经纬度请填写数字。") from error
        schedule = self._baseline.schedule
        if self.work_time.isChecked():
            schedule = self._curve.schedule
        preferences = DisplayPreferences(
            self._kelvin.value(), self._minimum.value(), self._maximum.value(),
            self.automatic.isChecked(), latitude, longitude, self._dim.value(),
            self.work_time.isChecked(), schedule,
        )
        preferences.validate()
        return preferences
