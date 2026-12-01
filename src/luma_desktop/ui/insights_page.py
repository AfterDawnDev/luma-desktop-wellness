"""Today's totals and the last seven days, read from the reminder history."""

from collections.abc import Callable
from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QHeaderView, QLabel, QTableWidget, QTableWidgetItem, QVBoxLayout, QWidget,
)

from luma_desktop.reminders.scheduler import Kind
from luma_desktop.storage.history import DailyTotals
from luma_desktop.ui.page import card

COLUMNS = ("日期", "休息", "喝水", "活动", "完成率")
RATE_NOTE = "完成率 = 完成次数 ÷ 已响应次数（完成、跳过、稍后）"


class InsightsPage(QWidget):
    """Renders the day list from `read_days`: oldest first, today last."""

    def __init__(
        self, read_days: Callable[[], list[tuple[date, DailyTotals]]],
        water_goal: Callable[[], int],
    ) -> None:
        super().__init__()
        self._read_days = read_days
        self._water_goal = water_goal
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)
        summary = QVBoxLayout()
        summary.setSpacing(6)
        self.summary = QLabel()
        self.summary.setProperty("role", "value")
        self.summary.setWordWrap(True)
        summary.addWidget(self.summary)
        self.rate = QLabel()
        self.rate.setProperty("role", "caption")
        self.rate.setWordWrap(True)
        summary.addWidget(self.rate)
        summary_card = card(summary)
        summary_card.setProperty("role", "accentPanel")
        layout.addWidget(summary_card)
        self.days = QTableWidget(0, len(COLUMNS))
        self.days.setHorizontalHeaderLabels(COLUMNS)
        self.days.verticalHeader().setVisible(False)
        self.days.verticalHeader().setDefaultSectionSize(34)
        self.days.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.days.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.days.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.days.setShowGrid(False)
        self.days.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.days.setAlternatingRowColors(True)
        header = self.days.horizontalHeader()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        header.setHighlightSections(False)
        layout.addWidget(card(self.days), stretch=1)
        note = QLabel(RATE_NOTE)
        note.setProperty("role", "caption")
        note.setWordWrap(True)
        layout.addWidget(note)
        self.refresh()

    def refresh(self) -> None:
        days = self._read_days()
        today = days[-1][1] if days else DailyTotals()
        rests = sum(today.completed.get(kind, 0) for kind in (Kind.SHORT_BREAK, Kind.LONG_BREAK))
        water = today.completed.get(Kind.HYDRATION, 0)
        activity = today.completed.get(Kind.ACTIVITY, 0)
        self.summary.setText(
            f"今天：休息 {rests} 次  ·  喝水 {water}/{self._water_goal()} 次  ·  活动 {activity} 次")
        self._show_rate(today)
        self.days.setRowCount(len(days))
        self.days.setMinimumHeight(len(days) * 34 + 40)
        for row, (day, totals) in enumerate(days):
            labels = (
                _day_label(day, days[-1][0]),
                str(sum(totals.completed.get(kind, 0) for kind in (Kind.SHORT_BREAK, Kind.LONG_BREAK))),
                str(totals.completed.get(Kind.HYDRATION, 0)),
                str(totals.completed.get(Kind.ACTIVITY, 0)),
                "—" if totals.completion_rate is None else f"{totals.completion_rate:.0%}",
            )
            for column, text in enumerate(labels):
                item = QTableWidgetItem(text)
                item.setTextAlignment(Qt.AlignmentFlag.AlignCenter)
                self.days.setItem(row, column, item)

    def _show_rate(self, totals: DailyTotals) -> None:
        rate = totals.completion_rate
        if rate is None:
            self.rate.setText("今日完成率：暂无记录，还没有响应的提醒。")
            return
        self.rate.setText(
            f"今日完成率 {rate:.0%}（完成 {sum(totals.completed.values())} / "
            f"已响应 {sum(totals.responded.values())}）")


def _day_label(day: date, today: date) -> str:
    if day == today:
        return "今天"
    if (today - day).days == 1:
        return "昨天"
    return day.strftime("%m-%d")
