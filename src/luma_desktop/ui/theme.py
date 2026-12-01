"""Brand palette and the one stylesheet applied at startup."""

from PySide6.QtWidgets import QApplication

PRIMARY = "#5489C8"
SURFACE = "#EAF1FC"
PAGE = "#F7F8FA"
TEXT = "#252A31"
MUTED = "#858D98"
BORDER = "#E3E7ED"

STYLESHEET = f"""
QWidget {{
    background: {PAGE};
    color: {TEXT};
    font-size: 13px;
}}
QLabel {{ background: transparent; }}
QLabel[muted="true"] {{ color: {MUTED}; }}
QListWidget {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget::item {{
    padding: 8px 10px;
    border-radius: 8px;
    color: {TEXT};
}}
QListWidget::item:selected {{
    background: {SURFACE};
    color: {PRIMARY};
}}
QPushButton {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 6px 14px;
}}
QPushButton:hover {{ border-color: {PRIMARY}; }}
QPushButton:pressed {{ background: {SURFACE}; }}
QPushButton:disabled {{ color: {MUTED}; }}
QGroupBox {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-radius: 10px;
    margin-top: 12px;
    padding: 10px;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 10px;
    padding: 0 4px;
    color: {MUTED};
}}
QTableWidget {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-radius: 10px;
    gridline-color: {BORDER};
}}
QHeaderView::section {{
    background: {SURFACE};
    color: {MUTED};
    border: none;
    padding: 6px;
}}
QSpinBox, QLineEdit, QTimeEdit {{
    background: #FFFFFF;
    border: 1px solid {BORDER};
    border-radius: 6px;
    padding: 4px 6px;
}}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyleSheet(STYLESHEET)
