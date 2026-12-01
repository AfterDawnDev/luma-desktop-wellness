"""Settings pages for the break, hydration and activity rules."""

from dataclasses import replace

from PySide6.QtCore import QTime, Signal
from PySide6.QtWidgets import QCheckBox, QFormLayout, QPushButton, QSpinBox, QTimeEdit, QWidget

from luma_desktop.storage.preferences import ReminderPreferences


NUMBER_FIELDS = {
    "break": (
        ("short_minutes", "工作间隔", 240, " 分钟"),
        ("short_seconds", "短休息", 600, " 秒"),
        ("long_minutes", "长休息间隔", 480, " 分钟"),
        ("long_rest_minutes", "长休息", 60, " 分钟"),
    ),
    "water": (
        ("water_minutes", "提醒间隔", 240, " 分钟"),
        ("daily_goal", "每日记录目标", 99, " 次"),
    ),
    "activity": (
        ("activity_minutes", "提醒间隔", 240, " 分钟"),
    ),
}

TIME_FIELDS = {
    "water": (("work_start", "提醒开始"), ("work_end", "提醒结束")),
}


class ReminderSettings:
    def __init__(self, preferences: ReminderPreferences) -> None:
        self._saved = preferences
        self.break_page = _PreferencePage("break")
        self.water_page = _PreferencePage("water")
        self.activity_page = _PreferencePage("activity")
        for page in (self.break_page, self.water_page, self.activity_page):
            page.load(preferences)

    def accepted(self, preferences: ReminderPreferences) -> None:
        self._saved = preferences

    def proposed(self, page: "_PreferencePage") -> ReminderPreferences:
        return replace(self._saved, **page.values())


class _PreferencePage(QWidget):
    save_requested = Signal()

    def __init__(self, kind: str) -> None:
        super().__init__()
        form = QFormLayout(self)
        self._fields = {}
        self._enabled_key = f"{kind}_enabled"
        self._enabled = QCheckBox("启用提醒")
        form.addRow(self._enabled)
        for key, label, maximum, suffix in NUMBER_FIELDS[kind]:
            field = QSpinBox()
            field.setRange(1, maximum)
            field.setSuffix(suffix)
            form.addRow(label, field)
            self._fields[key] = field
        self._times = {}
        for key, label in TIME_FIELDS.get(kind, ()):
            field = QTimeEdit()
            field.setDisplayFormat("HH:mm")
            form.addRow(label, field)
            self._times[key] = field
        save = QPushButton("保存提醒设置")
        save.clicked.connect(self.save_requested.emit)
        form.addRow(save)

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
