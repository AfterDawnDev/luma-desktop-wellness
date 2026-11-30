"""A single non-modal surface for all due reminders."""

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QGroupBox, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

from luma_desktop.reminders.scheduler import Action, Kind, Snapshot


LABELS = {
    Kind.LONG_BREAK: "长休息",
    Kind.SHORT_BREAK: "短休息",
    Kind.HYDRATION: "喝水",
}


class ReminderPopup(QDialog):
    respond = Signal(object, object)
    start_rest = Signal(object)

    def __init__(self, parent) -> None:
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setWindowTitle("Luma · 提醒")
        self.setMinimumWidth(340)
        layout = QVBoxLayout(self)
        self.rows = {}
        for kind, label in LABELS.items():
            group = QGroupBox(label)
            row = QVBoxLayout(group)
            detail = QLabel()
            row.addWidget(detail)
            actions = QHBoxLayout()
            primary = QPushButton()
            primary.clicked.connect(lambda checked=False, item=kind: self._primary(item))
            actions.addWidget(primary)
            for title, action in (("稍后 5 分钟", Action.SNOOZE), ("跳过", Action.SKIP)):
                button = QPushButton(title)
                button.clicked.connect(lambda checked=False, item=kind, choice=action:
                                       self.respond.emit(item, choice))
                actions.addWidget(button)
            row.addLayout(actions)
            layout.addWidget(group)
            self.rows[kind] = (group, detail, primary)
        self._resting = None

    def _primary(self, kind: Kind) -> None:
        if kind == Kind.HYDRATION or kind == self._resting:
            self.respond.emit(kind, Action.COMPLETE)
        else:
            self.start_rest.emit(kind)

    def present(self, state: Snapshot) -> None:
        visible = set(state.pending)
        self._resting = state.resting
        if self._resting is not None:
            visible.add(self._resting)
        if not visible:
            self.hide()
            return
        for kind, (group, detail, primary) in self.rows.items():
            group.setVisible(kind in visible)
            if kind == Kind.HYDRATION:
                detail.setText("喝一杯水，完成后重新计时。")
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
                self.move(area.right() - self.width() - 20, area.bottom() - self.height() - 20)
            self.show()

    def reject(self) -> None:
        visible = [kind for kind, (group, _, _) in self.rows.items() if group.isVisible()]
        for kind in visible:
            self.respond.emit(kind, Action.SNOOZE)
