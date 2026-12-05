"""A single non-modal surface for all due reminders."""

from PySide6.QtCore import QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import QDialog, QGridLayout, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from luma_desktop.reminders.scheduler import Action, BREAK_KINDS, Kind, Snapshot
from luma_desktop.ui.branding import mascot
from luma_desktop.ui.page import card


LABELS = {
    Kind.LONG_BREAK: "长休息",
    Kind.SHORT_BREAK: "休息",
    Kind.HYDRATION: "喝水",
}

BREAK_PROMPTS = (
    "眼睛歇一会儿，看看远处吧。",
    "小主，起来走两步呀。",
    "放松肩膀，伸个懒腰吧。",
)


class ReminderPopup(QDialog):
    respond = Signal(object, object)
    start_rest = Signal(object)

    def __init__(self, parent) -> None:
        super().__init__(parent, Qt.WindowType.Tool | Qt.WindowType.WindowStaysOnTopHint
                         | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setObjectName("reminderPopup")
        self.setWindowTitle("Luma 提醒")
        self.setFixedWidth(390)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        sections = QVBoxLayout()
        sections.setSpacing(18)
        surface = card(sections)
        surface.setProperty("role", "reminderSurface")
        layout.addWidget(surface)
        self.rows = {}
        self._titles = {}
        self._finish_buttons = {}
        for kind, label in LABELS.items():
            frame = QWidget()
            block = QVBoxLayout(frame)
            block.setContentsMargins(0, 0, 0, 0)
            block.setSpacing(10)
            intro = QHBoxLayout()
            intro.setSpacing(14)
            is_break = kind in BREAK_KINDS
            intro.addWidget(mascot("stretch" if is_break else "head", 101, 91))
            words = QVBoxLayout()
            words.setSpacing(5)
            badge = QLabel(label)
            badge.setProperty("role", "popupKind")
            words.addWidget(badge, alignment=Qt.AlignmentFlag.AlignLeft)
            title = QLabel()
            title.setProperty("role", "popupTitle")
            words.addWidget(title)
            self._titles[kind] = title
            detail = QLabel()
            detail.setWordWrap(True)
            words.addWidget(detail)
            intro.addLayout(words, stretch=1)
            block.addLayout(intro)

            actions = QGridLayout()
            actions.setSpacing(8)
            primary = QPushButton("开始休息" if is_break else "喝完了")
            primary.setProperty("role", "primary")
            primary.clicked.connect(lambda checked=False, item=kind: self._primary(item))
            actions.addWidget(primary, 0, 0, 1, 1 if is_break else 2)
            if is_break:
                finish = QPushButton("已完成")
                finish.clicked.connect(lambda checked=False, item=kind:
                                       self.respond.emit(item, Action.COMPLETE))
                actions.addWidget(finish, 0, 1)
                self._finish_buttons[kind] = finish
            for column, (title_text, action) in enumerate(
                (("稍后 5 分钟", Action.SNOOZE), ("跳过本次", Action.SKIP)),
            ):
                button = QPushButton(title_text)
                button.clicked.connect(lambda checked=False, item=kind, choice=action:
                                       self.respond.emit(item, choice))
                actions.addWidget(button, 1, column)
            actions.setColumnStretch(0, 1)
            actions.setColumnStretch(1, 1)
            block.addLayout(actions)
            sections.addWidget(frame)
            self.rows[kind] = (frame, detail, primary)
        self._break_prompt = -1

    def _primary(self, kind: Kind) -> None:
        if kind in BREAK_KINDS:
            self.start_rest.emit(kind)
        else:
            self.respond.emit(kind, Action.COMPLETE)

    def present(self, state: Snapshot) -> None:
        visible = set(state.pending)
        if state.resting is not None:
            visible.add(state.resting)
        if not visible:
            self.hide()
            return
        for kind in self.rows.keys() - visible:
            self.rows[kind][0].hide()
        for kind, (frame, detail, primary) in self.rows.items():
            if kind not in visible:
                continue
            was_shown = frame.isVisible()
            frame.show()
            title = self._titles[kind]
            if kind == Kind.HYDRATION:
                title.setText("喝口水啦～")
                detail.setText("喝一杯水，完成后重新计时。")
                continue
            resting = kind == state.resting
            primary.setEnabled(not resting)
            finish = self._finish_buttons[kind]
            finish.setEnabled(resting and state.rest_seconds == 0)
            if resting:
                title.setText("休息中" if state.rest_seconds else "休息时间到啦")
                detail.setText(f"还有 {state.rest_seconds} 秒" if state.rest_seconds else "准备好就回来吧。")
            elif kind == Kind.LONG_BREAK:
                title.setText("起来活动一下吧～")
                detail.setText("离开屏幕走两步，松松肩膀。")
            else:
                title.setText("该休息一下啦～")
                if not was_shown:
                    self._break_prompt = (self._break_prompt + 1) % len(BREAK_PROMPTS)
                detail.setText(BREAK_PROMPTS[self._break_prompt])
        if not self.isVisible():
            self._fit_to_corner()
            self.show()
        QTimer.singleShot(0, self, self._fit_to_corner)

    def _fit_to_corner(self) -> None:
        self.adjustSize()
        screen = self.parentWidget().screen() or QGuiApplication.primaryScreen()
        if screen:
            area = screen.availableGeometry()
            self.move(area.right() - self.width() - 24, area.bottom() - self.height() - 24)

    def reject(self) -> None:
        visible = [kind for kind, (frame, _, _) in self.rows.items() if frame.isVisible()]
        for kind in visible:
            self.respond.emit(kind, Action.SNOOZE)
