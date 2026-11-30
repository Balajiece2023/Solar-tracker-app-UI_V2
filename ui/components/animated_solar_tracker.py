"""Cinematic Immersive Solar Tracker Hero canvas with dynamic atmospheric environment."""

import math
import random
from typing import List, Tuple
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
from scenario_engine.scenario_state import ScenarioCompositeState, ScenarioType, AtmosphereStyle
from scenario_engine.scenario_manager import scenario_manager
from ui.themes.theme_manager import theme_manager


class AnimatedSolarTracker(QWidget):
    """
    Main Hero Component:
    Living Solar Environment reacting to incoming weather and tracker telemetry.
    Features:
    - Scenario-driven dynamic sky & horizon gradients
    - Animated drifting clouds & stars
    - Airflow particle streamers for high-wind scenarios
    - Rainfall streaks for precipitation scenarios
    - High-fidelity rotating photovoltaic tracker assembly
    - Energy harvest flow particle streams to storage
    - Angular dial (-60° to +60°) with target alignment indicator
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(600, 380)

        # Telemetry state
        self._current_angle: float = 0.0
        self._target_angle: float = 0.0
        self._displayed_angle: float = 0.0
        self._motor_state: str = "IDLE"
        self._pv_power: float = 0.0
        self._tracking_error: float = 0.0

        # Scenario environment
        self._scenario_state: ScenarioCompositeState = scenario_manager.current_state

        # Particle systems
        self._tick: float = 0.0
        self._clouds: List[List[float]] = [
            [random.uniform(0, 800), random.uniform(30, 110), random.uniform(80, 150), random.uniform(0.3, 0.8)]
            for _ in range(6)
        ]
        self._stars: List[Tuple[float, float, float]] = [
            (random.uniform(0, 1000), random.uniform(0, 250), random.uniform(1.0, 2.5))
            for _ in range(35)
        ]
        self._wind_particles: List[List[float]] = [
            [random.uniform(0, 800), random.uniform(50, 300), random.uniform(3.0, 7.0), random.uniform(20, 50)]
            for _ in range(18)
        ]
        self._rain_particles: List[List[float]] = [
            [random.uniform(0, 800), random.uniform(0, 350), random.uniform(8.0, 14.0)]
            for _ in range(30)
        ]
        self._energy_particles: List[List[float]] = [
            [random.uniform(-40, 40), random.uniform(0, 80), random.random()]
            for _ in range(12)
        ]

        # Animation timer (~33 FPS)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate_frame)
        self._timer.start(30)

        scenario_manager.scenario_changed.connect(self._on_scenario_changed)
        theme_manager.theme_changed.connect(lambda _: self.update())

    def set_tracker_data(self, current_angle: float, target_angle: float, motor_state: str, pv_power: float):
        self._current_angle = current_angle
        self._target_angle = target_angle
        self._motor_state = motor_state
        self._pv_power = pv_power
        self._tracking_error = abs(target_angle - current_angle)

    def _on_scenario_changed(self, state: ScenarioCompositeState):
        self._scenario_state = state
        self.update()

    def _animate_frame(self):
        self._tick += 0.04
        atmo = self._scenario_state.atmosphere

        # Smooth angle settling interpolation
        diff = self._current_angle - self._displayed_angle
        if abs(diff) > 0.02:
            self._displayed_angle += diff * 0.12
        else:
            self._displayed_angle = self._current_angle

        # Cloud movement
        w = max(600, self.width())
        cloud_speed = atmo.clouds_speed
        for c in self._clouds:
            c[0] += c[3] * cloud_speed
            if c[0] > w + 160:
                c[0] = -160

        # Wind particle drift
        if atmo.wind_particles_active:
            for wp in self._wind_particles:
                wp[0] += wp[2] * atmo.wind_speed_factor
                if wp[0] > w + 50:
                    wp[0] = -50
                    wp[1] = random.uniform(40, self.height() * 0.7)

        # Rain particle fall
        if atmo.rain_active:
            for rp in self._rain_particles:
                rp[1] += rp[2]
                rp[0] += 1.5  # wind slant
                if rp[1] > self.height() * 0.75:
                    rp[1] = -10
                    rp[0] = random.uniform(0, w)

        # Energy flow particles
        if atmo.energy_flow_active or self._pv_power > 20.0:
            for ep in self._energy_particles:
                ep[2] += 0.04
                if ep[2] >= 1.0:
                    ep[0] = random.uniform(-40, 40)
                    ep[1] = 0.0
                    ep[2] = 0.0
                else:
                    ep[1] += 2.5

        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        w = float(self.width())
        h = float(self.height())
        cx = w / 2.0
        cy = h * 0.68
        radius = min(w * 0.38, h * 0.44)

        atmo = self._scenario_state.atmosphere

        # 1. Atmospheric Sky & Ground Horizon
        self._draw_atmosphere(p, w, h, cy, atmo)

        # 2. Celestial Elements (Sun, Moon, Stars, Clouds)
        if atmo.stars_visible:
            self._draw_stars(p, w, cy)

        if atmo.sun_visible:
            self._draw_sun(p, cx, cy, radius, atmo)

        if atmo.clouds_visible and not atmo.stars_visible:
            self._draw_clouds(p, cy)

        # 3. Weather Particles (Wind streams, Rain drops, Heat waves)
        if atmo.wind_particles_active:
            self._draw_wind_particles(p)

        if atmo.rain_active:
            self._draw_rain_particles(p)

        if atmo.heat_waves_active:
            self._draw_heat_waves(p, cx, cy, radius)

        # 4. Protractor Angle Gauge Arc & Ticks
        self._draw_protractor_arc(p, cx, cy, radius)

        # 5. Target Angle Guide
        self._draw_target_marker(p, cx, cy, radius)

        # 6. Foundation Pedestal & Slew Drive Housing
        self._draw_pedestal_and_drive(p, cx, cy)

        # 7. Energy Harvest Particle Stream
        if atmo.energy_flow_active or self._pv_power > 20.0:
            self._draw_energy_stream(p, cx, cy)

        # 8. Rotating Photovoltaic Panel Array
        self._draw_solar_panel(p, cx, cy, radius * 0.88, atmo)

        # 9. Scenario HUD Overlay Pill & Status
        self._draw_hud_badges(p, w, h, atmo)

    def _draw_atmosphere(self, p: QPainter, w: float, h: float, cy: float, atmo: AtmosphereStyle):
        # Sky gradient
        sky = QLinearGradient(0, 0, 0, cy)
        sky.setColorAt(0.0, QColor(atmo.sky_gradient_top))
        sky.setColorAt(1.0, QColor(atmo.sky_gradient_bottom))
        p.fillRect(QRectF(0, 0, w, cy), sky)

        # Ground terrain
        ground = QLinearGradient(0, cy, 0, h)
        ground.setColorAt(0.0, QColor(atmo.ground_color))
        ground.setColorAt(1.0, QColor(atmo.ground_color).darker(110))
        p.fillRect(QRectF(0, cy, w, h - cy), ground)

        # Horizon subtle boundary
        p.setPen(QPen(QColor(0, 0, 0, 25), 1.5))
        p.drawLine(QPointF(0, cy), QPointF(w, cy))

    def _draw_stars(self, p: QPainter, w: float, cy: float):
        p.save()
        for sx, sy, sr in self._stars:
            if sy < cy - 10:
                alpha = int(140 + 90 * math.sin(self._tick * 2.0 + sx))
                col = QColor(255, 255, 255, alpha)
                p.setBrush(col)
                p.setPen(Qt.NoPen)
                p.drawEllipse(QPointF(sx % w, sy), sr, sr)
        # Crescent Moon
        mx, my = w * 0.82, cy * 0.35
        p.setBrush(QColor("#FEF08A"))
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(mx, my), 20, 20)
        p.setBrush(QColor(self._scenario_state.atmosphere.sky_gradient_top))
        p.drawEllipse(QPointF(mx - 8, my - 4), 18, 18)
        p.restore()

    def _draw_sun(self, p: QPainter, cx: float, cy: float, radius: float, atmo: AtmosphereStyle):
        # Map target angle to sun angle in celestial dome
        sun_ang = 90.0 - (self._target_angle * 0.85)
        rad = math.radians(sun_ang)
        dist = radius * 1.08

        sx = cx - dist * math.cos(rad)
        sy = cy - dist * math.sin(rad)

        p.save()
        # Sun corona glow
        corona_r = 38.0 * atmo.sun_intensity
        corona = QRadialGradient(sx, sy, corona_r)
        glow_color = QColor(atmo.sun_glow)
        corona.setColorAt(0.0, QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 180))
        corona.setColorAt(0.5, QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 60))
        corona.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(corona)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(sx, sy), corona_r, corona_r)

        # Core
        core = QRadialGradient(sx - 3, sy - 3, 14)
        core.setColorAt(0.0, QColor("#FFFFFF"))
        core.setColorAt(0.4, QColor("#FEF08A"))
        core.setColorAt(1.0, glow_color)
        p.setBrush(core)
        p.drawEllipse(QPointF(sx, sy), 14, 14)

        # Rays of sunlight illuminating the panel
        if atmo.sun_intensity > 0.8:
            ray_pen = QPen(QColor(glow_color.red(), glow_color.green(), glow_color.blue(), 40), 2.0, Qt.DashLine)
            p.setPen(ray_pen)
            p.drawLine(QPointF(sx, sy), QPointF(cx, cy - 10))
        p.restore()

    def _draw_clouds(self, p: QPainter, cy: float):
        p.save()
        p.setPen(Qt.NoPen)
        for cx_val, cy_val, cw, _ in self._clouds:
            if cy_val < cy - 20:
                cloud_col = QColor(255, 255, 255, 75)
                p.setBrush(cloud_col)
                p.drawRoundedRect(QRectF(cx_val, cy_val, cw, 22), 11, 11)
                p.drawEllipse(QPointF(cx_val + cw * 0.35, cy_val - 8), 18, 18)
                p.drawEllipse(QPointF(cx_val + cw * 0.65, cy_val - 12), 22, 22)
        p.restore()

    def _draw_wind_particles(self, p: QPainter):
        p.save()
        p.setPen(QPen(QColor(255, 255, 255, 120), 1.5, Qt.SolidLine, Qt.RoundCap))
        for x, y, speed, length in self._wind_particles:
            p.drawLine(QPointF(x, y), QPointF(x + length, y + math.sin(x * 0.05 + self._tick) * 3))
        p.restore()

    def _draw_rain_particles(self, p: QPainter):
        p.save()
        p.setPen(QPen(QColor(56, 189, 248, 160), 1.8, Qt.SolidLine, Qt.RoundCap))
        for x, y, speed in self._rain_particles:
            p.drawLine(QPointF(x, y), QPointF(x - 3, y + 10))
        p.restore()

    def _draw_heat_waves(self, p: QPainter, cx: float, cy: float, radius: float):
        p.save()
        p.setPen(QPen(QColor(249, 115, 22, 80), 1.5))
        for i in range(5):
            wx = cx - 80 + i * 40
            wy = cy - 20 - (self._tick * 20 + i * 15) % 80
            path = QPainterPath()
            path.moveTo(wx, wy)
            path.cubicTo(wx + 6, wy - 10, wx - 6, wy - 20, wx, wy - 30)
            p.drawPath(path)
        p.restore()

    def _draw_protractor_arc(self, p: QPainter, cx: float, cy: float, radius: float):
        p.save()
        arc_rect = QRectF(cx - radius, cy - radius, radius * 2, radius * 2)

        p.setPen(QPen(QColor(148, 163, 184, 110), 1.5, Qt.DashLine))
        p.drawArc(arc_rect, int((90 - 62) * 16), int(124 * 16))

        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        for deg in [-60, -45, -30, -15, 0, 15, 30, 45, 60]:
            rad = math.radians(90.0 - deg)
            r1 = radius - 5
            r2 = radius + 6
            p1 = QPointF(cx - r1 * math.cos(rad), cy - r1 * math.sin(rad))
            p2 = QPointF(cx - r2 * math.cos(rad), cy - r2 * math.sin(rad))
            p.setPen(QPen(QColor("#64748B"), 1.2))
            p.drawLine(p1, p2)

            if deg in (-60, -30, 0, 30, 60):
                r_txt = radius + 18
                tx = cx - r_txt * math.cos(rad)
                ty = cy - r_txt * math.sin(rad)
                p.setPen(QColor("#475569"))
                p.drawText(QRectF(tx - 15, ty - 8, 30, 16), Qt.AlignCenter, f"{deg}°")

        # Compass East / West markers
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor("#0284C7"))
        p.drawText(QRectF(cx - radius - 45, cy - 10, 40, 20), Qt.AlignRight, "EAST")
        p.drawText(QRectF(cx + radius + 8, cy - 10, 40, 20), Qt.AlignLeft, "WEST")
        p.restore()

    def _draw_target_marker(self, p: QPainter, cx: float, cy: float, radius: float):
        p.save()
        tgt_rad = math.radians(90.0 - self._target_angle)
        tgt_x = cx - radius * math.cos(tgt_rad)
        tgt_y = cy - radius * math.sin(tgt_rad)

        # Target setpoint dashed guideline
        p.setPen(QPen(QColor("#06B6D4"), 2.0, Qt.DashLine))
        p.drawLine(QPointF(cx, cy), QPointF(tgt_x, tgt_y))

        # Target bead
        p.setBrush(QColor("#06B6D4"))
        p.setPen(QPen(Qt.white, 1.8))
        p.drawEllipse(QPointF(tgt_x, tgt_y), 5, 5)
        p.restore()

    def _draw_pedestal_and_drive(self, p: QPainter, cx: float, cy: float):
        p.save()
        # Concrete ground footer
        p.setBrush(QColor("#CBD5E1"))
        p.setPen(QPen(QColor("#94A3B8"), 1.5))
        p.drawRoundedRect(QRectF(cx - 36, cy + 34, 72, 16), 4, 4)

        # Dual structural steel A-frame stanchion
        stanchion = QPainterPath()
        stanchion.moveTo(cx - 24, cy + 34)
        stanchion.lineTo(cx - 10, cy)
        stanchion.lineTo(cx + 10, cy)
        stanchion.lineTo(cx + 24, cy + 34)
        stanchion.closeSubpath()

        stanch_grad = QLinearGradient(cx - 24, cy, cx + 24, cy)
        stanch_grad.setColorAt(0.0, QColor("#475569"))
        stanch_grad.setColorAt(0.5, QColor("#94A3B8"))
        stanch_grad.setColorAt(1.0, QColor("#334155"))
        p.fillPath(stanchion, stanch_grad)

        # Slewing drive motor enclosure
        p.setBrush(QColor("#0F172A"))
        p.setPen(QPen(QColor(self._scenario_state.atmosphere.accent_glow), 1.8))
        p.drawRoundedRect(QRectF(cx - 16, cy - 12, 32, 24), 6, 6)

        # Center metallic spindle bearing
        p.setBrush(QColor("#F8FAFC"))
        p.setPen(QPen(QColor("#0F172A"), 2.0))
        p.drawEllipse(QPointF(cx, cy), 7, 7)
        p.restore()

    def _draw_energy_stream(self, p: QPainter, cx: float, cy: float):
        p.save()
        # Energy particle pulse falling from slew hub toward battery
        for px, py, life in self._energy_particles:
            col = QColor(16, 185, 129, int(220 * (1.0 - life)))
            p.setBrush(col)
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(cx + px * 0.4, cy + 14 + py * 0.4), 2.5, 2.5)
        p.restore()

    def _draw_solar_panel(self, p: QPainter, cx: float, cy: float, length: float, atmo: AtmosphereStyle):
        p.save()
        p.translate(cx, cy)
        # Rotate by current tracking angle
        p.rotate(self._displayed_angle)

        half_len = length * 0.95
        thickness = 15.0

        # Aluminum extrusion structural chassis
        chassis_rect = QRectF(-half_len, -thickness / 2.0, half_len * 2, thickness)
        chassis_grad = QLinearGradient(-half_len, 0, half_len, 0)
        chassis_grad.setColorAt(0.0, QColor("#1E293B"))
        chassis_grad.setColorAt(0.5, QColor("#475569"))
        chassis_grad.setColorAt(1.0, QColor("#0F172A"))
        p.setBrush(chassis_grad)
        p.setPen(QPen(QColor("#0F172A"), 1.5))
        p.drawRoundedRect(chassis_rect, 4, 4)

        # High-efficiency Monocrystalline Silicon Photovoltaic Wafer Cells
        pv_rect = QRectF(-half_len + 4, -thickness / 2.0 + 2, (half_len * 2) - 8, thickness - 4)
        pv_grad = QLinearGradient(0, -thickness / 2.0, 0, thickness / 2.0)
        pv_grad.setColorAt(0.0, QColor("#1E3A8A"))
        pv_grad.setColorAt(0.5, QColor("#1D4ED8"))
        pv_grad.setColorAt(1.0, QColor("#0F172A"))
        p.setBrush(pv_grad)
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(pv_rect, 2, 2)

        # Busbar metal gridlines
        p.setPen(QPen(QColor(255, 255, 255, 90), 1.0))
        num_cells = 14
        step = pv_rect.width() / num_cells
        for i in range(1, num_cells):
            lx = pv_rect.left() + i * step
            p.drawLine(QPointF(lx, pv_rect.top()), QPointF(lx, pv_rect.bottom()))

        # Specular light reflection sheen across glass
        sheen_x = pv_rect.left() + 20 + math.sin(self._tick * 0.6) * 30
        sheen = QPainterPath()
        sheen.moveTo(sheen_x, pv_rect.top())
        sheen.lineTo(sheen_x + 35, pv_rect.top())
        sheen.lineTo(sheen_x + 15, pv_rect.bottom())
        sheen.lineTo(sheen_x - 10, pv_rect.bottom())
        sheen.closeSubpath()
        p.fillPath(sheen, QColor(255, 255, 255, 50))

        # Torque tube mounting collar
        p.setBrush(QColor("#0F172A"))
        p.drawRect(QRectF(-7, -9, 14, 18))

        # Normal vector orientation indicator arrow
        norm_len = 42.0
        p.setPen(QPen(QColor(atmo.accent_glow), 2.2))
        p.drawLine(QPointF(0, 0), QPointF(0, -norm_len))
        arrow = QPainterPath()
        arrow.moveTo(0, -norm_len - 6)
        arrow.lineTo(-5, -norm_len + 1)
        arrow.lineTo(5, -norm_len + 1)
        arrow.closeSubpath()
        p.setBrush(QColor(atmo.accent_glow))
        p.fillPath(arrow, QColor(atmo.accent_glow))

        p.restore()

    def _draw_hud_badges(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        p.save()
        cx = w / 2.0
        theme = theme_manager.current_theme

        # Top-Left: Large Cinematic Angle Readout Card
        card_w, card_h = 220, 68
        p.setBrush(QColor(255, 255, 255, 235) if not theme.is_dark else QColor(15, 23, 42, 230))
        p.setPen(QPen(QColor(theme.card_border), 1.2))
        p.drawRoundedRect(QRectF(16, 16, card_w, card_h), 12, 12)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(theme.text_secondary))
        p.drawText(QPointF(28, 35), "SOLAR TRACKER ORIENTATION")

        p.setFont(QFont("Segoe UI", 22, QFont.Bold))
        p.setPen(QColor(theme.primary_accent))
        p.drawText(QPointF(28, 66), f"{self._displayed_angle:+.1f}°")

        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.setPen(QColor("#06B6D4"))
        p.drawText(QPointF(120, 64), f"Tgt {self._target_angle:+.1f}°")

        # Top-Right: Scenario Headline & Motion State Badge
        sc_w, sc_h = 280, 68
        p.setBrush(QColor(255, 255, 255, 235) if not theme.is_dark else QColor(15, 23, 42, 230))
        p.setPen(QPen(QColor(atmo.accent_glow), 1.5))
        p.drawRoundedRect(QRectF(w - sc_w - 16, 16, sc_w, sc_h), 12, 12)

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(atmo.accent_glow))
        p.drawText(QPointF(w - sc_w - 4, 34), f"● {self._scenario_state.primary_scenario.value.replace('_', ' ')}")

        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(QColor(theme.text_primary))
        p.drawText(QRectF(w - sc_w - 4, 40, sc_w - 24, 38), Qt.AlignLeft, self._scenario_state.headline)

        # Bottom-Center: Settling status badge
        if self._tracking_error <= 0.6 and "IDLE" in self._motor_state:
            badge_text = "✓ ALIGNED WITH SOLAR ZENITH"
            badge_col = QColor("#10B981")
        elif "MOVING" in self._motor_state:
            chevron = "▶▶" if "WEST" in self._motor_state else "◀◀"
            badge_text = f"{chevron} SLEWING DRIVE ACTIVE ({self._motor_state.replace('_', ' ')})"
            badge_col = QColor("#06B6D4")
        else:
            badge_text = f"TRACKING ERROR: {self._tracking_error:.2f}°"
            badge_col = QColor(theme.text_secondary)

        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(badge_col)
        p.drawText(QRectF(cx - 150, h - 30, 300, 20), Qt.AlignCenter, badge_text)

        p.restore()
