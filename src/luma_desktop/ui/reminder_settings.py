"""Settings pages for the break and hydration rules."""

from dataclasses import replace

from PySide6.QtCore import QSignalBlocker, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QSpinBox,
    QSizePolicy, QVBoxLayout, QWidget,
)

from luma_desktop.storage.preferences import ReminderPreferences
from luma_desktop.ui.controls import DurationField, ToggleSwitch
from luma_desktop.ui.icons import glyph
from luma_desktop.ui.page import card
from luma_desktop.ui.theme import TIMER_ORANGE
from luma_desktop.ui.work_hours import WorkHoursField

NUMBER_FIELDS = {
    "break": (
        ("short_minutes", "提醒间隔", 240, " 分钟"),
        ("short_seconds", "休息时长", 600, " 秒"),
    ),
    "water": (
        ("water_minutes", "提醒间隔", 240, " 分钟"),
        ("daily_goal", "每日目标", 99, " 次"),
    ),
}

TIME_UNITS = {" 分钟": ("分钟", "小时"), " 秒": ("秒", "分钟")}


def _duration_text(seconds: int) -> str:
    minutes, remainder = divmod(seconds, 60)
    if minutes and remainder:
        return f"{minutes} 分 {remainder} 秒"
    return f"{minutes} 分钟" if minutes else f"{seconds} 秒"


class ReminderSettings:
    def __init__(self, preferences: ReminderPreferences) -> None:
        self._saved = preferences
        self.break_page = _PreferencePage("break")
        self.water_page = _PreferencePage("water")
        for page in (self.break_page, self.water_page):
            page.load(preferences)

    def accepted(self, preferences: ReminderPreferences) -> None:
        self._saved = preferences

    def proposed(self, page: "_PreferencePage") -> ReminderPreferences:
        return replace(self._saved, **page.values())


