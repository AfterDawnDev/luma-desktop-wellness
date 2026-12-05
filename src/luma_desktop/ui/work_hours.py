"""An inline reminder window with a precise clock picker."""

from PySide6.QtCore import QSignalBlocker, QTime, Signal
from PySide6.QtWidgets import (
    QComboBox, QDialog, QDialogButtonBox, QGridLayout,
    QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget,
)

from luma_desktop.storage.preferences import ReminderPreferences


class WorkHoursField(QWidget):
    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(6)
        self._start_button = QPushButton()
        self._end_button = QPushButton()
        self._all_day = QPushButton("全天")
        self._all_day.setCheckable(True)
        self._all_day.setProperty("role", "mode")
        for button in (self._start_button, self._end_button, self._all_day):
            button.setMinimumHeight(38)
        self._end_button.setMinimumWidth(87)
        row.addWidget(self._start_button, stretch=1)
        row.addWidget(QLabel("至"))
        row.addWidget(self._end_button, stretch=1)
        row.addWidget(self._all_day)
        self.setFocusProxy(self._start_button)
        self._start_button.clicked.connect(lambda: self._edit_time(start=True))
        self._end_button.clicked.connect(lambda: self._edit_time(start=False))
        self._all_day.toggled.connect(self._set_all_day)

    def load(self, start: str, end: str, all_day: bool) -> None:
        self._start = QTime.fromString(start, "HH:mm")
        self._end = QTime.fromString(end, "HH:mm")
        with QSignalBlocker(self._all_day):
            self._all_day.setChecked(all_day or self._start == self._end)
        self._refresh()

    def values(self) -> tuple[str, str, bool]:
        return self._start.toString("HH:mm"), self._end.toString("HH:mm"), self._all_day.isChecked()

    def _refresh(self) -> None:
        start = self._start.toString("HH:mm")
        end = self._end.toString("HH:mm")
        if self._end < self._start:
            end = f"次日 {end}"
        self._start_button.setText(start)
        self._end_button.setText(end)
        self._start_button.setAccessibleName(f"开始时间 {start}")
        self._end_button.setAccessibleName(f"结束时间 {end}")
        self._start_button.setEnabled(not self._all_day.isChecked())
        self._end_button.setEnabled(not self._all_day.isChecked())

    def _set_all_day(self, enabled: bool) -> None:
        if not enabled and self._start == self._end:
            defaults = ReminderPreferences()
            self._start = QTime.fromString(defaults.work_start, "HH:mm")
            self._end = QTime.fromString(defaults.work_end, "HH:mm")
        self._refresh()
        self.changed.emit()

    def _edit_time(self, *, start: bool) -> None:
        title = "开始时间" if start else "结束时间"
        picker = _TimePicker(title, self._start if start else self._end, self)
        try:
            if picker.exec() != QDialog.DialogCode.Accepted:
                return
            chosen = picker.value()
        finally:
            picker.deleteLater()
        if start:
            self._start = chosen
        else:
            self._end = chosen
        with QSignalBlocker(self._all_day):
            self._all_day.setChecked(self._start == self._end)
        self._refresh()
        self.changed.emit()


class _TimePicker(QDialog):
    def __init__(self, title: str, value: QTime, parent: QWidget) -> None:
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setMinimumWidth(290)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 16)
        layout.setSpacing(12)
        grid = QGridLayout()
        grid.setSpacing(8)
        self._hour = self._add_choice(grid, 0, "小时", 24)
        self._minute = self._add_choice(grid, 1, "分钟", 60)
        self._time = QLineEdit(value.toString("HH:mm"))
        self._time.setInputMask("00:00")
        self._time.setAccessibleName("直接输入时间")
        self._time.setMinimumHeight(38)
        grid.addWidget(QLabel("直接输入"), 2, 0, 1, 2)
        grid.addWidget(self._time, 3, 0, 1, 2)
        layout.addLayout(grid)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        self._confirm = buttons.button(QDialogButtonBox.StandardButton.Ok)
        self._confirm.setText("完成")
        self._confirm.setProperty("role", "primary")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)
        self._sync_choices(self._time.text())
        self._time.textChanged.connect(self._sync_choices)
        self._hour.currentIndexChanged.connect(self._sync_time)
        self._minute.currentIndexChanged.connect(self._sync_time)

    @staticmethod
    def _add_choice(grid: QGridLayout, column: int, label: str, count: int) -> QComboBox:
        choice = QComboBox()
        choice.setProperty("role", "timeChoice")
        choice.setAccessibleName(label)
        choice.setMinimumHeight(38)
        choice.addItems([f"{number:02d}" for number in range(count)])
        grid.setColumnStretch(column, 1)
        grid.addWidget(QLabel(label), 0, column)
        grid.addWidget(choice, 1, column)
        return choice

    def _sync_choices(self, text: str) -> None:
        time = QTime.fromString(text, "HH:mm")
        self._confirm.setEnabled(time.isValid())
        if not time.isValid():
            return
        with QSignalBlocker(self._hour), QSignalBlocker(self._minute):
            self._hour.setCurrentIndex(time.hour())
            self._minute.setCurrentIndex(time.minute())

    def _sync_time(self) -> None:
        self._time.setText(QTime(self._hour.currentIndex(), self._minute.currentIndex()).toString("HH:mm"))

    def value(self) -> QTime:
        return QTime.fromString(self._time.text(), "HH:mm")
