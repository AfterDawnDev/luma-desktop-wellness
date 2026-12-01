"""The home page: current colour temperature, next prompts and today's totals."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QCheckBox, QGridLayout, QLabel, QVBoxLayout, QWidget

from luma_desktop.ui.page import card

ROWS = (
    ("display", "当前色温"),
    ("rest", "下次休息"),
    ("water", "下次喝水"),
    ("activity", "下次活动"),
    ("today", "今日完成"),
)


class OverviewPage(QWidget):
    """Label rows the runtime fills in, plus the quick toggles."""

    def __init__(self) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        grid = QGridLayout()
        grid.setHorizontalSpacing(28)
        grid.setVerticalSpacing(16)
        self._values = {}
        for row, (key, title) in enumerate(ROWS):
            caption = QLabel(title)
            caption.setProperty("muted", True)
            value = QLabel("—")
            value.setProperty("role", "value")
            value.setWordWrap(True)
            grid.addWidget(caption, row, 0, Qt.AlignmentFlag.AlignTop)
            grid.addWidget(value, row, 1)
            self._values[key] = value
        grid.setColumnStretch(1, 1)
        layout.addWidget(card(grid))

        toggles = QVBoxLayout()
        toggles.setSpacing(12)
        self.color = QCheckBox("本次运行启用色温")
        toggles.addWidget(self.color)
        self.pause = QCheckBox("暂停提醒")
        toggles.addWidget(self.pause)
        layout.addWidget(card(toggles))
        layout.addStretch()

    def present(self, display: str, rest: str, water: str, activity: str, today: str) -> None:
        self._set("display", display)
        self._set("rest", rest)
        self._set("water", water)
        self._set("activity", activity)
        self._set("today", today)

    def value(self, key: str) -> str:
        return self._values[key].text()

    def set_color(self, enabled: bool) -> None:
        self.color.blockSignals(True)
        self.color.setChecked(enabled)
        self.color.blockSignals(False)

    def _set(self, key: str, text: str) -> None:
        label = self._values[key]
        if label.text() != text:
            label.setText(text)
