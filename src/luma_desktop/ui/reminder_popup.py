"""A single non-modal surface for all due reminders."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from luma_desktop.reminders.scheduler import Action, Kind, Snapshot
from luma_desktop.ui.page import card


LABELS = {
    Kind.LONG_BREAK: "长休息",
    Kind.SHORT_BREAK: "短休息",
    Kind.HYDRATION: "喝水",
    Kind.ACTIVITY: "活动",
}

ACTIVITY_PROMPTS = (
    "起身走动两分钟，让血液循环起来。",
    "肩颈和腰背各拉伸 20 秒，再继续。",
)


class ReminderPopup(QDialog):
    respond = Signal(object, object)
    start_rest = Signal(object)

    def __init__(self, parent) -> None:
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Luma 提醒")
        self.setMinimumWidth(360)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 18)
        layout.setSpacing(12)
        title = QLabel("Luma 提醒")
        title.setProperty("role", "value")
        font = title.font()
        font.setBold(True)
        title.setFont(font)
        layout.addWidget(title)
        self.rows = {}
        for kind, label in LABELS.items():
            block = QVBoxLayout()
            block.setSpacing(10)
            caption = QLabel(label)
            caption.setProperty("muted", True)
            block.addWidget(caption)
            detail = QLabel()
            detail.setWordWrap(True)
            block.addWidget(detail)
            actions = QHBoxLayout()
            actions.setSpacing(8)
            primary = QPushButton()
            primary.setProperty("role", "primary")
            primary.clicked.connect(lambda checked=False, item=kind: self._primary(item))
            actions.addWidget(primary)
            for title_text, action in (("稍后 5 分钟", Action.SNOOZE), ("跳过", Action.SKIP)):
                button = QPushButton(title_text)
                button.clicked.connect(lambda checked=False, item=kind, choice=action:
                                       self.respond.emit(item, choice))
                actions.addWidget(button)
            block.addLayout(actions)
            frame = card(block)
            layout.addWidget(frame)
            self.rows[kind] = (frame, detail, primary)
        self._resting = None
        self._activity_prompt = 0

    def _primary(self, kind: Kind) -> None:
        if kind in (Kind.LONG_BREAK, Kind.SHORT_BREAK) and kind != self._resting:
            self.start_rest.emit(kind)
        else:
            self.respond.emit(kind, Action.COMPLETE)

    def present(self, state: Snapshot) -> None:
        visible = set(state.pending)
        self._resting = state.resting
        if self._resting is not None:
            visible.add(self._resting)
        if not visible:
            self.hide()
            return
        activity_was_shown = self.rows[Kind.ACTIVITY][0].isVisible()
        for kind, (frame, detail, primary) in self.rows.items():
            frame.setVisible(kind in visible)
            if kind == Kind.HYDRATION:
                detail.setText("喝一杯水，完成后重新计时。")
                primary.setText("完成")
                primary.setEnabled(True)
            elif kind == Kind.ACTIVITY:
                if not activity_was_shown:
                    self._activity_prompt += 1
                detail.setText(ACTIVITY_PROMPTS[self._activity_prompt % len(ACTIVITY_PROMPTS)])
                primary.setText("完成")
                primary.setEnabled(True)
            elif kind == self._resting:
                detail.setText(f"剩余 {state.rest_seconds} 秒" if state.rest_seconds else "休息时间已到。")
                primary.setText("完成")
                primary.setEnabled(state.rest_seconds == 0)
            else:
                detail.setText("望向远处，让眼睛休息一下。" if kind == Kind.SHORT_BREAK
                               else "离开屏幕，休息一会儿。")
                primary.setText("开始")
                primary.setEnabled(True)
        self.adjustSize()
        if not self.isVisible():
            screen = self.parentWidget().screen() or QGuiApplication.primaryScreen()
            if screen:
                area = screen.availableGeometry()
                self.move(area.right() - self.width() - 24, area.bottom() - self.height() - 24)
            self.show()

    def reject(self) -> None:
        visible = [kind for kind, (frame, _, _) in self.rows.items() if frame.isVisible()]
        for kind in visible:
            self.respond.emit(kind, Action.SNOOZE)
