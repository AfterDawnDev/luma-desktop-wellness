"""Shared page shell: a heading, a one-line description and a body."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLayout, QSizePolicy, QVBoxLayout, QWidget


class Page(QWidget):
    """Wraps a page body with the standard heading block."""

    def __init__(self, title: str, description: str = "", artwork: QWidget | None = None,
                 *, title_art: QWidget | None = None) -> None:
        super().__init__()
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(4)
        header = QWidget()
        header.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Maximum)
        heading_row = QHBoxLayout(header)
        heading_row.setContentsMargins(0, 0, 0, 0)
        heading_row.setSpacing(16)
        head = QVBoxLayout()
        head.setSpacing(4)
        heading = QLabel(title)
        heading.setProperty("role", "greeting" if title_art is not None else "heading")
        if title_art is None:
            head.addWidget(heading)
        else:
            title_row = QHBoxLayout()
            title_row.setSpacing(7)
            title_row.addWidget(heading)
            title_row.addWidget(title_art, alignment=Qt.AlignmentFlag.AlignTop)
            title_row.addStretch()
            head.addLayout(title_row)
        if description:
            caption = QLabel(description)
            caption.setProperty("role", "subtitle" if artwork is not None else "caption")
            caption.setWordWrap(True)
            head.addWidget(caption)
        heading_row.addLayout(head, stretch=1)
        if artwork is not None:
            heading_row.addWidget(artwork)
        outer.addWidget(header)
        outer.addSpacing(22 if title_art is not None else 16)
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
