"""Edit the temperature schedule or a fixed temperature."""

from dataclasses import replace

from PySide6.QtCore import QSignalBlocker, Qt, Signal
from PySide6.QtWidgets import QFrame, QLabel, QHBoxLayout, QPushButton, QSlider, QVBoxLayout, QWidget

from luma_desktop.display.schedule import GUANGDONG_SCHEDULE, LOWEST_KELVIN, NEUTRAL_KELVIN
from luma_desktop.storage.preferences import DisplayPreferences
from luma_desktop.ui.color_curve import ColorCurve
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.page import card


class DisplayPage(QWidget):
    changed = Signal()
    restore_requested = Signal()

    def __init__(self, preferences: DisplayPreferences) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(12)

        surface = QFrame()
        surface.setObjectName("displayStatus")
        state = QHBoxLayout(surface)
        state.setContentsMargins(16, 8, 14, 8)
        state.setSpacing(12)
        caption = QLabel("当前色温")
        caption.setProperty("muted", True)
        state.addWidget(caption)
        self._current = QLabel()
        self._current.setObjectName("displayTemperature")
        self._current.hide()
        state.addWidget(self._current)
        state.addStretch()
        self.enabled = ToggleSwitch("启用色温")
        self.enabled.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.enabled.setToolTip("关闭后恢复屏幕原色。")
        self.enabled.toggled.connect(lambda _enabled: self._current.hide())
        state.addWidget(self.enabled)
        outer.addWidget(surface)

        self._mode = QLabel()
        self._mode.setProperty("role", "section")
        self._curve = ColorCurve()
        self._curve.edit_finished.connect(self.changed.emit)
        self._hint = QLabel("向上拖更暖，向下拖更冷。")
        self._hint.setProperty("role", "caption")
        self._fixed = QWidget()
        fixed_row = QHBoxLayout(self._fixed)
        fixed_row.setContentsMargins(0, 4, 0, 4)
        self._kelvin = QSlider(Qt.Orientation.Horizontal)
        self._kelvin.setAccessibleName("手动色温")
        self._kelvin.setMinimumHeight(24)
        self._kelvin.setRange(LOWEST_KELVIN, NEUTRAL_KELVIN)
        self._kelvin.setSingleStep(50)
        self._kelvin.setPageStep(250)
        self._kelvin.setTracking(False)
        fixed_row.addWidget(self._kelvin, stretch=1)
        self._kelvin_value = QLabel()
        self._kelvin_value.setMinimumWidth(64)
        self._kelvin_value.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self._kelvin_value.setProperty("role", "value")
        fixed_row.addWidget(self._kelvin_value)
        self._kelvin.sliderMoved.connect(self._show_kelvin)
        self._kelvin.valueChanged.connect(self._show_kelvin)
        self._kelvin.valueChanged.connect(lambda _value: self.changed.emit())
        outer.addWidget(card(self._mode, self._curve, self._hint, self._fixed))

        actions = QHBoxLayout()
        actions.addStretch()
        self._manual = QPushButton("手动调节")
        self._manual.setProperty("role", "mode")
        self._manual.setCheckable(True)
        self._manual.toggled.connect(self._switch_mode)
        self._reset = QPushButton("恢复默认")
        self._reset.setProperty("role", "ghost")
        self._reset.clicked.connect(self._reset_schedule)
        actions.addWidget(self._manual)
        actions.addWidget(self._reset)
        outer.addLayout(actions)

        self._warning = QLabel()
        self._warning.setTextFormat(Qt.TextFormat.PlainText)
        self._warning.setProperty("role", "caption")
        self._warning.setWordWrap(True)
        self._restore = QPushButton("恢复屏幕原色")
        self._restore.clicked.connect(self.restore_requested.emit)
        outer.addWidget(self._warning)
        outer.addWidget(self._restore, alignment=Qt.AlignmentFlag.AlignLeft)
        outer.addStretch()
        self.set_display_notice("")
        self.load(preferences)

    def set_display_notice(self, message: str, recovery_pending: bool = False) -> None:
        self._warning.setText(message)
        self._warning.setVisible(bool(message))
        self._restore.setVisible(recovery_pending)

    def set_summary(self, summary: str) -> None:
        if not self.enabled.isChecked() or not summary.startswith("色温目标 "):
            self._current.hide()
            return
        reading = summary.removeprefix("色温目标 ").partition("（")[0]
        if reading == f"{NEUTRAL_KELVIN} K":
            reading += " · 原色"
        self._current.setText(reading)
        self._current.show()

    def _show_kelvin(self, kelvin: int) -> None:
        self._kelvin_value.setText(f"{kelvin} K")

    def _switch_mode(self) -> None:
        self._legacy_solar = False
        self._update_mode()
        self.changed.emit()

    def _reset_schedule(self) -> None:
        if (not self._manual.isChecked() and not self._legacy_solar
                and self._curve.schedule == GUANGDONG_SCHEDULE
                and self.values() == self._preferences):
            return
        self._curve.set_schedule(GUANGDONG_SCHEDULE)
        with QSignalBlocker(self._manual):
            self._manual.setChecked(False)
        self._switch_mode()

    def _update_mode(self) -> None:
        manual = self._manual.isChecked()
        show_curve = not manual and not self._legacy_solar
        mode = "手动色温" if manual else "随系统时间"
        if self._legacy_solar:
            mode = "沿用旧版日出日落设置"
        self._mode.setText(mode)
        self._manual.setText("返回作息" if manual else "手动调节")
        self._curve.setVisible(show_curve)
        self._hint.setVisible(show_curve)
        self._fixed.setVisible(manual)

    def set_editable(self, editable: bool) -> None:
        for widget in (self.enabled, self._manual, self._reset, self._curve, self._kelvin):
            widget.setEnabled(editable)

    def load(self, preferences: DisplayPreferences) -> None:
        self._preferences = preferences
        self._legacy_solar = preferences.automatic
        with QSignalBlocker(self._manual), QSignalBlocker(self._kelvin):
            self._manual.setChecked(not preferences.work_time and not self._legacy_solar)
            self._kelvin.setValue(preferences.manual_kelvin)
        schedule = tuple(
            (start, end, preferences.effective_kelvin(kelvin))
            for start, end, kelvin in preferences.schedule
        )
        self._curve.set_schedule(schedule)
        self._show_kelvin(self._kelvin.value())
        self._update_mode()

    def values(self) -> DisplayPreferences:
        if self._legacy_solar:
            return self._preferences
        return replace(
            self._preferences,
            manual_kelvin=self._kelvin.value(),
            min_kelvin=LOWEST_KELVIN,
            max_kelvin=NEUTRAL_KELVIN,
            automatic=False,
            work_time=not self._manual.isChecked(),
            schedule=self._curve.schedule,
        )
