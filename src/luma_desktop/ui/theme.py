"""Brand tokens and the one stylesheet applied at startup."""

from pathlib import Path

from PySide6.QtWidgets import QApplication

PRIMARY = "#F4A249"
ACCENT = "#A94307"
PRIMARY_DARK = "#E69334"
SURFACE = "#FCF0E3"
SELECTED = "#FBE3CB"
PAGE = "#FBF8F4"
SIDEBAR = "#F8F2EB"
UTILITY = "#F8F2EB"
CARD = "#FFFDFA"
TEXT = "#2B241E"
MUTED = "#655951"
BORDER = "#ECE1D8"
FIELD_BORDER = "#D9C9BD"
WATER = "#3070C3"
WATER_FILL = "#4AA2F5"
TIMER_ORANGE = "#F99123"
ASSETS = (Path(__file__).parent / "assets").as_posix()

STYLESHEET = f"""
QWidget {{
    color: {TEXT};
    font-family: "Segoe UI", "Microsoft YaHei UI", sans-serif;
    font-size: 13px;
    background: transparent;
}}
#mainWindow, QDialog {{ background: {PAGE}; }}
#navigationRail {{ background: {SIDEBAR}; border-right: 1px solid {UTILITY}; }}

QMenu {{
    background: {CARD};
    border: 1px solid {FIELD_BORDER};
    border-radius: 9px;
    padding: 5px;
}}
QMenu::item {{ padding: 6px 14px; border-radius: 5px; }}
QMenu::item:selected {{ background: {SELECTED}; }}
QMenu::separator {{
    height: 1px;
    margin: 3px 8px;
    border-top: 1px dashed {FIELD_BORDER};
}}

QLabel[role="heading"] {{ font-size: 29px; font-weight: 700; }}
QLabel[role="greeting"] {{ font-size: 33px; font-weight: 700; }}
QLabel[role="brandName"] {{ font-size: 23px; font-weight: 700; }}
QLabel[role="countdown"] {{ font-size: 42px; font-weight: 700; }}
QLabel[role="pauseMark"] {{ background: {SURFACE}; border-radius: 10px; }}
QLabel[role="caption"] {{ color: {MUTED}; font-size: 12px; }}
QLabel[role="subtitle"] {{ color: {MUTED}; font-size: 15px; }}
QLabel[role="value"] {{ font-size: 15px; }}
QLabel[muted="true"] {{ color: {MUTED}; }}
QLabel[role="section"] {{ font-size: 17px; font-weight: 700; }}
QLabel[role="reminderLabel"] {{ font-size: 16px; font-weight: 600; }}
QLabel[role="temperatureChip"] {{ background: {SURFACE}; border-radius: 11px; padding: 5px 2px; }}
QLabel[role="popupKind"] {{ background: {SELECTED}; color: {ACCENT}; border-radius: 9px;
                          font-weight: 700; padding: 4px 8px; }}
QLabel[role="popupTitle"] {{ font-size: 23px; font-weight: 700; }}
QLabel[role="alert"] {{ color: {TEXT}; background: {UTILITY}; border-radius: 10px; padding: 8px 12px; }}

QFrame[role="card"] {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 18px;
}}
QFrame[role="rule"] {{ background: {BORDER}; }}
QFrame[role="overviewRest"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(255,255,255,240),
                                stop:0.48 rgba(255,248,239,224), stop:1 rgba(252,227,195,217));
    border: 1px solid rgba(255,255,255,242);
    border-radius: 23px;
}}
QFrame[role="overviewWater"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(246,251,255,244),
                                stop:1 rgba(222,237,253,221));
    border: 1px solid rgba(255,255,255,245);
    border-radius: 21px;
}}
QFrame[role="overviewGlass"], QPushButton[role="overviewPause"] {{
    background: qlineargradient(x1:0, y1:0, x2:0.72, y2:1, stop:0 rgba(255,255,255,242),
                                stop:1 rgba(252,245,238,210));
    border: 1px solid rgba(255,255,255,248);
    border-radius: 21px;
}}
QFrame[role="overviewWaterMark"] {{ background: #E0EEFD; border-radius: 11px; }}
QFrame[role="overviewWarmMark"] {{ background: {SURFACE}; border-radius: 11px; }}
QFrame[role="accentPanel"] {{ background: {SURFACE}; border-radius: 20px; }}

#sections {{
    background: transparent;
    border: none;
    outline: none;
    font-size: 15px;
}}
#sections::item {{
    color: {TEXT};
    height: 40px;
    padding: 0 10px;
    margin: 0 0 11px;
    border: 1px solid transparent;
    border-radius: 18px;
}}
#sections::item:hover {{ background: {UTILITY}; }}
#sections::item:selected {{
    background: {SELECTED};
    color: {ACCENT};
    font-weight: 700;
}}
#sections::item:focus {{ border: 1px solid {ACCENT}; }}

QPushButton {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 15px;
    padding: 7px 14px;
    color: {TEXT};
}}
QPushButton:hover {{ border-color: {ACCENT}; color: {ACCENT}; }}
QPushButton:focus {{ border-color: {ACCENT}; }}
QPushButton:pressed {{ background: {SURFACE}; }}
QPushButton:disabled {{ color: {MUTED}; border-color: {BORDER}; }}
QPushButton[role="primary"] {{
    background: {PRIMARY};
    border: 1px solid {PRIMARY};
    color: {TEXT};
    font-weight: bold;
}}
QPushButton[role="primary"]:hover {{ background: {PRIMARY_DARK}; border-color: {PRIMARY_DARK}; }}
QPushButton[role="primary"]:disabled {{ background: {SURFACE}; border-color: {SURFACE}; color: {MUTED}; }}
QPushButton[role="ghost"] {{ background: transparent; border: none; color: {MUTED}; }}
QPushButton[role="ghost"]:hover {{ color: {ACCENT}; }}
QPushButton[role="ghost"]:focus {{ border: 1px solid {ACCENT}; }}
QPushButton[role="mode"] {{ min-height: 26px; padding: 4px 14px; font-weight: 600; }}
QPushButton[role="mode"]:checked {{
    background: {SELECTED};
    color: {ACCENT};
    border-color: {FIELD_BORDER};
}}
QPushButton[role="mode"]:checked:focus {{
    border-color: {ACCENT};
}}

QPushButton[role="ringPause"] {{ background: #FFF6EA; border: 1px solid #EFDCC6;
                                border-radius: 13px; padding: 0; }}
QPushButton[role="ringPause"]:hover {{ background: {CARD}; border-color: {PRIMARY}; }}
QPushButton[role="ringPause"]:focus {{ border-color: {ACCENT}; }}
QPushButton[role="overviewPause"] {{ text-align: left; padding-left: 69px;
                                    font-size: 17px; font-weight: 700; }}
QPushButton[role="overviewPause"]:checked {{ background: {SURFACE}; }}
QPushButton[role="overviewPause"]:checked QLabel[role="pauseMark"] {{ background: {SELECTED}; }}

QProgressBar[role="waterProgress"], QProgressBar[role="restProgress"] {{
    border: none; border-radius: 5px; min-height: 10px; max-height: 10px;
}}
QProgressBar[role="waterProgress"] {{ background: #D8E8FA; }}
QProgressBar[role="waterProgress"]::chunk {{ background: {WATER_FILL}; border-radius: 5px; }}
QProgressBar[role="restProgress"] {{ background: #FBE9D7; }}
QProgressBar[role="restProgress"]::chunk {{ background: {TIMER_ORANGE}; border-radius: 5px; }}

QSpinBox, QLineEdit, QTimeEdit {{
    background: {CARD};
    border: 1px solid {FIELD_BORDER};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {PRIMARY};
}}
QSpinBox:focus, QLineEdit:focus, QTimeEdit:focus {{ border-color: {PRIMARY}; }}
QAbstractSpinBox {{ padding-right: 28px; }}
QAbstractSpinBox::up-button, QAbstractSpinBox::down-button {{
    subcontrol-origin: border;
    width: 25px;
    border-left: 1px solid {BORDER};
}}
QAbstractSpinBox::up-button {{ subcontrol-position: top right; border-top-right-radius: 8px; }}
QAbstractSpinBox::down-button {{ subcontrol-position: bottom right; border-bottom-right-radius: 8px; }}
QAbstractSpinBox::up-button:hover, QAbstractSpinBox::down-button:hover {{ background: {SELECTED}; }}
QAbstractSpinBox::up-arrow {{ image: url("{ASSETS}/step-up.svg"); width: 12px; height: 8px; }}
QAbstractSpinBox::down-arrow {{ image: url("{ASSETS}/step-down.svg"); width: 12px; height: 8px; }}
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

QTableWidget {{
    background: transparent;
    alternate-background-color: {PAGE};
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
