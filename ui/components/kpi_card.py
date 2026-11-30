"""Premium Industrial IoT KPI Card widget with live sparkline and trend indicator."""

from PySide6.QtCore import Qt, QPropertyAnimation, Property, QEasingCurve
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QFrame, QVBoxLayout, QHBoxLayout, QLabel, QWidget
from ui.components.sparkline import SparklineWidget
from core.constants import (
    COLOR_CARD_BG,
    COLOR_CARD_BORDER,
    COLOR_PRIMARY_BLUE,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_SUCCESS,
    COLOR_CRITICAL,
    COLOR_MUTED_BG,
)


class KpiCard(QFrame):
    """
    Displays a solar tracker telemetry metric with:
    - Large formatted value
    - Animated smooth numeric updates
    - Sparkline micro-history
    - Trend arrow & delta badge
    - Consistent iconography
    """

    def __init__(self, title: str, unit: str, icon_symbol: str = "⚡", color: str = COLOR_PRIMARY_BLUE, decimals: int = 1, parent=None):
        super().__init__(parent)
        self.setObjectName("cardFrame")
        self.title = title
        self.unit = unit
        self.decimals = decimals
        self.card_color = color
        self._current_val: float = 0.0
        self._prev_val: float = 0.0

        self.setMinimumHeight(130)
        self.setStyleSheet(f"""
            QFrame#cardFrame {{
                background-color: {COLOR_CARD_BG};
                border: 1px solid {COLOR_CARD_BORDER};
                border-radius: 12px;
                padding: 12px;
            }}
            QFrame#cardFrame:hover {{
                border: 1px solid #CBD5E1;
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(6)

        # Header Row: Title and Icon Badge
        header_layout = QHBoxLayout()
        header_layout.setSpacing(8)

        self.icon_badge = QLabel(icon_symbol)
        self.icon_badge.setFixedSize(32, 32)
        self.icon_badge.setAlignment(Qt.AlignCenter)
        self.icon_badge.setStyleSheet(f"""
            background-color: {color}15;
            color: {color};
            border-radius: 8px;
            font-size: 14px;
            font-weight: bold;
        """)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet(f"""
            color: {COLOR_SECONDARY_TEXT};
            font-size: 12px;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.5px;
        """)

        header_layout.addWidget(self.icon_badge)
        header_layout.addWidget(self.title_label)
        header_layout.addStretch()

        # Trend pill
        self.trend_label = QLabel("0.0%")
        self.trend_label.setStyleSheet(f"""
            background-color: {COLOR_MUTED_BG};
            color: {COLOR_SECONDARY_TEXT};
            font-size: 11px;
            font-weight: 700;
            padding: 2px 6px;
            border-radius: 6px;
        """)
        header_layout.addWidget(self.trend_label)

        layout.addLayout(header_layout)

        # Value Row: Large number and unit
        val_layout = QHBoxLayout()
        val_layout.setSpacing(4)
        val_layout.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        self.value_label = QLabel("0.0")
        self.value_label.setStyleSheet(f"""
            color: {COLOR_MAIN_TEXT};
            font-size: 26px;
            font-weight: 800;
        """)

        self.unit_label = QLabel(unit)
        self.unit_label.setStyleSheet(f"""
            color: {COLOR_SECONDARY_TEXT};
            font-size: 14px;
            font-weight: 600;
            padding-bottom: 3px;
        """)

        val_layout.addWidget(self.value_label)
        val_layout.addWidget(self.unit_label)
        val_layout.addStretch()

        layout.addLayout(val_layout)

        # Sparkline micro-graph
        self.sparkline = SparklineWidget(color=color, max_points=25)
        layout.addWidget(self.sparkline)

    def set_value(self, val: float):
        """Update value with delta calculation and sparkline tracking."""
        delta = val - self._current_val
        self._prev_val = self._current_val
        self._current_val = val

        # Format display text
        if self.decimals == 0:
            self.value_label.setText(f"{int(round(val))}")
        else:
            self.value_label.setText(f"{val:.{self.decimals}f}")

        # Trend badge
        if abs(delta) < 0.001:
            self.trend_label.setText("● 0.0")
            self.trend_label.setStyleSheet(f"background-color: {COLOR_MUTED_BG}; color: {COLOR_SECONDARY_TEXT}; font-size: 11px; font-weight: 700; padding: 2px 6px; border-radius: 6px;")
        elif delta > 0:
            self.trend_label.setText(f"▲ +{abs(delta):.{self.decimals}f}")
            self.trend_label.setStyleSheet(f"background-color: #DCFCE7; color: {COLOR_SUCCESS}; font-size: 11px; font-weight: 700; padding: 2px 6px; border-radius: 6px;")
        else:
            self.trend_label.setText(f"▼ -{abs(delta):.{self.decimals}f}")
            self.trend_label.setStyleSheet(f"background-color: #FEE2E2; color: {COLOR_CRITICAL}; font-size: 11px; font-weight: 700; padding: 2px 6px; border-radius: 6px;")

        self.sparkline.add_value(val)
