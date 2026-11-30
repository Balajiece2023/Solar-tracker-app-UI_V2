"""Automotive style status indicator bar spread across the bottom of the dashboard."""

from PySide6.QtCore import Qt, QRectF, QSize
from PySide6.QtGui import QPainter, QColor, QFont, QPen
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel, QFrame, QSizePolicy
from ui.themes.theme_manager import theme_manager
from scenario_engine.scenario_manager import scenario_manager


class AutomotiveStatusBar(QWidget):
    """
    Status bar spread across the bottom of the dashboard inspired by the
    automotive cluster status indicator icon row in the user's reference screenshot.
    Dynamically adapts frosted glass and typography to active theme and scenario.
    """

    def sizeHint(self):
        return QSize(800, 42)

    def minimumSizeHint(self):
        return QSize(600, 42)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(42)
        self.setMinimumWidth(0)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 4, 12, 4)
        layout.setSpacing(8)

        self._indicators = {}
        self._indicator_colors = {}

        indicators_def = [
            ("tracker", "☀️ ALIGNED", "#10B981"),
            ("wind", "💨 WIND SAFE", "#06B6D4"),
            ("bms", "🔋 BMS OK", "#10B981"),
            ("grid", "⚡ GRID SYNC", "#10B981"),
            ("weather", "🌦️ SENSORS OK", "#06B6D4"),
            ("comms", "🌐 ONLINE", "#10B981"),
            ("alarms", "🛡️ NOMINAL", "#10B981"),
        ]

        for key, text, col in indicators_def:
            pill = QLabel(text)
            pill.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)
            layout.addWidget(pill)
            self._indicators[key] = pill
            self._indicator_colors[key] = col

        layout.addStretch()

        # Digital Clock & Date badge on the right
        self.clock_badge = QLabel("10:21 PM • SOLAR HORIZON")
        layout.addWidget(self.clock_badge)

        # Apply initial theme styling
        self.apply_theme_style()

        # Connect theme and scenario signals
        theme_manager.theme_changed.connect(self._on_theme_changed)
        scenario_manager.scenario_changed.connect(self._on_scenario_changed)

    def _on_theme_changed(self, theme):
        try:
            self.apply_theme_style()
        except RuntimeError:
            pass

    def _on_scenario_changed(self, state):
        try:
            self.apply_theme_style()
        except RuntimeError:
            pass

    def apply_theme_style(self):
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state

        is_light = not theme.is_dark and getattr(sc_state.primary_scenario, "name", "") not in ("NIGHT", "CYCLONE")

        if is_light:
            bg_col = "rgba(255, 255, 255, 0.75)"
            border_col = "rgba(203, 213, 225, 0.85)"
            clock_col = "#475569"
        else:
            bg_col = "rgba(15, 23, 42, 0.55)"
            border_col = "rgba(255, 255, 255, 0.12)"
            clock_col = "#94A3B8"

        for key, pill in self._indicators.items():
            col = self._indicator_colors.get(key, "#10B981")
            pill.setStyleSheet(f"""
                QLabel {{
                    background-color: {bg_col};
                    color: {col};
                    border: 1px solid {border_col};
                    border-radius: 6px;
                    padding: 3px 8px;
                    font-size: 10px;
                    font-weight: 700;
                    letter-spacing: 0.2px;
                }}
            """)

        self.clock_badge.setStyleSheet(f"""
            QLabel {{
                color: {clock_col};
                font-size: 10px;
                font-weight: 600;
                padding-right: 4px;
            }}
        """)

    def set_indicator(self, key: str, text: str, col: str):
        if key in self._indicators:
            self._indicators[key].setText(text)
            self._indicator_colors[key] = col
            self.apply_theme_style()

    def update_clock(self, time_str: str):
        self.clock_badge.setText(time_str)
