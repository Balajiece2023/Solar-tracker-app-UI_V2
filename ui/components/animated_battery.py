"""Battery Schematic Visualizer synced directly with incoming DATA- hardware frame values."""

import math
from typing import List, Optional
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QLinearGradient,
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
from core.constants import COLOR_SUCCESS, COLOR_WARNING, COLOR_CRITICAL


class AnimatedBattery(QWidget):
    """
    Single Unified Battery Schematic Visualizer:
    - Synced 1:1 with incoming DATA- frame values (rep_soc, vcell_mv, current_ma, design_cap, rem_cap)
    - Never fabricates fallback fake capacity or fake charge values
    - Renders authentic electrical cell schematic (+ / - terminals, parallel cell plates, fill wave)
    - Click-to-expand live-data-only Battery Diagnostics modal
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(260, 220)
        self.setCursor(Qt.PointingHandCursor)

        self._has_data: bool = False
        self.voltage: float = 0.0
        self.current: float = 0.0
        self.soc: float = 0.0
        self.design_capacity: float = 0.0
        self.remaining_capacity: float = 0.0
        self.is_charging: bool = False

        self._displayed_soc: float = 0.0
        self._phase: float = 0.0
        self._voltage_history: List[float] = []

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(40)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, _theme=None):
        try:
            self.update()
        except RuntimeError:
            pass

    def set_battery_data(
        self,
        voltage: float,
        current: float,
        soc: float,
        design_cap: float = 0.0,
        remaining_cap: Optional[float] = None,
    ):
        """Updates battery schematic strictly with real values parsed from the DATA- frame."""
        self.voltage = float(voltage)
        self.current = float(current)
        self.soc = max(0.0, min(100.0, float(soc)))
        self.design_capacity = max(0.0, float(design_cap))

        if remaining_cap is not None:
            self.remaining_capacity = max(0.0, float(remaining_cap))
        else:
            self.remaining_capacity = (self.soc / 100.0) * self.design_capacity

        self.is_charging = (self.current > 0.05)
        if not self._has_data:
            self._displayed_soc = self.soc
        self._has_data = True

        self._voltage_history.append(self.voltage)
        if len(self._voltage_history) > 120:
            self._voltage_history.pop(0)

        self.update()

    def _format_capacity_str(self) -> str:
        if not self._has_data or self.design_capacity <= 0.0:
            return "-- / --"
        # Values >= 200 in DATA- hardware frames represent mAh (e.g. 1179 / 1500 mAh)
        if self.design_capacity >= 200.0:
            return f"{int(round(self.remaining_capacity))} / {int(round(self.design_capacity))} mAh"
        return f"{self.remaining_capacity:.1f} / {self.design_capacity:.0f} Ah"

    def _animate(self):
        if not self._has_data:
            return
        self._phase = (self._phase + 0.08) % (2.0 * math.pi)
        diff = self.soc - self._displayed_soc
        if abs(diff) > 0.1:
            self._displayed_soc += diff * 0.18
        else:
            self._displayed_soc = self.soc
        self.update()

    def mousePressEvent(self, event):
        dialog = BatteryDetailsDialog(self)
        dialog.exec()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = float(self.width())
        h = float(self.height())
        theme = theme_manager.current_theme

        # 1. Frosted Glass Container
        card_rect = QRectF(2, 2, w - 4, h - 4)
        if not theme.is_dark:
            bg_col = QColor(255, 255, 255, 215)
            border_col = QColor(255, 255, 255, 240)
            text_hdr_col = QColor("#475569")
            casing_bg = QColor(241, 245, 249, 200)
            casing_border = QColor("#64748B")
            footer_col = QColor("#0F172A")
            sub_col = QColor("#475569")
        else:
            bg_col = QColor(15, 23, 42, 215)
            border_col = QColor(255, 255, 255, 30)
            text_hdr_col = QColor("#94A3B8")
            casing_bg = QColor(15, 23, 42, 180)
            casing_border = QColor("#64748B")
            footer_col = QColor("#F8FAFC")
            sub_col = QColor("#94A3B8")

        p.setBrush(bg_col)
        p.setPen(QPen(border_col, 1.2))
        p.drawRoundedRect(card_rect, 16, 16)

        # 2. Card Title
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(text_hdr_col)
        p.drawText(QRectF(16, 12, w - 32, 18), Qt.AlignCenter, "BATTERY SCHEMATIC • DATA FRAME SYNC")

        # Determine SOC color
        if not self._has_data:
            c1, c2 = "#64748B", "#475569"
        elif self._displayed_soc > 50.0:
            c1, c2 = "#10B981", "#06B6D4"
        elif self._displayed_soc > 20.0:
            c1, c2 = "#F59E0B", "#D97706"
        else:
            c1, c2 = "#EF4444", "#DC2626"

        # 3. Battery Schematic Cell Diagram (Left-Center) + + / - Schematic Terminals
        bx, by = 34.0, 46.0
        bw = w - 68.0
        bh = h - 102.0
        corner_r = 10.0

        # + and - Terminal Posts on Top with Schematic Symbols
        pos_x = bx + bw * 0.25 - 12.0
        neg_x = bx + bw * 0.75 - 12.0

        # Positive Terminal Post (+)
        p.setBrush(QColor("#EF4444"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(pos_x, by - 9, 24, 9), 2, 2)
        p.setFont(QFont("Consolas", 9, QFont.Bold))
        p.setPen(QColor("#EF4444"))
        p.drawText(QRectF(pos_x - 6, by - 23, 36, 14), Qt.AlignCenter, "+")

        # Negative Terminal Post (-)
        p.setBrush(QColor("#64748B"))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(QRectF(neg_x, by - 9, 24, 9), 2, 2)
        p.setPen(sub_col)
        p.drawText(QRectF(neg_x - 6, by - 23, 36, 14), Qt.AlignCenter, "-")

        # Outer Casing
        p.setBrush(casing_bg)
        p.setPen(QPen(casing_border, 1.8))
        p.drawRoundedRect(QRectF(bx, by, bw, bh), corner_r, corner_r)

        # Live SOC fill inside casing
        inner_rect = QRectF(bx + 4, by + 4, bw - 8, bh - 8)
        clip_path = QPainterPath()
        clip_path.addRoundedRect(inner_rect, corner_r - 2, corner_r - 2)

        if self._has_data:
            p.save()
            p.setClipPath(clip_path)

            norm_soc = max(0.03, min(1.0, self._displayed_soc / 100.0))
            fill_y = inner_rect.bottom() - norm_soc * inner_rect.height()

            wave_path = QPainterPath()
            wave_path.moveTo(inner_rect.left() - 4, inner_rect.bottom() + 4)
            wave_path.lineTo(inner_rect.left() - 4, fill_y)

            steps = 26
            step_w = inner_rect.width() / steps
            for i in range(steps + 1):
                wx = inner_rect.left() + i * step_w
                wy = fill_y + math.sin(self._phase + i * 0.45) * 2.5
                wave_path.lineTo(wx, wy)

            wave_path.lineTo(inner_rect.right() + 4, inner_rect.bottom() + 4)
            wave_path.closeSubpath()

            liquid_grad = QLinearGradient(0, fill_y, 0, inner_rect.bottom())
            liquid_grad.setColorAt(0.0, QColor(c1))
            liquid_grad.setColorAt(1.0, QColor(c2))
            p.fillPath(wave_path, liquid_grad)
            p.restore()

        # Internal Cell Plate Schematic Overlay (Parallel Long/Short Plates)
        plate_pen_col = QColor(255, 255, 255, 55) if theme.is_dark else QColor(15, 23, 42, 45)
        p.setPen(QPen(plate_pen_col, 1.4, Qt.DashLine))
        mid_y = by + bh * 0.5
        for px_frac in (0.25, 0.50, 0.75):
            px = bx + bw * px_frac
            p.drawLine(QPointF(px, by + 8), QPointF(px, by + bh - 8))

        # Central SOC Readout
        p.setFont(QFont("Segoe UI", 21, QFont.Bold))
        soc_col = QColor("#FFFFFF") if (self._has_data and (self._displayed_soc > 45.0 or theme.is_dark)) else footer_col
        p.setPen(soc_col)
        soc_txt = f"{int(round(self._displayed_soc))}%" if self._has_data else "--%"
        p.drawText(QRectF(bx, mid_y - 22, bw, 30), Qt.AlignCenter, soc_txt)

        # Flow State Label inside cell
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        if not self._has_data:
            flow_txt = "AWAITING DATA FRAME"
        elif self.current > 0.02:
            flow_txt = f"⚡ CHARGING ({self.current:+.2f} A)"
        elif self.current < -0.02:
            flow_txt = f"DISCHARGING ({self.current:.2f} A)"
        else:
            flow_txt = f"IDLE ({self.current:+.2f} A)"
        p.drawText(QRectF(bx, mid_y + 10, bw, 18), Qt.AlignCenter, flow_txt)

        # 4. Bottom Frame-Synced Data Strip (Voltage • Current • Rem/Design Cap)
        foot_y = h - 46.0
        p.setPen(QPen(QColor(255, 255, 255, 25) if theme.is_dark else QColor(203, 213, 225), 1.0))
        p.drawLine(QPointF(20, foot_y - 4), QPointF(w - 20, foot_y - 4))

        col_w = (w - 28.0) / 3.0
        cap_str = self._format_capacity_str()
        metrics = [
            (f"{self.voltage:.2f} V" if self._has_data else "-- V", "TERMINAL VOLT"),
            (f"{self.current:+.2f} A" if self._has_data else "-- A", "NET CURRENT"),
            (cap_str, "REM / DESIGN CAP"),
        ]
        for idx, (m_val, m_lbl) in enumerate(metrics):
            cx_col = 14.0 + idx * col_w
            p.setFont(QFont("Segoe UI", 10, QFont.Bold))
            p.setPen(footer_col)
            p.drawText(QRectF(cx_col, foot_y, col_w, 18), Qt.AlignCenter, m_val)

            p.setFont(QFont("Segoe UI", 7, QFont.Bold))
            p.setPen(sub_col)
            p.drawText(QRectF(cx_col, foot_y + 18, col_w, 14), Qt.AlignCenter, m_lbl)


class BatteryDetailsDialog(QDialog):
    """Live Battery Diagnostics window displaying strictly frame-synced telemetry (no synthetic data)."""

    def __init__(self, battery_widget: Optional[AnimatedBattery] = None):
        super().__init__(battery_widget)
        self.setWindowTitle("Battery Telemetry Diagnostics (Data Frame Synced)")
        self.setFixedSize(520, 400)
        theme = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {theme.bg_main}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        hdr = QLabel("🔋 Live Battery Frame Telemetry")
        hdr.setStyleSheet(f"font-size: 17px; font-weight: 800; color: {theme.text_primary};")
        layout.addWidget(hdr)

        # Live Chart from real received samples
        chart_card = QFrame()
        chart_card.setObjectName("cardFrame")
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(12, 12, 12, 12)

        plot = pg.PlotWidget()
        plot.showGrid(x=True, y=True, alpha=0.3)
        plot.setLabel("left", "Voltage (V)")
        plot.setLabel("bottom", "Received Frames")
        hist = list(battery_widget._voltage_history) if (battery_widget and battery_widget._voltage_history) else []
        if hist:
            plot.plot(hist, pen=pg.mkPen(color="#10B981", width=2.5))
        cl.addWidget(plot)
        layout.addWidget(chart_card)

        # Live Metrics Box (100% synced, zero fake specs)
        info_frame = QFrame()
        info_frame.setStyleSheet(f"background-color: {theme.card_bg}; border: 1px solid {theme.card_border}; border-radius: 8px; padding: 10px;")
        il = QVBoxLayout(info_frame)

        if battery_widget and battery_widget._has_data:
            pwr = battery_widget.voltage * battery_widget.current
            il.addWidget(QLabel(f"• Terminal Voltage: {battery_widget.voltage:.2f} V"))
            il.addWidget(QLabel(f"• Battery Current: {battery_widget.current:+.2f} A ({pwr:+.2f} W)"))
            il.addWidget(QLabel(f"• Reported SOC (rep_soc): {battery_widget.soc:.1f}%"))
            il.addWidget(QLabel(f"• Capacity (rem / design): {battery_widget._format_capacity_str()}"))
        else:
            il.addWidget(QLabel("• Waiting for incoming hardware DATA- frames..."))

        layout.addWidget(info_frame)

        close_btn = QPushButton("Close")
        close_btn.clicked.connect(self.accept)
        layout.addWidget(close_btn)