class _PreferencePage(QWidget):
    save_requested = Signal()

    def __init__(self, kind: str) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(14)
        form = self._form()
        self._fields = {}
        self._enabled_key = f"{kind}_enabled"
        self._enabled = ToggleSwitch("启用提醒")
        for key, label, maximum, suffix in NUMBER_FIELDS[kind]:
            self._fields[key] = self._number_field(form, label, 1, maximum, suffix)
        self._hours = WorkHoursField()
        self._add_field(form, "提醒时段", self._hours)
        self._hours.changed.connect(self._request_save)
        numbers = list(self._fields.values())
        if kind == "break":
            self._long_enabled = ToggleSwitch("长休息")
            outer.addWidget(self._card(self._enabled, form, icon="Break"))
            outer.addWidget(self._card(
                self._long_enabled, self._build_long_options(), icon="Calendar", collapsible=True,
            ))
            self._long_enabled.toggled.connect(self._show_long_options)
            self._long_enabled.toggled.connect(self._request_save)
            numbers.extend((self._long_every, self._long_duration))
        else:
            form.setVerticalSpacing(14)
            panel = self._card(self._enabled, form, icon="Hydration")
            panel.setMinimumHeight(368)
            panel.layout().addStretch()
            outer.addWidget(panel)
        outer.addStretch()

        self._enabled.toggled.connect(self._request_save)
        for field in numbers:
            field.valueChanged.connect(self._request_save)

    def _request_save(self) -> None:
        self.save_requested.emit()

    @staticmethod
    def _card(switch: ToggleSwitch, *body, icon: str, collapsible: bool = False) -> QFrame:
        status = QHBoxLayout()
        status.setSpacing(12)
        mark = QLabel()
        mark.setPixmap(glyph(icon, 25, TIMER_ORANGE))
        status.addWidget(mark)
        heading = QLabel(switch.accessibleName())
        heading.setProperty("role", "reminderHeading")
        status.addWidget(heading, stretch=1)
        status.addWidget(switch)
        divider = QFrame()
        divider.setProperty("role", "rule")
        divider.setFixedHeight(1)
        if collapsible:
            divider.setVisible(switch.isChecked())
            switch.toggled.connect(divider.setVisible)
        panel = card(status, divider, *body)
        panel.layout().setContentsMargins(24, 15, 24, 15)
        panel.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        return panel

    @staticmethod
    def _form() -> QGridLayout:
        form = QGridLayout()
        form.setColumnStretch(0, 6)
        form.setColumnStretch(1, 5)
        form.setColumnMinimumWidth(1, 256)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)
        return form

    def _number_field(self, form, label, minimum, maximum, suffix) -> QSpinBox | DurationField:
        if suffix in TIME_UNITS:
            field = DurationField(label, minimum, maximum, TIME_UNITS[suffix])
        else:
            field = QSpinBox()
            field.setRange(minimum, maximum)
            field.setSuffix(suffix)
        self._add_field(form, label, field)
        return field

    def _build_long_options(self) -> QWidget:
        self._long_options = QWidget()
        form = self._form()
        form.setContentsMargins(0, 0, 0, 0)
        self._long_options.setLayout(form)
        self._long_every = self._number_field(form, "安排长休息", 2, 99, " 次")
        self._long_every.setPrefix("第 ")
        self._long_duration = self._number_field(form, "长休息时长", 1, 3600, " 秒")
        self._long_preview = QLabel()
        self._long_preview.setProperty("role", "breakSequence")
        form.addWidget(self._long_preview, form.rowCount(), 0, 1, 2)
        for field in (self._fields["short_seconds"], self._long_every, self._long_duration):
            field.valueChanged.connect(self._update_long_preview)
        self._long_options.hide()
        return self._long_options

    def _show_long_options(self, enabled: bool) -> None:
        self._long_options.setVisible(enabled)
        if enabled:
            self._update_long_preview()

    def _update_long_preview(self) -> None:
        if not self._long_enabled.isChecked():
            return
        short = self._fields["short_seconds"].value()
        with QSignalBlocker(self._long_duration):
            previous = self._long_duration.value()
            self._long_duration.setMinimum(short + 1)
            if previous <= short:
                self._long_duration.setValue((short // 60 + 1) * 60)
        count = self._long_every.value()
        ordinary = _duration_text(short)
        longer = _duration_text(self._long_duration.value())
        self._long_preview.setText(f"前 {count - 1} 次各 {ordinary}  →  第 {count} 次 {longer}")

    @staticmethod
    def _add_field(form: QGridLayout, text: str, field: QWidget) -> None:
        row = form.rowCount()
        label = QLabel(text)
        label.setBuddy(field)
        if isinstance(field, QAbstractSpinBox):
            field.setKeyboardTracking(False)
        field.setMinimumHeight(38)
        form.addWidget(label, row, 0)
        form.addWidget(field, row, 1)

    def load(self, values: ReminderPreferences) -> None:
        self._enabled.setChecked(getattr(values, self._enabled_key))
        for key, field in self._fields.items():
            field.setValue(getattr(values, key))
        if self._enabled_key == "break_enabled":
            self._long_enabled.setChecked(bool(values.long_every))
            self._long_duration.setMinimum(values.short_seconds + 1 if values.long_every else 1)
            self._long_every.setValue(values.long_every or 3)
            self._long_duration.setValue(values.long_rest_seconds)
            self._hours.load(values.break_start, values.break_end, values.break_all_day)
        else:
            self._hours.load(values.work_start, values.work_end, values.water_all_day)

    def values(self) -> dict:
        values = {self._enabled_key: self._enabled.isChecked()}
        values.update({key: field.value() for key, field in self._fields.items()})
        start, end, all_day = self._hours.values()
        if self._enabled_key == "break_enabled":
            values["long_every"] = self._long_every.value() if self._long_enabled.isChecked() else 0
            values["long_rest_seconds"] = self._long_duration.value()
            values.update(break_start=start, break_end=end, break_all_day=all_day)
        else:
            values.update(work_start=start, work_end=end, water_all_day=all_day)
        return values
