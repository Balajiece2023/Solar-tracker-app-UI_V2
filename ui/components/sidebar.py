"""Collapsible left sidebar navigation component."""

from PySide6.QtCore import Qt, Signal, QPropertyAnimation, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QPushButton,
    QLabel,
    QWidget,
    QButtonGroup,
)
from core.constants import (
    NAV_ITEMS,
    NavigationIndex,
    COLOR_CARD_BG,
    COLOR_PRIMARY_BLUE,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_CARD_BORDER,
    COLOR_HOVER_BG,
    COLOR_ACCENT_LIGHT,
)
from core.signals import signals
from ui.themes.theme_manager import theme_manager


class Sidebar(QFrame):
    """
    Modern collapsible left navigation sidebar.
    Smoothly collapses from 240px to 72px width.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("sidebarFrame")
        self.is_collapsed = False
        self.expanded_width = 240
        self.collapsed_width = 72

        self.setFixedWidth(self.expanded_width)
        self.setStyleSheet(f"""
            QFrame#sidebarFrame {{
                background-color: {COLOR_CARD_BG};
                border-right: 1px solid {COLOR_CARD_BORDER};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 16, 12, 16)
        layout.setSpacing(6)

        # Header / Brand row
        self.brand_layout = QHBoxLayout()
        self.brand_layout.setContentsMargins(4, 0, 4, 12)
        self.brand_layout.setSpacing(10)

        self.logo_label = QLabel("☀️")
        self.logo_label.setFixedSize(36, 36)
        self.logo_label.setAlignment(Qt.AlignCenter)
        self.logo_label.setCursor(Qt.PointingHandCursor)
        self.logo_label.setToolTip("SolarTracker (Click to toggle)")
        self.logo_label.mousePressEvent = lambda e: self.toggle_sidebar()
        self.logo_label.setStyleSheet(f"""
            background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 {COLOR_PRIMARY_BLUE}, stop:1 #06B6D4);
            color: #FFFFFF;
            border-radius: 10px;
            font-size: 18px;
        """)

        self.title_label = QLabel("SolarTracker")
        self.title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: 800;
            color: {COLOR_MAIN_TEXT};
            letter-spacing: -0.3px;
        """)

        self.toggle_btn = QPushButton("◀")
        self.toggle_btn.setFixedSize(28, 28)
        self.toggle_btn.setToolTip("Collapse Sidebar")
        self.toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {COLOR_HOVER_BG};
                color: {COLOR_SECONDARY_TEXT};
                border: 1px solid {COLOR_CARD_BORDER};
                border-radius: 6px;
                font-size: 10px;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: #E2E8F0;
                color: {COLOR_MAIN_TEXT};
            }}
        """)
        self.toggle_btn.clicked.connect(self.toggle_sidebar)

        self.brand_layout.addWidget(self.logo_label)
        self.brand_layout.addWidget(self.title_label, 1)
        self.brand_layout.addWidget(self.toggle_btn)
        layout.addLayout(self.brand_layout)

        # Subtitle badge
        self.sub_badge = QLabel("INDUSTRIAL INTELLIGENCE")
        self.sub_badge.setStyleSheet(f"""
            font-size: 9px;
            font-weight: 700;
            color: {COLOR_SECONDARY_TEXT};
            letter-spacing: 0.8px;
            padding-left: 6px;
            margin-bottom: 8px;
        """)
        layout.addWidget(self.sub_badge)

        # Navigation Buttons Group
        self.button_group = QButtonGroup(self)
        self.button_group.setExclusive(True)
        self.nav_buttons = []

        icon_map = {
            "dashboard": "📊",
            "solar_panel": "☀️",
            "weather": "🌦️",
            "battery": "🔋",
            "bolt": "⚡",
            "analytics": "📈",
            "network": "🌐",
            "shield": "🛡️",
            "alarm": "🔔",
            "settings": "⚙️",
        }

        for item in NAV_ITEMS:
            idx = int(item["index"])
            name = item["title"]
            icon = icon_map.get(item["icon"], "•")

            btn = NavButton(idx, name, icon)
            btn.clicked.connect(lambda checked, i=idx: self._on_button_clicked(i))
            self.button_group.addButton(btn, idx)
            layout.addWidget(btn)
            self.nav_buttons.append(btn)

        layout.addStretch()

        # Bottom System Info
        self.system_info = QLabel("v2.0 • Online")
        self.system_info.setAlignment(Qt.AlignCenter)
        self.system_info.setStyleSheet(f"color: {COLOR_SECONDARY_TEXT}; font-size: 11px; padding: 8px;")
        layout.addWidget(self.system_info)

        # Select first item by default
        self.nav_buttons[0].setChecked(True)
        signals.navigation_requested.connect(self.set_active_index)

        # Theme synchronization
        theme_manager.theme_changed.connect(self._apply_theme)
        self._apply_theme(theme_manager.current_theme)

    def _apply_theme(self, theme):
        self.setStyleSheet(f"""
            QFrame#sidebarFrame {{
                background-color: {theme.card_bg};
                border-right: 1px solid {theme.card_border};
            }}
        """)
        self.title_label.setStyleSheet(f"""
            font-size: 16px;
            font-weight: 800;
            color: {theme.text_primary};
            letter-spacing: -0.3px;
        """)
        self.sub_badge.setStyleSheet(f"""
            font-size: 9px;
            font-weight: 700;
            color: {theme.text_secondary};
            letter-spacing: 0.8px;
            padding-left: 6px;
            margin-bottom: 8px;
        """)
        self.system_info.setStyleSheet(f"color: {theme.text_secondary}; font-size: 11px; padding: 8px;")
        hover_bg = f"{theme.card_border}60"
        self.toggle_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.card_bg};
                color: {theme.text_secondary};
                border: 1px solid {theme.card_border};
                border-radius: 6px;
                font-size: 10px;
                padding: 0px;
            }}
            QPushButton:hover {{
                background-color: {hover_bg};
                color: {theme.text_primary};
            }}
        """)
        for btn in self.nav_buttons:
            btn.apply_theme(theme)

    def _on_button_clicked(self, index: int):
        signals.navigation_requested.emit(index)

    def set_active_index(self, index: int):
        if 0 <= index < len(self.nav_buttons):
            self.nav_buttons[index].setChecked(True)

    def toggle_sidebar(self):
        self.is_collapsed = not self.is_collapsed
        target_w = self.collapsed_width if self.is_collapsed else self.expanded_width

        self.setFixedWidth(target_w)
        self.title_label.setVisible(not self.is_collapsed)
        self.sub_badge.setVisible(not self.is_collapsed)
        self.system_info.setVisible(not self.is_collapsed)
        self.toggle_btn.setVisible(not self.is_collapsed)

        if self.is_collapsed:
            self.brand_layout.setAlignment(Qt.AlignCenter)
            self.brand_layout.setContentsMargins(0, 0, 0, 12)
            self.layout().setContentsMargins(8, 16, 8, 16)
            self.logo_label.setToolTip("Click to Expand Sidebar")
        else:
            self.brand_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
            self.brand_layout.setContentsMargins(4, 0, 4, 12)
            self.layout().setContentsMargins(12, 16, 12, 16)
            self.logo_label.setToolTip("SolarTracker")
            self.toggle_btn.setText("◀")
            self.toggle_btn.setToolTip("Collapse Sidebar")

        for btn in self.nav_buttons:
            btn.set_collapsed(self.is_collapsed)

        signals.sidebar_toggled.emit(not self.is_collapsed)


class NavButton(QPushButton):
    def __init__(self, index: int, title: str, icon: str, parent=None):
        super().__init__(parent)
        self.index = index
        self.title_text = title
        self.icon_text = icon
        self.is_collapsed = False
        self._current_theme = theme_manager.current_theme

        self.setCheckable(True)
        self.setFixedHeight(42)
        self.setCursor(Qt.PointingHandCursor)
        self.update_content()
        self.apply_theme(self._current_theme)

    def set_collapsed(self, collapsed: bool):
        self.is_collapsed = collapsed
        self.update_content()

    def update_content(self):
        if self.is_collapsed:
            self.setText(self.icon_text)
            self.setToolTip(self.title_text)
        else:
            self.setText(f"  {self.icon_text}   {self.title_text}")
            self.setToolTip("")
        self.apply_theme(self._current_theme)

    def apply_theme(self, theme):
        self._current_theme = theme
        hover_bg = f"{theme.primary_accent}20"
        checked_bg = f"{theme.primary_accent}30"
        align = "center" if self.is_collapsed else "left"
        pad_l = "0px" if self.is_collapsed else "12px"
        b_left = f"3.5px solid {theme.primary_accent}" if not self.is_collapsed else "none"
        b_box = f"1px solid {theme.primary_accent}60" if self.is_collapsed else "none"

        self.setStyleSheet(f"""
            QPushButton {{
                background-color: transparent;
                color: {theme.text_primary};
                border: none;
                border-radius: 8px;
                padding-left: {pad_l};
                font-weight: 600;
                font-size: 13px;
                text-align: {align};
            }}
            QPushButton:hover {{
                background-color: {hover_bg};
                color: {theme.primary_accent};
            }}
            QPushButton:checked {{
                background-color: {checked_bg};
                color: {theme.primary_accent};
                font-weight: 700;
                border-left: {b_left};
                border: {b_box};
            }}
        """)
