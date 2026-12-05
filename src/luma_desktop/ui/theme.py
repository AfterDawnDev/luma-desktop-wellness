"""Brand tokens and the one stylesheet applied at startup."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

PRIMARY = "#FA9B27"
ACCENT = "#A74208"
PRIMARY_DARK = "#ED8D16"
SURFACE = "#FCEEDF"
SELECTED = "#FCE4C9"
PAGE = "#FBF6F0"
SIDEBAR = "#FAF0E6"
UTILITY = "#F8EEE4"
CARD = "#FFFDFA"
TEXT = "#382316"
MUTED = "#6F5745"
BORDER = "#ECE1D8"
FIELD_BORDER = "#D9C9BD"
WATER = "#216BB6"
WATER_FILL = "#409EF6"
TIMER_ORANGE = "#FC8D15"
UI_FONT = '"Noto Sans SC", "Microsoft YaHei UI", "Microsoft YaHei", "Segoe UI", sans-serif'
NUMBER_FONT = '"Segoe UI Variable", "Segoe UI", "Noto Sans SC", "Microsoft YaHei UI", sans-serif'
ACTION_INSET, ACTION_MARK, ACTION_GAP = 22, 50, 16
ASSETS = (Path(__file__).parent / "assets").as_posix()

STYLESHEET = f"""
QWidget {{
    color: {TEXT};
    font-family: {UI_FONT};
    font-size: 13px;
    background: transparent;
}}
#mainWindow, QDialog {{ background: {PAGE}; }}
#navigationRail {{ background: {SIDEBAR}; border-right: 1px solid {UTILITY}; }}
QDialog#reminderPopup {{ background: transparent; }}
QFrame[role="reminderSurface"] {{ background: {CARD}; border-radius: 18px; }}
QFrame#displayStatus {{ background: {SURFACE}; border-radius: 15px; }}
QLabel#displayTemperature {{ font-family: {NUMBER_FONT}; font-size: 20px; font-weight: 700; }}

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
QLabel[role="greeting"] {{ font-size: 34px; font-weight: 800; }}
QLabel[role="brandName"] {{ font-size: 23px; font-weight: 700; }}
QLabel[role="countdown"], QLabel[role="homeNumber"] {{ font-family: {NUMBER_FONT}; }}
QLabel[role="countdown"] {{ font-size: 48px; font-weight: 700; }}
QLabel[role="pauseMark"] {{ background: {SURFACE}; border-radius: 11px; }}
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
QLabel[role="reminderHeading"] {{ font-size: 19px; font-weight: 700; }}
QLabel[role="breakSequence"] {{ color: {MUTED}; background: {UTILITY}; border: none;
                              border-radius: 10px; padding: 9px 14px; }}

QFrame[role="card"] {{
    background: {CARD};
    border: 1px solid {BORDER};
    border-radius: 18px;
}}
QFrame[role="rule"] {{ background: {BORDER}; }}
QFrame[role="overviewRest"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(255,255,255,240),
                                stop:0.48 rgba(255,248,239,224), stop:1 rgba(252,227,195,217));
    border: 1px solid transparent;
    border-radius: 23px;
}}
QFrame[role="overviewWater"] {{
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(246,251,255,244),
                                stop:1 rgba(222,237,253,221));
    border: 1px solid transparent;
    border-radius: 21px;
}}
QFrame[role="overviewGlass"], QPushButton[role="overviewPause"] {{
    background: qlineargradient(x1:0, y1:0, x2:0.72, y2:1, stop:0 rgba(255,255,255,242),
                                stop:1 rgba(252,245,238,210));
    border: 1px solid transparent;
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
QPushButton[role="overviewPause"] {{ text-align: left; padding-left: {ACTION_INSET + ACTION_MARK + ACTION_GAP - 1}px;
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

QSpinBox, QDoubleSpinBox, QLineEdit, QTimeEdit, QComboBox[role="timeChoice"] {{
    background: {CARD};
    border: 1px solid {FIELD_BORDER};
    border-radius: 8px;
    padding: 6px 10px;
    selection-background-color: {PRIMARY};
}}
QSpinBox:focus, QDoubleSpinBox:focus, QLineEdit:focus, QTimeEdit:focus,
QComboBox[role="timeChoice"]:focus {{ border-color: {PRIMARY}; }}
QComboBox[role="timeChoice"]::drop-down {{ border: none; width: 24px; }}
QComboBox[role="timeChoice"]::down-arrow {{ image: url("{ASSETS}/step-down.svg"); width: 12px; height: 8px; }}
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
    if app.platformName() == "windows":
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)
    app.setStyleSheet(STYLESHEET)
