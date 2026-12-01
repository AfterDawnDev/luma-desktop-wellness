"""Shared page shell: a heading, a one-line description and a body."""

from PySide6.QtWidgets import QFrame, QLabel, QLayout, QSizePolicy, QVBoxLayout, QWidget


class Page(QWidget):
    """Wraps a page body with the standard heading block."""

    def __init__(self, title: str, description: str = "") -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)
        header = QWidget()
        header.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        head = QVBoxLayout(header)
        head.setContentsMargins(0, 0, 0, 0)
        head.setSpacing(4)
        heading = QLabel(title)
        heading.setProperty("role", "heading")
        head.addWidget(heading)
        if description:
            caption = QLabel(description)
            caption.setProperty("role", "caption")
            caption.setWordWrap(True)
            head.addWidget(caption)
        outer.addWidget(header)
        outer.addSpacing(16)
        self.body = QVBoxLayout()
        self.body.setSpacing(14)
        outer.addLayout(self.body, stretch=1)


def card(*contents: QWidget | QLayout, max_width: int | None = None) -> QFrame:
    """A white rounded surface holding widgets or layouts."""
    frame = QFrame()
    frame.setProperty("role", "card")
    if max_width is not None:
        frame.setMaximumWidth(max_width)
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(18, 14, 18, 14)
    layout.setSpacing(10)
    for item in contents:
        if isinstance(item, QLayout):
            layout.addLayout(item)
        else:
            layout.addWidget(item)
    return frame
