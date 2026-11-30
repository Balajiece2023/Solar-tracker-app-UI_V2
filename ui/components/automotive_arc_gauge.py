"""Automotive EV-cluster style semi-circular arc gauge matching user reference screenshot."""

import math
from typing import List, Tuple
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QLinearGradient,
    QPainterPath,
    QFont,
)
from PySide6.QtWidgets import QWidget
from ui.themes.theme_manager import theme_manager


class AutomotiveArcGauge(QWidget):
    """
    Automotive instrument cluster semi-circular arc gauge:
    - Glowing semi-circular track (180° sweep)
    - Value-dependent glowing gradient arc (Emerald green, Lime, Cyan, Amber, Red)
    - Bold center readout with subtitle (e.g. '58%' / 'est of 100%')
    - 3-column sub-metrics row along bottom with thin separators
    - Frosted glass translucent container
    """

    def __init__(
        self,
        title: str = "BATTERY",
        min_val: float = 0.0,
        max_val: float = 100.0,
        initial_val: float = 58.0,
        unit: str = "%",
        arc_color_start: str = "#10B981",
        arc_color_end: str = "#06B6D4",
        sub_title: str = "est of 100%",
        sub_metrics: List[Tuple[str, str]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.title_text = title
        self.min_val = min_val
        self.max_val = max_val
        self.current_val = initial_val
        self.unit_str = unit
        self.color_start = arc_color_start
        self.color_end = arc_color_end
        self.sub_title_text = sub_title
        # List of (value, label) tuples, e.g. [("38", "Charging %"), ("253 km", "left"), ("2854 km", "Traveled")]
        self.sub_metrics = sub_metrics or [
            ("38", "Charging %"),
            ("253 km", "left"),
            ("2854 km", "Traveled"),
        ]

        self.setMinimumSize(260, 220)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, theme):
        self.update()

    def set_value(self, val: float, sub_title: str = None, sub_metrics: List[Tuple[str, str]] = None):
        self.current_val = max(self.min_val, min(self.max_val, val))
        if sub_title is not None:
            self.sub_title_text = sub_title
        if sub_metrics is not None:
            self.sub_metrics = sub_metrics
        self.update()

    def set_arc_colors(self, start_hex: str, end_hex: str):
        self.color_start = start_hex
        self.color_end = end_hex
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = float(self.width())
        h = float(self.height())
        theme = theme_manager.current_theme

        # 1. Frosted glass automotive tile background (Consistent luxury cockpit glass)
        card_rect = QRectF(2, 2, w - 4, h - 4)
        if not theme.is_dark:
            bg_col = QColor(255, 255, 255, 215)
            border_col = QColor(255, 255, 255, 240)
            text_hdr_col = QColor("#475569")
            track_col = QColor(0, 0, 0, 22)
            val_col = QColor("#0F172A")
            sub_val_col = QColor("#0F172A")
            sub_lbl_col = QColor("#64748B")
            sep_col = QColor(0, 0, 0, 25)
        else:
            bg_col = QColor(15, 23, 42, 215)
            border_col = QColor(255, 255, 255, 30)
            text_hdr_col = QColor("#94A3B8")
            track_col = QColor(255, 255, 255, 30)
            val_col = QColor("#FFFFFF")
            sub_val_col = QColor("#FFFFFF")
            sub_lbl_col = QColor("#94A3B8")
            sep_col = QColor(255, 255, 255, 25)

        p.setBrush(bg_col)
        p.setPen(QPen(border_col, 1.2))
        p.drawRoundedRect(card_rect, 16, 16)

        # 2. Card Header Title (Top-center, well separated above the arc)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(text_hdr_col)
        p.drawText(QRectF(16, 14, w - 32, 18), Qt.AlignCenter, self.title_text.upper())

        # 3. Semi-Circular Arc Parameters (Centered with clearance below title)
        arc_cx = w / 2.0
        arc_cy = h * 0.58
        arc_radius = min(w * 0.35, 76.0)
        track_w = 11.0

        arc_rect = QRectF(arc_cx - arc_radius, arc_cy - arc_radius, arc_radius * 2, arc_radius * 2)

        # Background Track (translucent track)
        p.setPen(QPen(track_col, track_w, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(arc_rect, 0 * 16, 180 * 16)

        # Foreground Value Arc
        span_ratio = (self.current_val - self.min_val) / max(0.001, (self.max_val - self.min_val))
        span_ratio = max(0.0, min(1.0, span_ratio))
        # Sweeps clockwise starting at 180°
        span_angle_deg = -180.0 * span_ratio

        arc_grad = QLinearGradient(arc_cx - arc_radius, arc_cy, arc_cx + arc_radius, arc_cy)
        arc_grad.setColorAt(0.0, QColor(self.color_start))
        arc_grad.setColorAt(1.0, QColor(self.color_end))

        # Glowing soft halo under active arc
        glow_pen = QPen(QBrush(arc_grad), track_w + 6, Qt.SolidLine, Qt.RoundCap)
        glow_col = QColor(self.color_start)
        glow_col.setAlpha(60)
        p.setPen(QPen(glow_col, track_w + 6, Qt.SolidLine, Qt.RoundCap))
        p.drawArc(arc_rect, 180 * 16, int(span_angle_deg * 16))

        # Crisp active arc
        active_pen = QPen(QBrush(arc_grad), track_w, Qt.SolidLine, Qt.RoundCap)
        p.setPen(active_pen)
        p.drawArc(arc_rect, 180 * 16, int(span_angle_deg * 16))

        # 4. Large Center Value Readout (e.g. 58% or 14.5v in crisp white)
        p.setFont(QFont("Segoe UI", 25, QFont.Bold))
        p.setPen(val_col)
        if self.unit_str == "%":
            val_str = f"{self.current_val:.0f}%"
        elif self.unit_str == "v" or self.unit_str == "V":
            val_str = f"{self.current_val:.1f}v"
        else:
            val_str = f"{self.current_val:.1f}{self.unit_str}"

        p.drawText(QRectF(arc_cx - 90, arc_cy - 48, 180, 36), Qt.AlignCenter, val_str)

        # Subtitle below value (e.g. 'est of 100%') in accent color
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(self.color_start))
        p.drawText(QRectF(arc_cx - 90, arc_cy - 12, 180, 18), Qt.AlignCenter, self.sub_title_text)

        # 5. Bottom 3-Column Sub-Metrics Strip
        bottom_y = h - 48
        num_metrics = len(self.sub_metrics)
        if num_metrics > 0:
            col_w = (w - 24) / float(num_metrics)
            for i, (m_val, m_lbl) in enumerate(self.sub_metrics):
                col_x = 12 + i * col_w

                # Value
                p.setFont(QFont("Segoe UI", 11, QFont.Bold))
                p.setPen(sub_val_col)
                p.drawText(QRectF(col_x, bottom_y - 2, col_w, 20), Qt.AlignCenter, m_val)

                # Label
                p.setFont(QFont("Segoe UI", 8, QFont.Bold))
                p.setPen(sub_lbl_col)
                p.drawText(QRectF(col_x, bottom_y + 18, col_w, 16), Qt.AlignCenter, m_lbl)

                # Vertical separator between columns
                if i < num_metrics - 1:
                    sep_x = col_x + col_w
                    p.setPen(QPen(sep_col, 1))
                    p.drawLine(QPointF(sep_x, bottom_y + 2), QPointF(sep_x, bottom_y + 30))
