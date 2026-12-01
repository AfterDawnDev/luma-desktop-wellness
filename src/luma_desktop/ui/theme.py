"""Brand tokens and the one stylesheet applied at startup."""

from pathlib import Path

from PySide6.QtWidgets import QApplication

PRIMARY = "#5489C8"
PRIMARY_DARK = "#3F73B0"
SURFACE = "#EAF1FC"
PAGE = "#F7F8FA"
CARD = "#FFFFFF"
TEXT = "#252A31"
MUTED = "#858D98"
BORDER = "#E4E8EE"
FIELD_BORDER = "#CBD4E0"

CHECK_ICON = (Path(__file__).parent / "assets" / "check.svg").as_posix()

STYLESHEET = f"""
QWidget {{
    color: {TEXT};
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
    background: transparent;
}}
#mainWindow, QDialog {{ background: {PAGE}; }}

QLabel[role="heading"] {{ font-size: 21px; font-weight: bold; }}
QLabel[role="caption"] {{ color: {MUTED}; font-size: 12px; }}
QLabel[role="value"] {{ font-size: 14px; }}
QLabel[muted="true"] {{ color: {MUTED}; }}
QLabel[role="section"] {{ color: {MUTED}; font-size: 12px; }}

QFrame[role="card"] {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}

QListWidget {{
    background: transparent;
    border: none;
    outline: none;
}}
QListWidget::item {{
    color: {MUTED};
    padding: 9px 12px;
    margin: 2px 0;
    border-radius: 8px;
}}
QListWidget::item:hover {{ color: {TEXT}; }}
QListWidget::item:selected {{
    background: {SURFACE};
    color: {PRIMARY};
    font-weight: bold;
}}

QPushButton {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 7px 16px;
    color: {TEXT};
}}
QPushButton:hover {{ border-color: {PRIMARY}; color: {PRIMARY}; }}
QPushButton:pressed {{ background: {SURFACE}; }}
QPushButton:disabled {{ color: {MUTED}; border-color: {BORDER}; }}
QPushButton[role="primary"] {{
    background: {PRIMARY};
    border: 1px solid {PRIMARY};
    color: #FFFFFF;
    font-weight: bold;
}}
QPushButton[role="primary"]:hover {{ background: {PRIMARY_DARK}; border-color: {PRIMARY_DARK}; }}
QPushButton[role="primary"]:disabled {{ background: {SURFACE}; border-color: {SURFACE}; color: {MUTED}; }}
QPushButton[role="ghost"] {{ background: transparent; border: none; color: {MUTED}; }}
QPushButton[role="ghost"]:hover {{ color: {PRIMARY}; }}

QCheckBox {{ background: transparent; spacing: 8px; }}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border: 1px solid {FIELD_BORDER};
    border-radius: 4px;
    background: {CARD};
}}
QCheckBox::indicator:hover {{ border-color: {PRIMARY}; }}
QCheckBox::indicator:checked {{
    background: {PRIMARY};
    border-color: {PRIMARY};
    image: url("{CHECK_ICON}");
}}
QCheckBox::indicator:disabled {{ border-color: {BORDER}; background: {PAGE}; }}

QSpinBox, QLineEdit, QTimeEdit {{
    background: {CARD};
    border: 1px solid {FIELD_BORDER};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {PRIMARY};
}}
QSpinBox:focus, QLineEdit:focus, QTimeEdit:focus {{ border-color: {PRIMARY}; }}
QSlider::groove:horizontal {{
    height: 4px;
    background: {BORDER};
    border-radius: 2px;
}}
QSlider::sub-page:horizontal {{
    background: {PRIMARY};
    border-radius: 2px;
}}
QSlider::handle:horizontal {{
    background: {CARD};
    border: 2px solid {PRIMARY};
    width: 14px;
    height: 14px;
    margin: -7px 0;
    border-radius: 9px;
}}
QSlider::handle:horizontal:hover {{ background: {SURFACE}; }}
QSlider::handle:horizontal:disabled, QSlider::sub-page:horizontal:disabled {{
    border-color: {FIELD_BORDER};
    background: {FIELD_BORDER};
}}

QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{ width: 0; border: none; }}
QAbstractSpinBox::up-arrow, QAbstractSpinBox::down-arrow {{ width: 0; height: 0; image: none; }}

QTableWidget {{
    background: transparent;
    border: none;
    gridline-color: transparent;
    selection-background-color: {SURFACE};
    selection-color: {TEXT};
}}
QTableWidget::item {{ padding: 6px 8px; }}
QHeaderView::section {{
    background: transparent;
    color: {MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 8px 6px;
    font-size: 12px;
}}
QTableCornerButton::section {{ background: transparent; border: none; }}

QScrollArea {{ background: transparent; border: none; }}
QScrollBar:vertical {{ background: transparent; width: 8px; margin: 0; }}
QScrollBar::handle:vertical {{ background: {FIELD_BORDER}; border-radius: 4px; min-height: 32px; }}
QScrollBar::handle:vertical:hover {{ background: {MUTED}; }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 8px; }}
QScrollBar::handle:horizontal {{ background: {FIELD_BORDER}; border-radius: 4px; min-width: 32px; }}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
"""


def apply_theme(app: QApplication) -> None:
    app.setStyleSheet(STYLESHEET)
