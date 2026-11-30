"""Custom animated Solar Panel illustration and slewing drive visualizer."""

import math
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
from PySide6.QtWidgets import QWidget
from core.constants import (
    COLOR_PRIMARY_BLUE,
    COLOR_SECONDARY_BLUE,
    COLOR_CYAN,
    COLOR_NAVY,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_CARD_BORDER,
)


class SolarPanelVisualizer(QWidget):
    """
    Renders an animated single-axis solar tracking station:
    - Rotating PV array with cell grid lines and glass reflection
    - Drive pedestal, torque tube, and pivot bearing
    - Angular protractor arc (-60° to +60°) with tick marks
    - Target angle indicator line (dashed cyan)
    - Traversing celestial Sun visualization
    - Movement direction indicators (animated chevrons)
    - Live numeric readouts
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(420, 280)

        self._current_angle: float = 0.0
        self._target_angle: float = 0.0
        self._displayed_angle: float = 0.0
        self._motor_state: str = "IDLE"
        self._operating_mode: str = "AUTO_TRACKING"
        self._sun_elevation: float = 45.0  # degrees

        # Animation ticker for smooth rotation interpolation and pulse effects
        self._anim_timer = QTimer(self)
        self._anim_timer.timeout.connect(self._on_animation_frame)
        self._anim_timer.start(30)  # ~33 FPS
        self._pulse_tick: float = 0.0

    def set_tracker_data(self, current_angle: float, target_angle: float, motor_state: str, mode: str):
        self._current_angle = current_angle
        self._target_angle = target_angle
        self._motor_state = motor_state
        self._operating_mode = mode

        # Compute approximate sun elevation from target angle
        norm = 1.0 - (abs(target_angle) / 65.0)
        self._sun_elevation = max(10.0, norm * 80.0)

    def _on_animation_frame(self):
        self._pulse_tick += 0.05
        # Smoothly interpolate displayed angle towards current_angle
        diff = self._current_angle - self._displayed_angle
        if abs(diff) > 0.05:
            self._displayed_angle += diff * 0.15
            self.update()
        else:
            if "MOVING" in self._motor_state or abs(diff) > 0.01:
                self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        w = self.width()
        h = self.height()

        # Center pivot of the solar tracker
        cx = w / 2.0
        cy = h * 0.65
        radius = min(w * 0.42, h * 0.48)

        # 1. Sky & Ground Horizon Background
        self._draw_background(painter, w, h, cy)

        # 2. Celestial Sun and Irradiance Rays
        self._draw_sun(painter, cx, cy, radius)

        # 3. Protractor Angle Gauge Arc & Ticks
        self._draw_protractor(painter, cx, cy, radius)

        # 4. Target Angle Guide (Dashed Line)
        self._draw_target_guide(painter, cx, cy, radius)

        # 5. Tracker Pedestal and Foundation
        self._draw_pedestal(painter, cx, cy)

        # 6. Rotating Solar Panel Array
        self._draw_rotating_panel(painter, cx, cy, radius * 0.85)

        # 7. Directional Movement & Status Overlays
        self._draw_hud_overlays(painter, w, h)

    def _draw_background(self, p: QPainter, w: float, h: float, cy: float):
        # Subtle sky gradient
        sky_grad = QLinearGradient(0, 0, 0, cy)
        sky_grad.setColorAt(0.0, QColor("#F0F6FF"))
        sky_grad.setColorAt(1.0, QColor("#FFFFFF"))
        p.fillRect(QRectF(0, 0, w, cy), sky_grad)

        # Ground line and foundation base
        ground_grad = QLinearGradient(0, cy, 0, h)
        ground_grad.setColorAt(0.0, QColor("#F8FAFC"))
        ground_grad.setColorAt(1.0, QColor("#EDF2F7"))
        p.fillRect(QRectF(0, cy, w, h - cy), ground_grad)

        # Subtle terrain divider line
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 1.5))
        p.drawLine(QPointF(0, cy), QPointF(w, cy))

    def _draw_sun(self, p: QPainter, cx: float, cy: float, radius: float):
        # Map target angle to sun position on celestial semi-circle
        # Angle -60 -> Sun on left (East), +60 -> Sun on right (West)
        sun_ang_deg = 90.0 - (self._target_angle * 0.9)
        sun_rad = math.radians(sun_ang_deg)
        dist = radius * 1.05

        sx = cx - dist * math.cos(sun_rad)
        sy = cy - dist * math.sin(sun_rad)

        p.save()
        # Sun outer corona glow
        corona = QRadialGradient(sx, sy, 28)
        corona.setColorAt(0.0, QColor(245, 158, 11, 160))
        corona.setColorAt(0.5, QColor(253, 230, 138, 80))
        corona.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(corona)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(sx, sy), 26, 26)

        # Sun solid core
        sun_core = QRadialGradient(sx, sy, 10)
        sun_core.setColorAt(0.0, QColor("#FDE047"))
        sun_core.setColorAt(1.0, QColor("#F59E0B"))
        p.setBrush(sun_core)
        p.drawEllipse(QPointF(sx, sy), 10, 10)
        p.restore()

    def _draw_protractor(self, p: QPainter, cx: float, cy: float, radius: float):
        p.save()
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)

        # Draw protractor arc (-65 to +65)
        pen = QPen(QColor("#CBD5E1"), 1.5, Qt.DashLine)
        p.setPen(pen)
        # Qt angles in 1/16th of a degree. 90 is top. 90-65 to 90+65
        p.drawArc(arc_rect, int((90 - 65) * 16), int(130 * 16))

        # Draw graduation tick marks
        font = QFont("Segoe UI", 8, QFont.Bold)
        p.setFont(font)
        p.setPen(QColor(COLOR_SECONDARY_TEXT))

        ticks = [-60, -45, -30, -15, 0, 15, 30, 45, 60]
        for deg in ticks:
            rad = math.radians(90.0 - deg)
            r1 = radius - 6
            r2 = radius + 6
            p1 = QPointF(cx - r1 * math.cos(rad), cy - r1 * math.sin(rad))
            p2 = QPointF(cx - r2 * math.cos(rad), cy - r2 * math.sin(rad))

            p.setPen(QPen(QColor("#94A3B8"), 1.5 if deg % 30 == 0 else 1.0))
            p.drawLine(p1, p2)

            # Degree labels
            if deg in (-60, -30, 0, 30, 60):
                r_txt = radius + 18
                pt_txt = QPointF(cx - r_txt * math.cos(rad) - 10, cy - r_txt * math.sin(rad) + 4)
                lbl = f"{deg}°" if deg != 0 else "0°"
                p.drawText(QRectF(pt_txt.x(), pt_txt.y() - 10, 24, 16), Qt.AlignCenter, lbl)

        # East / West markers
        p.setPen(QPen(QColor(COLOR_PRIMARY_BLUE), 1.0))
        p.drawText(QRectF(cx - radius - 35, cy - 10, 30, 20), Qt.AlignRight, "EAST")
        p.drawText(QRectF(cx + radius + 8, cy - 10, 32, 20), Qt.AlignLeft, "WEST")
        p.restore()

    def _draw_target_guide(self, p: QPainter, cx: float, cy: float, radius: float):
        p.save()
        tgt_rad = math.radians(90.0 - self._target_angle)
        tgt_x = cx - radius * math.cos(tgt_rad)
        tgt_y = cy - radius * math.sin(tgt_rad)

        pen = QPen(QColor(COLOR_CYAN), 1.8, Qt.DashLine)
        p.setPen(pen)
        p.drawLine(QPointF(cx, cy), QPointF(tgt_x, tgt_y))

        # Target marker bead
        p.setBrush(QColor(COLOR_CYAN))
        p.setPen(QPen(Qt.white, 1.5))
        p.drawEllipse(QPointF(tgt_x, tgt_y), 4.5, 4.5)
        p.restore()

    def _draw_pedestal(self, p: QPainter, cx: float, cy: float):
        p.save()
        # Heavy industrial concrete footing
        p.setBrush(QColor("#CBD5E1"))
        p.setPen(QPen(QColor("#94A3B8"), 1.5))
        p.drawRoundedRect(QRectF(cx - 30, cy + 30, 60, 16), 4, 4)

        # Dual support steel stanchion
        stanchion = QPainterPath()
        stanchion.moveTo(cx - 18, cy + 30)
        stanchion.lineTo(cx - 8, cy)
        stanchion.lineTo(cx + 8, cy)
        stanchion.lineTo(cx + 18, cy + 30)
        stanchion.closeSubpath()

        pedestal_grad = QLinearGradient(cx - 18, cy, cx + 18, cy)
        pedestal_grad.setColorAt(0.0, QColor("#64748B"))
        pedestal_grad.setColorAt(0.5, QColor("#94A3B8"))
        pedestal_grad.setColorAt(1.0, QColor("#475569"))
        p.fillPath(stanchion, pedestal_grad)

        # Slew drive motor housing
        p.setBrush(QColor(COLOR_NAVY))
        p.setPen(QPen(QColor(COLOR_PRIMARY_BLUE), 1.5))
        p.drawRoundedRect(QRectF(cx - 14, cy - 10, 28, 20), 5, 5)

        # Center bearing spindle
        p.setBrush(QColor("#F8FAFC"))
        p.setPen(QPen(QColor(COLOR_PRIMARY_BLUE), 2.0))
        p.drawEllipse(QPointF(cx, cy), 6, 6)
        p.restore()

    def _draw_rotating_panel(self, p: QPainter, cx: float, cy: float, length: float):
        p.save()
        p.translate(cx, cy)
        # Rotate by current tracking angle (positive = West/clockwise, negative = East/counter-clockwise)
        p.rotate(self._displayed_angle)

        half_len = length * 0.95
        panel_thick = 14.0

        # Panel Backing Frame / Aluminum extrusion
        frame_rect = QRectF(-half_len, -panel_thick / 2.0, half_len * 2, panel_thick)
        frame_grad = QLinearGradient(-half_len, 0, half_len, 0)
        frame_grad.setColorAt(0.0, QColor("#334155"))
        frame_grad.setColorAt(0.5, QColor("#64748B"))
        frame_grad.setColorAt(1.0, QColor("#1E293B"))
        p.setBrush(frame_grad)
        p.setPen(QPen(QColor("#0F172A"), 1.5))
        p.drawRoundedRect(frame_rect, 3, 3)

        # Photovoltaic Silicon Wafer Array (Deep Blue Cells)
        pv_rect = QRectF(-half_len + 3, -panel_thick / 2.0 + 2, (half_len * 2) - 6, panel_thick - 4)
        pv_grad = QLinearGradient(0, -panel_thick / 2.0, 0, panel_thick / 2.0)
        pv_grad.setColorAt(0.0, QColor("#1D4ED8"))
        pv_grad.setColorAt(0.5, QColor("#1E40AF"))
        pv_grad.setColorAt(1.0, QColor("#172554"))
        p.setBrush(pv_grad)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(pv_rect, 2, 2)

        # Cell separator busbars (metallic silver grid lines)
        p.setPen(QPen(QColor(255, 255, 255, 80), 1.0))
        num_cells = 12
        cell_step = pv_rect.width() / num_cells
        for i in range(1, num_cells):
            lx = pv_rect.left() + i * cell_step
            p.drawLine(QPointF(lx, pv_rect.top()), QPointF(lx, pv_rect.bottom()))

        # Glass antireflective sheen reflection
        glass_sheen = QPainterPath()
        glass_sheen.moveTo(pv_rect.left() + 10, pv_rect.top())
        glass_sheen.lineTo(pv_rect.left() + 45, pv_rect.top())
        glass_sheen.lineTo(pv_rect.left() + 25, pv_rect.bottom())
        glass_sheen.lineTo(pv_rect.left() + 5, pv_rect.bottom())
        glass_sheen.closeSubpath()
        p.fillPath(glass_sheen, QColor(255, 255, 255, 45))

        # Torque tube mounting brackets
        p.setBrush(QColor("#0F172A"))
        p.drawRect(QRectF(-6, -8, 12, 16))

        # Normal vector arrow showing panel facing direction
        norm_len = 38.0
        p.setPen(QPen(QColor(COLOR_PRIMARY_BLUE), 2.0))
        p.drawLine(QPointF(0, 0), QPointF(0, -norm_len))
        # Arrowhead
        arrow = QPainterPath()
        arrow.moveTo(0, -norm_len - 6)
        arrow.lineTo(-4, -norm_len + 1)
        arrow.lineTo(4, -norm_len + 1)
        arrow.closeSubpath()
        p.setBrush(QColor(COLOR_PRIMARY_BLUE))
        p.fillPath(arrow, QColor(COLOR_PRIMARY_BLUE))

        p.restore()

    def _draw_hud_overlays(self, p: QPainter, w: float, h: float):
        p.save()

        # Top Left: Large Angle Readout & Target Info
        card_rect = QRectF(14, 14, 150, 56)
        p.setBrush(QColor(255, 255, 255, 230))
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 1.0))
        p.drawRoundedRect(card_rect, 8, 8)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(COLOR_SECONDARY_TEXT))
        p.drawText(QPointF(24, 30), "CURRENT ANGLE")

        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.setPen(QColor(COLOR_PRIMARY_BLUE))
        p.drawText(QPointF(24, 55), f"{self._displayed_angle:+.1f}°")

        p.setFont(QFont("Segoe UI", 9))
        p.setPen(QColor(COLOR_SECONDARY_TEXT))
        p.drawText(QPointF(92, 54), f"Tgt: {self._target_angle:+.1f}°")

        # Top Right: Operating Mode & Motor State Pill
        mode_rect = QRectF(w - 180, 14, 166, 56)
        p.setBrush(QColor(255, 255, 255, 230))
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 1.0))
        p.drawRoundedRect(mode_rect, 8, 8)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(COLOR_SECONDARY_TEXT))
        p.drawText(QPointF(w - 170, 30), "TRACKER STATE")

        # Dynamic motion status
        is_moving = "MOVING" in self._motor_state
        state_color = QColor(COLOR_SUCCESS if not is_moving else COLOR_CYAN)
        p.setPen(state_color)
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))

        state_text = self._motor_state.replace("_", " ")
        if is_moving:
            # Animated arrow cue
            chevron = ">>" if "WEST" in self._motor_state else "<<"
            state_text = f"{chevron} {state_text}"

        p.drawText(QPointF(w - 170, 53), state_text)

        p.restore()
