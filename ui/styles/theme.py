"""Theme styling definitions and color palettes."""

from core.constants import (
    COLOR_MAIN_BG,
    COLOR_CARD_BG,
    COLOR_PRIMARY_BLUE,
    COLOR_SECONDARY_BLUE,
    COLOR_CYAN,
    COLOR_NAVY,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_BORDER,
    COLOR_CARD_BORDER,
    COLOR_MUTED_BG,
    COLOR_HOVER_BG,
    COLOR_ACCENT_LIGHT,
    COLOR_DARK_HEADER,
)

QSS_STYLE = f"""
/* Global Reset and Typography */
QWidget {{
    font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
    color: {COLOR_MAIN_TEXT};
    background-color: transparent;
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background-color: {COLOR_MAIN_BG};
}}

/* ScrollBars */
QScrollBar:vertical {{
    border: none;
    background: transparent;
    width: 6px;
    margin: 0px;
}}
QScrollBar::handle:vertical {{
    background: #CBD5E1;
    min-height: 24px;
    border-radius: 3px;
}}
QScrollBar::handle:vertical:hover {{
    background: #94A3B8;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0px;
}}

QScrollBar:horizontal {{
    border: none;
    background: transparent;
    height: 6px;
    margin: 0px;
}}
QScrollBar::handle:horizontal {{
    background: #CBD5E1;
    min-width: 24px;
    border-radius: 3px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0px;
}}

/* Cards and Panels */
QFrame#cardFrame {{
    background-color: {COLOR_CARD_BG};
    border: 1px solid {COLOR_CARD_BORDER};
    border-radius: 12px;
}}

QFrame#cardFrame:hover {{
    border: 1px solid #CBD5E1;
}}

/* Buttons */
QPushButton {{
    background-color: {COLOR_PRIMARY_BLUE};
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 16px;
    font-weight: 600;
    font-size: 13px;
}}
QPushButton:hover {{
    background-color: {COLOR_SECONDARY_BLUE};
}}
QPushButton:pressed {{
    background-color: #1E40AF;
}}
QPushButton:disabled {{
    background-color: #E2E8F0;
    color: #94A3B8;
}}

QPushButton#secondaryButton {{
    background-color: #FFFFFF;
    color: {COLOR_MAIN_TEXT};
    border: 1px solid {COLOR_BORDER};
}}
QPushButton#secondaryButton:hover {{
    background-color: {COLOR_HOVER_BG};
    border-color: #CBD5E1;
}}

QPushButton#dangerButton {{
    background-color: {COLOR_CRITICAL};
    color: #FFFFFF;
}}
QPushButton#dangerButton:hover {{
    background-color: #B91C1C;
}}

/* Inputs & ComboBoxes */
QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
    background-color: #FFFFFF;
    border: 1px solid {COLOR_BORDER};
    border-radius: 6px;
    padding: 6px 10px;
    color: {COLOR_MAIN_TEXT};
    selection-background-color: {COLOR_PRIMARY_BLUE};
}}
QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
    border: 1.5px solid {COLOR_PRIMARY_BLUE};
    background-color: #FFFFFF;
}}

QComboBox::drop-down {{
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 24px;
    border-left: 1px solid {COLOR_BORDER};
}}

/* Tables and Tree Views */
QTableWidget, QTableView {{
    background-color: #FFFFFF;
    border: 1px solid {COLOR_CARD_BORDER};
    border-radius: 8px;
    gridline-color: #F1F5F9;
    selection-background-color: {COLOR_ACCENT_LIGHT};
    selection-color: {COLOR_PRIMARY_BLUE};
}}
QHeaderView::section {{
    background-color: #F8FAFC;
    color: {COLOR_SECONDARY_TEXT};
    padding: 8px 12px;
    border: none;
    border-bottom: 1px solid {COLOR_BORDER};
    font-weight: 600;
    font-size: 12px;
}}

/* Tab Widget */
QTabWidget::pane {{
    border: 1px solid {COLOR_BORDER};
    background: #FFFFFF;
    border-radius: 8px;
}}
QTabBar::tab {{
    background: #F1F5F9;
    color: {COLOR_SECONDARY_TEXT};
    padding: 8px 16px;
    border-top-left-radius: 6px;
    border-top-right-radius: 6px;
    font-weight: 500;
}}
QTabBar::tab:selected {{
    background: #FFFFFF;
    color: {COLOR_PRIMARY_BLUE};
    font-weight: 600;
    border-bottom: 2px solid {COLOR_PRIMARY_BLUE};
}}
"""
