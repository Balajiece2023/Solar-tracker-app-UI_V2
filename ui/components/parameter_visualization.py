"""Click-to-expand interactive parameter visualization wrapper."""

from typing import Optional, List
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QDialog,
    QPushButton,
)
import pyqtgraph as pg
from ui.components.sparkline import SparklineWidget
from ui.themes.theme_manager import theme_manager


class ParameterVisualizationCard(QFrame):
    """
    Standard interactive parameter card that expands into full charts upon clicking.
    """

    def __init__(self, title: str, unit: str, icon: str, color: str = "#2563EB", parent=None):
        super().__init__(parent)
        self.title = title
        self.unit = unit
        self.color = color
        self.current_value = 0.0
        self.history: List[float] = []

        self.setObjectName("cardFrame")
        self.setCursor(Qt.PointingHandCursor)
        self.setMinimumHeight(130)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(6)

        # Header Row
        hr = QHBoxLayout()
        ic = QLabel(icon)
        ic.setStyleSheet(f"font-size: 16px; background-color: {color}15; border-radius: 6px; padding: 4px;")
        t = QLabel(title)
        t.setStyleSheet("font-size: 11px; font-weight: 700; color: #718096; text-transform: uppercase;")
        hr.addWidget(ic)
        hr.addWidget(t)
        hr.addStretch()

        self.expand_hint = QLabel("🔍 Click")
        self.expand_hint.setStyleSheet("font-size: 10px; color: #94A3B8;")
        hr.addWidget(self.expand_hint)
        layout.addLayout(hr)

        # Value
        self.val_lbl = QLabel("0.0")
        self.val_lbl.setStyleSheet("font-size: 24px; font-weight: 800; color: #172B4D;")
        layout.addWidget(self.val_lbl)

        # Sparkline
        self.sparkline = SparklineWidget(color=color)
        layout.addWidget(self.sparkline)

    def set_value(self, val: float, formatted_text: str = None):
        self.current_value = val
        self.history.append(val)
        if len(self.history) > 60:
            self.history.pop(0)

        text = formatted_text if formatted_text else f"{val:.1f} {self.unit}"
        self.val_lbl.setText(text)
        self.sparkline.add_value(val)

    def mousePressEvent(self, event):
        dialog = ParameterDetailDialog(self.title, self.unit, self.history, self.color, self)
        dialog.exec()


class ParameterDetailDialog(QDialog):
    """Expanded historical inspection modal."""

    def __init__(self, title: str, unit: str, history: List[float], color: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f"{title} • Detailed Telemetry History")
        self.setFixedSize(620, 420)
        theme = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {theme.bg_main}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        hdr = QLabel(f"📈 {title} Real-Time & Historical Performance")
        hdr.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {theme.text_primary};")
        layout.addWidget(hdr)

        # PyQtGraph widget
        plot_card = QFrame()
        plot_card.setObjectName("cardFrame")
        cl = QVBoxLayout(plot_card)
        cl.setContentsMargins(10, 10, 10, 10)

        plot = pg.PlotWidget()
        plot.showGrid(x=True, y=True, alpha=0.3)
        plot.setLabel("left", title, units=unit)
        plot.setLabel("bottom", "Recent Telemetry Points")

        pts = history if history else [0.0]
        plot.plot(pts, pen=pg.mkPen(color=color, width=2.5))
        cl.addWidget(plot)
        layout.addWidget(plot_card)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
