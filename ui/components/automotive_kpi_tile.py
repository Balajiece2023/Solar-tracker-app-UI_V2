"""Frosted glass automotive control/telemetry tile matching user reference screenshot."""

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QFont,
)
from PySide6.QtWidgets import QWidget
from ui.themes.theme_manager import theme_manager
from scenario_engine.scenario_manager import scenario_manager


class AutomotiveKpiTile(QWidget):
    """
    Frosted glass tile with modern minimalist outline icon, title, large value, and status:
    Matches the clean square/rectangular automotive dashboard tiles in the user's screenshot.
    """

    def __init__(
        self,
        title: str = "BATTERY",
        icon_symbol: str = "🔋",
        main_value: str = "84%",
        sub_status: str = "48.2V • 12A",
        accent_color: str = "#10B981",
        parent=None,
    ):
        super().__init__(parent)
        self.title_text = title
        self.icon_symbol = icon_symbol
        self.value_text = main_value
        self.sub_text = sub_status
        self.accent_hex = accent_color

        self.setMinimumSize(130, 95)
        self.setMaximumHeight(115)
        theme_manager.theme_changed.connect(self._on_theme_changed)
        scenario_manager.scenario_changed.connect(self._on_scenario_changed)

    def _on_theme_changed(self, theme):
        try:
            self.update()
        except RuntimeError:
            pass

    def _on_scenario_changed(self, state):
        try:
            self.update()
        except RuntimeError:
            pass

    def set_data(self, value: str, sub_text: str = None, accent_color: str = None):
        self.value_text = value
        if sub_text is not None:
            self.sub_text = sub_text
        if accent_color is not None:
            self.accent_hex = accent_color
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = float(self.width())
        h = float(self.height())
        theme = theme_manager.current_theme

        # Frosted glass card adapting dynamically to active theme and scenario
        tile_rect = QRectF(2, 2, w - 4, h - 4)
        sc_state = scenario_manager.current_state
        is_light = not theme.is_dark and getattr(sc_state.primary_scenario, "name", "") not in ("NIGHT", "CYCLONE")

        if is_light:
            bg_col = QColor(255, 255, 255, 225)
            border_col = QColor(203, 213, 225, 240)
            title_col = QColor("#334155")
            sub_col = QColor("#64748B")
        else:
            bg_col = QColor(15, 23, 42, 190)
            border_col = QColor(255, 255, 255, 35)
            title_col = QColor("#94A3B8")
            sub_col = QColor("#CBD5E1")

        p.setBrush(bg_col)
        p.setPen(QPen(border_col, 1.2))
        p.drawRoundedRect(tile_rect, 14, 14)

        # Left / Top Icon
        p.setFont(QFont("Segoe UI Emoji", 15))
        p.drawText(QRectF(14, 12, 28, 28), Qt.AlignCenter, self.icon_symbol)

        # Title (uppercase clean label)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(title_col)
        p.drawText(QRectF(46, 14, w - 54, 18), Qt.AlignLeft, self.title_text.upper())

        # Main Bold Readout
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.setPen(QColor(self.accent_hex))
        p.drawText(QRectF(14, 42, w - 28, 26), Qt.AlignLeft, self.value_text)

        # Subtext / Auxiliary Telemetry
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(sub_col)
        p.drawText(QRectF(14, 68, w - 28, 18), Qt.AlignLeft, self.sub_text)
