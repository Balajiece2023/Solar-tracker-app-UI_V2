"""Status pill indicator widget with pulsing colored dot."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QFont
from PySide6.QtWidgets import QWidget, QHBoxLayout, QLabel
from core.constants import (
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_PRIMARY_BLUE,
    COLOR_SECONDARY_TEXT,
)


class StatusPill(QWidget):
    def __init__(self, label: str = "STATUS", initial_state: str = "IDLE", parent=None):
        super().__init__(parent)
        self.label_prefix = label
        self.state = initial_state
        self.detail_text = ""

        self.setFixedHeight(28)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 2, 10, 2)
        layout.setSpacing(6)

        self.dot = DotWidget(COLOR_SUCCESS)
        self.text_label = QLabel(f"{label}: {initial_state}")
        self.text_label.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {COLOR_SECONDARY_TEXT};")

        layout.addWidget(self.dot)
        layout.addWidget(self.text_label)

        self.setObjectName("statusPill")
        self.update_appearance()

    def set_status(self, state: str, detail: str = ""):
        self.state = state.upper()
        self.detail_text = detail
        display = f"{self.label_prefix}: {self.state}"
        self.text_label.setText(display)
        self.setToolTip(f"{display} - {detail}" if detail else display)
        self.update_appearance()

    def update_appearance(self):
        color_map = {
            "CONNECTED": (COLOR_SUCCESS, "#DCFCE7"),
            "HEALTHY": (COLOR_SUCCESS, "#DCFCE7"),
            "SIMULATING": (COLOR_PRIMARY_BLUE, "#DBEAFE"),
            "AUTO_TRACKING": (COLOR_PRIMARY_BLUE, "#DBEAFE"),
            "CONNECTING": (COLOR_WARNING, "#FEF3C7"),
            "WARNING": (COLOR_WARNING, "#FEF3C7"),
            "ERROR": (COLOR_CRITICAL, "#FEE2E2"),
            "DISCONNECTED": (COLOR_CRITICAL, "#FEE2E2"),
            "OFFLINE": (COLOR_CRITICAL, "#FEE2E2"),
        }
        fg, bg = color_map.get(self.state, (COLOR_SECONDARY_TEXT, "#F1F5F9"))
        self.dot.set_color(fg)
        self.text_label.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {fg};")
        self.setStyleSheet(f"""
            QWidget#statusPill {{
                background-color: {bg};
                border: 1px solid {fg}40;
                border-radius: 14px;
            }}
        """)


class DotWidget(QWidget):
    def __init__(self, color_hex: str, parent=None):
        super().__init__(parent)
        self.setFixedSize(8, 8)
        self.color = QColor(color_hex)

    def set_color(self, color_hex: str):
        self.color = QColor(color_hex)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(self.color)
        painter.drawEllipse(0, 0, 8, 8)
