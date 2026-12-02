"""Settings pages for the break and hydration rules."""

from dataclasses import replace

from PySide6.QtCore import QTime, Qt, Signal
from PySide6.QtWidgets import (
    QAbstractSpinBox, QFrame, QGridLayout, QHBoxLayout, QLabel, QPushButton, QSpinBox, QTimeEdit,
    QVBoxLayout, QWidget,
)

from luma_desktop.storage.preferences import ReminderPreferences
from luma_desktop.ui.controls import ToggleSwitch
from luma_desktop.ui.page import card

NUMBER_FIELDS = {
    "break": (
        ("short_minutes", "短休息间隔", 240, " 分钟"),
        ("short_seconds", "短休息时长", 600, " 秒"),
        ("long_minutes", "长休息间隔", 480, " 分钟"),
        ("long_rest_minutes", "长休息时长", 60, " 分钟"),
    ),
    "water": (
        ("water_minutes", "提醒间隔", 240, " 分钟"),
        ("daily_goal", "每日目标", 99, " 次"),
    ),
}

TIME_FIELDS = {
    "water": (("work_start", "开始时间"), ("work_end", "结束时间")),
}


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
        form = QGridLayout()
        form.setColumnStretch(0, 1)
        form.setHorizontalSpacing(16)
        form.setVerticalSpacing(10)
        self._fields = {}
        self._enabled_key = f"{kind}_enabled"
        self._enabled = ToggleSwitch("启用提醒")
        status = QHBoxLayout()
        heading = QLabel(self._enabled.accessibleName())
        heading.setProperty("role", "section")
        status.addWidget(heading, stretch=1)
        status.addWidget(self._enabled)
        divider = QFrame()
        divider.setProperty("role", "rule")
        divider.setFixedHeight(1)
        for key, label, maximum, suffix in NUMBER_FIELDS[kind]:
            field = QSpinBox()
            field.setRange(1, maximum)
            field.setSuffix(suffix)
            self._add_field(form, label, field)
            self._fields[key] = field
        self._times = {}
        for key, label in TIME_FIELDS.get(kind, ()):
            field = QTimeEdit()
            field.setDisplayFormat("HH:mm")
            self._add_field(form, label, field)
            self._times[key] = field
        buttons = QHBoxLayout()
        buttons.addStretch()
        save = QPushButton("保存设置")
        save.setProperty("role", "primary")
        save.clicked.connect(self.save_requested.emit)
        buttons.addWidget(save)
        outer.addWidget(card(status, divider, form, buttons, max_width=560))
        outer.addStretch()

    @staticmethod
    def _add_field(form: QGridLayout, text: str, field: QAbstractSpinBox) -> None:
        row = form.rowCount()
        label = QLabel(text)
        label.setBuddy(field)
        field.setFixedWidth(176)
        field.setMinimumHeight(38)
        form.addWidget(label, row, 0)
        form.addWidget(field, row, 1, Qt.AlignmentFlag.AlignRight)

    def load(self, values: ReminderPreferences) -> None:
        self._enabled.setChecked(getattr(values, self._enabled_key))
        for key, field in self._fields.items():
            field.setValue(getattr(values, key))
        for key, field in self._times.items():
            field.setTime(QTime.fromString(getattr(values, key), "HH:mm"))

    def values(self) -> dict:
        values = {self._enabled_key: self._enabled.isChecked()}
        values.update({key: field.value() for key, field in self._fields.items()})
        values.update({key: field.time().toString("HH:mm") for key, field in self._times.items()})
        return values
