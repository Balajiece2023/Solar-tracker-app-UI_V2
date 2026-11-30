"""High-fidelity Animated Battery storage component inspired by modern EV & BMS UI."""

import math
import random
from typing import List
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QLinearGradient,
    QRadialGradient,
    QFont,
    QPainterPath,
)
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QDialog,
    QFrame,
    QPushButton,
)
import pyqtgraph as pg
from ui.themes.theme_manager import theme_manager
from core.constants import COLOR_SUCCESS, COLOR_WARNING, COLOR_CRITICAL, COLOR_PRIMARY_BLUE


class AnimatedBattery(QWidget):
    """
    Living Battery Storage Visualizer:
    - Glowing liquid energy fill with animated sine wave
    - Rising energy bubbles when actively charging
    - Color responsive to SOC (Emerald Green -> Cyan -> Amber -> Critical Crimson)
    - Terminal voltage & current indicators
    - Click-to-expand BMS Diagnostics dialog
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(220, 200)
        self.setCursor(Qt.PointingHandCursor)

        self.voltage: float = 12.65
        self.current: float = 2.40
        self.soc: float = 85.0
        self.design_capacity: float = 100.0
        self.remaining_capacity: float = 85.0
        self.is_charging: bool = True

        self._displayed_soc: float = 85.0
        self._phase: float = 0.0
        self._bubbles: List[List[float]] = [
            [random.uniform(20, 180), random.uniform(20, 160), random.uniform(1.0, 3.0), random.uniform(2.0, 5.0)]
            for _ in range(14)
        ]

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(35)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, _theme=None):
        try:
            self.update()
        except RuntimeError:
            pass

    def set_battery_data(self, voltage: float, current: float, soc: float, design_cap: float = 100.0):
        self.voltage = voltage
        self.current = current
        self.soc = soc
        self.design_capacity = design_cap
        self.remaining_capacity = (soc / 100.0) * design_cap
        self.is_charging = (current > 0.3)

    def _animate(self):
        self._phase += 0.08
        diff = self.soc - self._displayed_soc
        if abs(diff) > 0.1:
            self._displayed_soc += diff * 0.1

        # Animate energy charging bubbles
        if self.is_charging:
            for b in self._bubbles:
                b[1] -= b[2]
                if b[1] < 10:
                    b[1] = 160
                    b[0] = random.uniform(20, self.width() - 30)

        self.update()

    def mousePressEvent(self, event):
        # Open detailed BMS modal dialog
        dialog = BatteryDetailsDialog(self)
        dialog.exec()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        theme = theme_manager.current_theme

        # 1. Matching frosted glass card background (Uniform luxury cockpit styling)
        card_rect = QRectF(2, 2, w - 4, h - 4)
        if not theme.is_dark:
            bg_col = QColor(255, 255, 255, 215)
            border_col = QColor(255, 255, 255, 240)
            text_hdr_col = QColor("#475569")
            casing_bg = QColor(241, 245, 249, 180)
            casing_border = QColor(203, 213, 225, 200)
            nub_col = QColor("#64748B")
            footer_col = QColor("#475569")
        else:
            bg_col = QColor(15, 23, 42, 215)
            border_col = QColor(255, 255, 255, 30)
            text_hdr_col = QColor("#94A3B8")
            casing_bg = QColor(15, 23, 42, 160)
            casing_border = QColor(255, 255, 255, 40)
            nub_col = QColor("#94A3B8")
            footer_col = QColor("#CBD5E1")

        p.setBrush(bg_col)
        p.setPen(QPen(border_col, 1.2))
        p.drawRoundedRect(card_rect, 16, 16)

        # 2. Card Header Title (Top-center)
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(text_hdr_col)
        p.drawText(QRectF(16, 14, w - 32, 18), Qt.AlignCenter, "SOLID-STATE STORAGE")

        # Determine energy color
        if self._displayed_soc > 50.0:
            c1, c2 = "#10B981", "#06B6D4"  # Emerald to Cyan
            glow_col = QColor(16, 185, 129, 60)
        elif self._displayed_soc > 20.0:
            c1, c2 = "#F59E0B", "#D97706"  # Amber
            glow_col = QColor(245, 158, 11, 60)
        else:
            c1, c2 = "#EF4444", "#DC2626"  # Crimson
            glow_col = QColor(239, 68, 68, 80)

        # Battery outer dimensions
        bx, by = 24.0, 44.0
        bw = w - 48.0
        bh = h - 72.0
        corner_r = 14.0

        # Positive top terminal nub
        nub_w = 28.0
        nub_h = 7.0
        nub_x = (w - nub_w) / 2.0
        p.setBrush(nub_col)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(nub_x, by - nub_h + 1, nub_w, nub_h), 2, 2)

        # Battery glass outer casing
        p.setBrush(casing_bg)
        p.setPen(QPen(casing_border, 1.5))
        p.drawRoundedRect(QRectF(bx, by, bw, bh), corner_r, corner_r)

        # Liquid energy fill clip path
        inner_rect = QRectF(bx + 4, by + 4, bw - 8, bh - 8)
        clip_path = QPainterPath()
        clip_path.addRoundedRect(inner_rect, corner_r - 2, corner_r - 2)

        p.save()
        p.setClipPath(clip_path)

        # Calculate fill height
        norm_soc = max(0.04, min(1.0, self._displayed_soc / 100.0))
        fill_y = (inner_rect.bottom()) - norm_soc * inner_rect.height()

        # Sine wave top
        wave_path = QPainterPath()
        wave_path.moveTo(inner_rect.left() - 5, inner_rect.bottom() + 5)
        wave_path.lineTo(inner_rect.left() - 5, fill_y)

        steps = 30
        step_w = inner_rect.width() / steps
        for i in range(steps + 1):
            wx = inner_rect.left() + i * step_w
            wy = fill_y + math.sin(self._phase + i * 0.4) * 3.5
            wave_path.lineTo(wx, wy)

        wave_path.lineTo(inner_rect.right() + 5, inner_rect.bottom() + 5)
        wave_path.closeSubpath()

        # Gradient liquid
        liquid_grad = QLinearGradient(0, fill_y, 0, inner_rect.bottom())
        liquid_grad.setColorAt(0.0, QColor(c1))
        liquid_grad.setColorAt(1.0, QColor(c2))
        p.fillPath(wave_path, liquid_grad)

        # Charging energy bubbles
        if self.is_charging:
            for b in self._bubbles:
                if b[1] > fill_y and inner_rect.left() < b[0] < inner_rect.right():
                    p.setBrush(QColor(255, 255, 255, 140))
                    p.setPen(Qt.NoPen)
                    p.drawEllipse(QPointF(b[0], b[1]), b[3], b[3])

        p.restore()

        # Battery specular glass sheen
        p.save()
        p.setClipPath(clip_path)
        sheen = QPainterPath()
        sheen.moveTo(inner_rect.left() + 8, inner_rect.top() + 4)
        sheen.lineTo(inner_rect.left() + 24, inner_rect.top() + 4)
        sheen.lineTo(inner_rect.left() + 10, inner_rect.bottom() - 4)
        sheen.lineTo(inner_rect.left() + 2, inner_rect.bottom() - 4)
        sheen.closeSubpath()
        p.fillPath(sheen, QColor(255, 255, 255, 30))
        p.restore()

        # Central Large SOC Readout
        p.setFont(QFont("Segoe UI", 20, QFont.Bold))
        p.setPen(QColor("#FFFFFF") if norm_soc > 0.45 or theme.is_dark else QColor(theme.text_primary))
        p.drawText(QRectF(bx, by + bh * 0.28, bw, 32), Qt.AlignCenter, f"{int(round(self._displayed_soc))}%")

        # Status text below percentage
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        status_txt = f"⚡ CHARGING ({self.current:+.2f}A)" if self.current > 0.3 else f"DISCHARGING ({self.current:.2f}A)" if self.current < -0.3 else "IDLE / FLOAT"
        p.drawText(QRectF(bx, by + bh * 0.52, bw, 20), Qt.AlignCenter, status_txt)

        # Footer Metrics (Voltage and Remaining Ah)
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(footer_col)
        footer_text = f"{self.voltage:.2f} V   •   {self.remaining_capacity:.1f} / {self.design_capacity:.0f} Ah"
        p.drawText(QRectF(10, h - 30, w - 20, 20), Qt.AlignCenter, footer_text)


class BatteryDetailsDialog(QDialog):
    """Expanded BMS diagnostic window opened on battery click."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Battery Management System (BMS) • Diagnostics")
        self.setFixedSize(540, 420)
        theme = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {theme.bg_main}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        hdr = QLabel("🔋 Battery Bank Energy Diagnostics")
        hdr.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {theme.text_primary};")
        layout.addWidget(hdr)

        # Sparkline chart
        chart_card = QFrame()
        chart_card.setObjectName("cardFrame")
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(12, 12, 12, 12)

        plot = pg.PlotWidget()
        plot.showGrid(x=True, y=True, alpha=0.3)
        plot.setLabel("left", "Voltage (V)")
        plot.setLabel("bottom", "Recent Cycles")
        y = [12.2, 12.3, 12.4, 12.55, 12.6, 12.65, 12.7, 12.65]
        plot.plot(y, pen=pg.mkPen(color="#10B981", width=2.5))
        cl.addWidget(plot)
        layout.addWidget(chart_card)

        # Metrics rows
        info_frame = QFrame()
        info_frame.setStyleSheet(f"background-color: {theme.card_bg}; border: 1px solid {theme.card_border}; border-radius: 8px; padding: 10px;")
        il = QVBoxLayout(info_frame)
        il.addWidget(QLabel("• Cell Chemistry: LiFePO4 / Advanced Industrial Deep-Cycle Lead-Carbon"))
        il.addWidget(QLabel("• Nominal Rating: 100 Ah @ 12.8V DC (1.28 kWh capacity)"))
        il.addWidget(QLabel("• Internal Resistance: 12.4 mΩ • Estimated SOH: 98.5%"))
        il.addWidget(QLabel("• Overvoltage Cutoff: 14.6V • Low-Voltage Disconnect: 11.2V"))
        layout.addWidget(info_frame)

        close_btn = QPushButton("Close Diagnostics")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
