"""High-precision animated Solar Tracker Hero component with vector-engineered photovoltaic array,
prominent Slew Gear System, and realistic industrial electric drive motor matching user sketch.
"""

import math
import random
from typing import List, Dict, Any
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
from scenario_engine.scenario_state import ScenarioCompositeState
from scenario_engine.scenario_manager import scenario_manager
from ui.themes.theme_manager import theme_manager


class RealSolarPanelTracker(QWidget):
    """
    Precision-Engineered Solar Tracker Hero Canvas matching user architectural sketch:
    1. Structural A-Frame Mounting Pedestal with heavy foundation footing plate
    2. Central Slew Drive Gear System (circular gear wheel with teeth & bearing hub at pivot)
    3. Side-Mounted Industrial Electric Motor (horizontal stator, cooling ribs, terminal box, drive shaft meshing into gear)
    4. Rotating Photovoltaic Solar Panel Array mounted atop the gear system (monocrystalline sapphire cells, busbars, glass sheen)
    5. Motor Overcurrent Smoke Effect rising from the motor casing when current > 2.5A
    6. Degree arc protractor (-60° to +60°) with East/West indicators and target guideline
    7. Theme-adaptive frosted glass HUD capsules
    8. Dynamic flood inundation
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(440)

        # Telemetry State
        self._current_angle: float = 0.0
        self._target_angle: float = 0.0
        self._displayed_angle: float = 0.0
        self._motor_state: str = "IDLE"
        self._pv_power: float = 0.0
        self._motor_current: float = 0.05
        self._motor_voltage: float = 12.0
        self._tracking_error: float = 0.0

        # Animation Loop
        self._tick: float = 0.0
        self._flood_phase: float = 0.0
        self._motor_spin_angle: float = 0.0

        # Overcurrent smoke particle system
        self._smoke_particles: List[Dict[str, Any]] = []

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(25)  # 40 fps smooth motion

        self._scenario_state: ScenarioCompositeState = scenario_manager.current_state
        scenario_manager.scenario_changed.connect(self._on_scenario_changed)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, theme):
        self.update()

    def _on_scenario_changed(self, state: ScenarioCompositeState):
        self._scenario_state = state
        self.update()

    def set_tracker_data(
        self,
        current_angle: float,
        target_angle: float,
        motor_state: str = "IDLE",
        pv_power: float = 0.0,
        motor_current: float = 0.0,
        motor_voltage: float = 12.0,
    ):
        self._current_angle = float(current_angle)
        self._target_angle = float(target_angle)
        self._motor_state = str(motor_state).upper()
        self._pv_power = float(pv_power)
        self._motor_current = float(motor_current)
        self._motor_voltage = float(motor_voltage)
        self._tracking_error = abs(self._current_angle - self._target_angle)

    def _on_tick(self):
        self._tick += 0.05
        self._flood_phase += 0.08

        # Smooth exponential easing towards target angle
        diff = self._current_angle - self._displayed_angle
        if abs(diff) > 0.02:
            self._displayed_angle += diff * 0.12
            self.update()
        else:
            if self._displayed_angle != self._current_angle:
                self._displayed_angle = self._current_angle
                self.update()

        # Spin motor shaft and gear when active
        is_moving = "MOVING" in self._motor_state or abs(diff) > 0.05 or self._motor_current > 0.3
        if is_moving:
            self._motor_spin_angle += 14.0
            if self._motor_spin_angle >= 360.0:
                self._motor_spin_angle -= 360.0

        # Check for motor overcurrent condition (>2.5A or scenario alert)
        is_overcurrent = (
            self._motor_current > 2.5
            or "OVERCURRENT" in self._motor_state
            or "OVERCURRENT" in getattr(self._scenario_state.primary_scenario, "name", "")
            or any("OVERCURRENT" in getattr(s, "name", "") for s in self._scenario_state.active_scenarios)
        )

        # Spawn rising smoke puffs from motor casing if overcurrent
        if is_overcurrent:
            if random.random() < 0.65:
                # Spawn near the side-mounted motor (offset from pivot)
                self._smoke_particles.append({
                    "rel_x": -48.0 + random.uniform(-8.0, 8.0),
                    "rel_y": 36.0 + random.uniform(-4.0, 4.0),
                    "radius": random.uniform(5.0, 9.0),
                    "max_radius": random.uniform(24.0, 38.0),
                    "alpha": 0.85,
                    "vx": random.uniform(-0.8, 1.2),
                    "vy": random.uniform(-1.8, -3.2),
                    "is_ember": random.random() < 0.25,
                })

        # Update smoke particles
        alive_smoke = []
        for sm in self._smoke_particles:
            sm["rel_x"] += sm["vx"]
            sm["rel_y"] += sm["vy"]
            sm["radius"] += 0.55
            sm["alpha"] -= 0.016
            if sm["alpha"] > 0.0 and sm["radius"] < sm["max_radius"]:
                alive_smoke.append(sm)
        self._smoke_particles = alive_smoke

        if is_moving or is_overcurrent or self._smoke_particles or getattr(self._scenario_state.primary_scenario, "name", "") == "FLOODING":
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = float(self.width())
        h = float(self.height())
        cx = w * 0.50
        cy = h * 0.50

        theme = theme_manager.current_theme
        atmo = getattr(self._scenario_state, "atmosphere", None)
        accent_glow = getattr(atmo, "accent_glow", "#0284C7") if atmo else "#0284C7"
        flood_active = getattr(atmo, "flood_active", False) if atmo else False

        is_moving = "MOVING" in self._motor_state or abs(self._current_angle - self._displayed_angle) > 0.05 or self._motor_current > 0.3
        is_overcurrent = (
            self._motor_current > 2.5
            or "OVERCURRENT" in self._motor_state
            or "OVERCURRENT" in getattr(self._scenario_state.primary_scenario, "name", "")
            or any("OVERCURRENT" in getattr(s, "name", "") for s in self._scenario_state.active_scenarios)
        )

        # -------------------------------------------------------------
        # 1. Concrete Foundation & A-Frame Pedestal Stand
        # -------------------------------------------------------------
        footing_y = cy + 125.0
        footing_rect = QRectF(cx - 85.0, footing_y, 170.0, 14.0)

        # Reinforced concrete pad
        p.setBrush(QColor("#334155" if theme.is_dark else "#CBD5E1"))
        p.setPen(QPen(QColor("#1E293B" if theme.is_dark else "#94A3B8"), 1.2))
        p.drawRoundedRect(footing_rect, 4, 4)

        # Foundation anchor bolts
        p.setBrush(QColor("#F1F5F9"))
        p.setPen(QPen(QColor("#475569"), 1.0))
        for bx in (-65.0, -32.0, 32.0, 65.0):
            p.drawRect(QRectF(cx + bx - 4.0, footing_y - 3.0, 8.0, 4.0))

        # Heavy Structural Steel A-Frame Stanchion
        stanchion = QPainterPath()
        stanchion.moveTo(cx - 72.0, footing_y)
        stanchion.lineTo(cx - 26.0, cy + 10.0)
        stanchion.lineTo(cx + 26.0, cy + 10.0)
        stanchion.lineTo(cx + 72.0, footing_y)
        stanchion.closeSubpath()

        # Interior truss cutout
        truss_cutout = QPainterPath()
        truss_cutout.moveTo(cx - 44.0, footing_y - 8.0)
        truss_cutout.lineTo(cx, cy + 28.0)
        truss_cutout.lineTo(cx + 44.0, footing_y - 8.0)
        truss_cutout.closeSubpath()

        pedestal_path = stanchion.subtracted(truss_cutout)

        ped_grad = QLinearGradient(cx - 72.0, cy, cx + 72.0, cy)
        ped_grad.setColorAt(0.0, QColor("#1E293B" if theme.is_dark else "#475569"))
        ped_grad.setColorAt(0.5, QColor("#475569" if theme.is_dark else "#64748B"))
        ped_grad.setColorAt(1.0, QColor("#0F172A" if theme.is_dark else "#334155"))
        p.fillPath(pedestal_path, QBrush(ped_grad))
        p.setPen(QPen(QColor(255, 255, 255, 50), 1.2))
        p.drawPath(pedestal_path)

        # Cross-Brace Horizontal Tie Strut
        tie_rect = QRectF(cx - 46.0, cy + 68.0, 92.0, 9.0)
        p.setBrush(QColor("#334155" if theme.is_dark else "#475569"))
        p.setPen(QPen(QColor("#1E293B"), 1.0))
        p.drawRoundedRect(tie_rect, 2, 2)
        p.setBrush(QColor("#E2E8F0"))
        p.drawEllipse(QPointF(cx - 36.0, cy + 72.5), 2.0, 2.0)
        p.drawEllipse(QPointF(cx + 36.0, cy + 72.5), 2.0, 2.0)

        # Motor Mounting Shelf/Bracket (Inside the left leg of the A-frame)
        motor_bracket = QPainterPath()
        motor_bracket.moveTo(cx - 76.0, cy + 54.0)
        motor_bracket.lineTo(cx - 20.0, cy + 54.0)
        motor_bracket.lineTo(cx - 16.0, cy + 62.0)
        motor_bracket.lineTo(cx - 72.0, cy + 62.0)
        motor_bracket.closeSubpath()
        p.setBrush(QColor("#1E293B" if theme.is_dark else "#334155"))
        p.setPen(QPen(QColor("#475569"), 1.0))
        p.drawPath(motor_bracket)

        # -------------------------------------------------------------
        # 2. Semicircular Protractor Degree Arc (-60° to +60°)
        # -------------------------------------------------------------
        arc_radius = min(w * 0.32, 142.0)
        arc_rect = QRectF(cx - arc_radius, cy - arc_radius, arc_radius * 2, arc_radius * 2)

        # Guideline arc
        p.setPen(QPen(QColor(255, 255, 255, 35) if theme.is_dark else QColor(100, 116, 139, 90), 1.5, Qt.DashLine))
        p.drawArc(arc_rect, int((90 - 62) * 16), int(124 * 16))

        # Degree ticks & labels
        p.setFont(QFont("Segoe UI", 8, QFont.Bold))
        for deg in (-60, -45, -30, -15, 0, 15, 30, 45, 60):
            rad = math.radians(90.0 - deg)
            r1 = arc_radius - 6
            r2 = arc_radius + 6
            p1 = QPointF(cx - r1 * math.cos(rad), cy - r1 * math.sin(rad))
            p2 = QPointF(cx - r2 * math.cos(rad), cy - r2 * math.sin(rad))

            is_zero = (deg == 0)
            tick_col = QColor(accent_glow) if is_zero else (QColor(255, 255, 255, 120) if theme.is_dark else QColor(71, 85, 105, 150))
            p.setPen(QPen(tick_col, 1.8 if is_zero else 1.0))
            p.drawLine(p1, p2)

            if deg in (-60, -30, 0, 30, 60):
                r_txt = arc_radius + 16
                tx = cx - r_txt * math.cos(rad)
                ty = cy - r_txt * math.sin(rad)
                p.setPen(tick_col)
                p.drawText(QRectF(tx - 18, ty - 8, 36, 16), Qt.AlignCenter, f"{deg}°")

        # Cardinal East / West markers
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor("#0284C7"))
        p.drawText(QRectF(cx - arc_radius - 46, cy - 10, 40, 20), Qt.AlignRight, "EAST")
        p.drawText(QRectF(cx + arc_radius + 6, cy - 10, 40, 20), Qt.AlignLeft, "WEST")

        # Target Setpoint Guideline
        tgt_rad = math.radians(90.0 - self._target_angle)
        tgt_x = cx - arc_radius * math.cos(tgt_rad)
        tgt_y = cy - arc_radius * math.sin(tgt_rad)
        p.setPen(QPen(QColor("#06B6D4"), 1.8, Qt.DashLine))
        p.drawLine(QPointF(cx, cy), QPointF(tgt_x, tgt_y))
        p.setBrush(QColor("#06B6D4"))
        p.drawEllipse(QPointF(tgt_x, tgt_y), 5, 5)

        # -------------------------------------------------------------
        # 3. SIDE-MOUNTED INDUSTRIAL ELECTRIC MOTOR (Matching User Sketch)
        #    Located to the left of the gear system on the A-frame bracket
        # -------------------------------------------------------------
        self._draw_side_mounted_electric_motor(p, cx, cy, is_moving, is_overcurrent, theme)

        # -------------------------------------------------------------
        # 4. CENTRAL SLEW DRIVE GEAR SYSTEM (Circular Gear Wheel at Pivot)
        #    Matching "Gear System" with teeth & drive hub from user sketch
        # -------------------------------------------------------------
        self._draw_gear_system(p, cx, cy, is_moving, is_overcurrent, theme)

        # -------------------------------------------------------------
        # 5. ROTATING SOLAR PANEL (Mounted atop the Gear System)
        # -------------------------------------------------------------
        p.save()
        p.translate(cx, cy)
        p.rotate(self._displayed_angle)

        half_len = min(150.0, w * 0.36)
        thickness = 22.0

        # Aluminum chassis
        chassis_rect = QRectF(-half_len, -thickness / 2.0, half_len * 2, thickness)
        chassis_grad = QLinearGradient(-half_len, 0, half_len, 0)
        chassis_grad.setColorAt(0.0, QColor("#1E293B"))
        chassis_grad.setColorAt(0.5, QColor("#475569"))
        chassis_grad.setColorAt(1.0, QColor("#0F172A"))
        p.setBrush(QBrush(chassis_grad))
        p.setPen(QPen(QColor("#0F172A"), 1.5))
        p.drawRoundedRect(chassis_rect, 4, 4)

        # High-efficiency Monocrystalline Silicon Photovoltaic Cells
        pv_rect = QRectF(-half_len + 4, -thickness / 2.0 + 2, (half_len * 2) - 8, thickness - 4)
        pv_grad = QLinearGradient(0, -thickness / 2.0, 0, thickness / 2.0)
        pv_grad.setColorAt(0.0, QColor("#1E3A8A"))
        pv_grad.setColorAt(0.5, QColor("#1D4ED8"))
        pv_grad.setColorAt(1.0, QColor("#0F172A"))
        p.setBrush(QBrush(pv_grad))
        p.setPen(Qt.NoPen)
        p.drawRoundedRect(pv_rect, 2, 2)

        # Busbar metal grid lines
        p.setPen(QPen(QColor(255, 255, 255, 80), 1.0))
        num_cells = 14
        step = pv_rect.width() / num_cells
        for i in range(1, num_cells):
            lx = pv_rect.left() + i * step
            p.drawLine(QPointF(lx, pv_rect.top()), QPointF(lx, pv_rect.bottom()))

        # Specular sheen shimmer
        sheen_x = pv_rect.left() + 25 + math.sin(self._tick * 0.8) * 40
        sheen = QPainterPath()
        sheen.moveTo(sheen_x, pv_rect.top())
        sheen.lineTo(sheen_x + 35, pv_rect.top())
        sheen.lineTo(sheen_x + 15, pv_rect.bottom())
        sheen.lineTo(sheen_x - 10, pv_rect.bottom())
        sheen.closeSubpath()
        p.fillPath(sheen, QColor(255, 255, 255, 55))

        # Torque tube mounting clamp
        p.setBrush(QColor("#0F172A"))
        p.setPen(QPen(QColor("#64748B"), 1.2))
        p.drawRect(QRectF(-8, -11, 16, 22))

        # Normal vector orientation arrow
        norm_len = 46.0
        p.setPen(QPen(QColor(accent_glow), 2.2))
        p.drawLine(QPointF(0, 0), QPointF(0, -norm_len))
        arrow = QPainterPath()
        arrow.moveTo(0, -norm_len - 6)
        arrow.lineTo(-5, -norm_len + 1)
        arrow.lineTo(5, -norm_len + 1)
        arrow.closeSubpath()
        p.setBrush(QColor(accent_glow))
        p.fillPath(arrow, QColor(accent_glow))

        p.restore()

        # -------------------------------------------------------------
        # 6. Central Pivot Hub Cap (Locks the panel to gear system)
        # -------------------------------------------------------------
        hub_rad = 12.0
        p.setBrush(QBrush(QColor("#0F172A")))
        p.setPen(QPen(QColor("#06B6D4"), 2.0))
        p.drawEllipse(QPointF(cx, cy), hub_rad, hub_rad)
        p.setBrush(QColor("#38BDF8"))
        p.drawEllipse(QPointF(cx, cy), 5.0, 5.0)

        # -------------------------------------------------------------
        # 7. Motor Overcurrent Animated Smoke Puffs (Billowing from Motor)
        # -------------------------------------------------------------
        if self._smoke_particles:
            self._draw_motor_smoke(p, cx, cy)

        # -------------------------------------------------------------
        # 8. Theme-Adaptive Floating Glass HUD Capsule
        # -------------------------------------------------------------
        self._draw_hud_capsules(p, w, h, cx, cy, is_moving, is_overcurrent, theme)

        # -------------------------------------------------------------
        # 9. Real-Time Flood Water Inundation (If Flood Scenario)
        # -------------------------------------------------------------
        if flood_active and atmo is not None:
            self._draw_flood_inundation(p, w, h, cx, cy, atmo)

    def _draw_side_mounted_electric_motor(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        is_moving: bool,
        is_overcurrent: bool,
        theme: Any,
    ):
        """
        Draws the distinct side-mounted industrial electric motor,
        faithfully matching the user's hand drawing and CAD reference image:
        - Positioned to the left of the gear wheel on the mounting shelf
        - Horizontal cylindrical stator body with 4 cooling fins/ribs
        - Flanged end-bell casing
        - Drive shaft extending rightward to engage the Gear System pinion
        - Top electrical junction/terminal box with live current readout badge
        - Thermal glow when overcurrent is active
        """
        # Motor anchor coordinates (nestled on mounting shelf inside left A-frame leg)
        mx = cx - 48.0
        my = cy + 40.0
        body_w = 40.0
        body_h = 26.0

        if is_overcurrent:
            stroke_col = QColor("#EF4444")
            glow_col = QColor(239, 68, 68, 120)
            stator_bg = QColor("#2A0808")
        elif is_moving:
            stroke_col = QColor("#00F0FF")
            glow_col = QColor(0, 240, 255, 80)
            stator_bg = QColor("#082F49")
        else:
            stroke_col = QColor("#0284C7" if theme.is_dark else "#0369A1")
            glow_col = QColor(2, 132, 199, 40)
            stator_bg = QColor("#0F172A" if theme.is_dark else "#1E293B")

        # Overheat glow
        if is_overcurrent:
            pulse = 0.7 + 0.3 * math.sin(self._tick * 6.0)
            aura = QRadialGradient(mx, my, 40.0)
            aura.setColorAt(0.0, QColor(239, 68, 68, int(160 * pulse)))
            aura.setColorAt(0.7, QColor(245, 158, 11, int(70 * pulse)))
            aura.setColorAt(1.0, QColor(239, 68, 68, 0))
            p.setBrush(QBrush(aura))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(mx, my), 40, 40)

        # 1. Diagonal Drive Shaft extending from Motor to Gear System (Matching user sketch)
        p1 = QPointF(mx + body_w / 2.0 - 2.0, my - 2.0)
        p2 = QPointF(cx - 16.0, cy + 18.0)
        p.setPen(QPen(QColor("#64748B"), 7.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(p1, p2)
        p.setPen(QPen(QColor("#94A3B8"), 4.0, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(p1, p2)

        # Pinion gear at shaft tip engaging the main gear wheel
        pinion_center = QPointF(cx - 16.0, cy + 18.0)
        p.setBrush(QBrush(stroke_col))
        p.setPen(QPen(QColor("#0F172A"), 1.4))
        p.drawEllipse(pinion_center, 6.5, 6.5)

        # 2. Motor Mounting Foot Bracket
        foot_rect = QRectF(mx - body_w / 2.0 - 2.0, my + body_h / 2.0 - 1.0, body_w + 4.0, 5.0)
        p.setBrush(QColor("#1E293B" if theme.is_dark else "#334155"))
        p.setPen(QPen(stroke_col, 1.2))
        p.drawRoundedRect(foot_rect, 2, 2)

        # 3. Motor Stator Cylinder Body
        stator_rect = QRectF(mx - body_w / 2.0, my - body_h / 2.0, body_w, body_h)
        stator_grad = QLinearGradient(mx - body_w / 2.0, my - body_h / 2.0, mx + body_w / 2.0, my + body_h / 2.0)
        stator_grad.setColorAt(0.0, QColor("#1E293B" if theme.is_dark else "#334155"))
        stator_grad.setColorAt(0.5, stator_bg)
        stator_grad.setColorAt(1.0, QColor("#020617"))
        p.setBrush(QBrush(stator_grad))
        p.setPen(QPen(stroke_col, 1.6))
        p.drawRoundedRect(stator_rect, 6, 6)

        # 4 Stator Cooling Fins / Ribs
        p.setPen(QPen(stroke_col, 1.3))
        for fx in (-12.0, -4.0, 4.0, 12.0):
            p.drawLine(QPointF(mx + fx, my - body_h / 2.0 + 2.0), QPointF(mx + fx, my + body_h / 2.0 - 2.0))

        # 4. Rear End-Bell Housing
        rear_rect = QRectF(mx - body_w / 2.0 - 5.0, my - body_h / 2.0 + 3.0, 5.0, body_h - 6.0)
        p.setBrush(QColor("#334155"))
        p.setPen(QPen(stroke_col, 1.0))
        p.drawRoundedRect(rear_rect, 2, 2)

        # 5. Top Electrical Junction / Terminal Box
        jbox_w, jbox_h = 42.0, 13.0
        jbox_rect = QRectF(mx - jbox_w / 2.0, my - body_h / 2.0 - jbox_h + 2.0, jbox_w, jbox_h)
        p.setBrush(QColor("#0F172A"))
        p.setPen(QPen(stroke_col, 1.2))
        p.drawRoundedRect(jbox_rect, 3, 3)

        # Digital Readout Badge on Terminal Box
        p.setFont(QFont("Segoe UI", 6, QFont.Bold))
        if is_overcurrent:
            p.setPen(QColor("#EF4444"))
            badge_text = f"⚠️ {self._motor_current:.2f}A"
        elif is_moving:
            p.setPen(QColor("#00F0FF"))
            badge_text = f"⚡ {self._motor_current:.2f}A [ON]"
        else:
            p.setPen(QColor("#94A3B8"))
            badge_text = f"● {self._motor_current:.2f}A [IDLE]"
        p.drawText(jbox_rect, Qt.AlignCenter, badge_text)

        # Animated spinning shaft coupling indicator when running
        if is_moving:
            p.setPen(QPen(QColor("#00F0FF"), 1.6, Qt.DotLine))
            p.setBrush(Qt.NoBrush)
            spin_rect = QRectF(mx + body_w / 2.0 + 2.0, my - 6.0, 12.0, 12.0)
            p.drawArc(spin_rect, int(self._motor_spin_angle * 16), int(180 * 16))

        # Architectural Engineering Annotation matching user drawing: "Motor"
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        callout_col = QColor("#EF4444") if is_overcurrent else (QColor("#00F0FF") if is_moving else (QColor("#38BDF8") if theme.is_dark else QColor("#0284C7")))
        p.setPen(callout_col)
        p.drawText(QRectF(mx - body_w / 2.0 - 16.0, my + body_h / 2.0 + 7.0, body_w + 32.0, 14.0), Qt.AlignCenter, "◄ MOTOR")

    def _draw_gear_system(
        self,
        p: QPainter,
        cx: float,
        cy: float,
        is_moving: bool,
        is_overcurrent: bool,
        theme: Any,
    ):
        """
        Draws the central slew drive Gear System at the pivot apex,
        matching the circular gear system with perimeter gear teeth in the user's sketch.
        """
        gear_rad = 26.0

        stroke_col = QColor("#00F0FF") if is_moving else QColor("#0284C7" if theme.is_dark else "#0369A1")
        if is_overcurrent:
            stroke_col = QColor("#EF4444")

        # 1. Outer Slew Gear Ring Body
        gear_grad = QRadialGradient(cx, cy, gear_rad)
        gear_grad.setColorAt(0.0, QColor("#1E293B" if theme.is_dark else "#334155"))
        gear_grad.setColorAt(0.7, QColor("#0F172A" if theme.is_dark else "#1E293B"))
        gear_grad.setColorAt(1.0, QColor("#020617"))
        p.setBrush(QBrush(gear_grad))
        p.setPen(QPen(stroke_col, 1.8))
        p.drawEllipse(QPointF(cx, cy), gear_rad, gear_rad)

        # 2. Slew Gear Teeth around the perimeter
        num_teeth = 18
        tooth_len = 4.5
        p.setPen(QPen(stroke_col, 1.5))
        for i in range(num_teeth):
            angle_deg = i * (360.0 / num_teeth) + (self._motor_spin_angle * 0.25 if is_moving else 0.0)
            rad = math.radians(angle_deg)
            x1 = cx + (gear_rad - 1.0) * math.cos(rad)
            y1 = cy + (gear_rad - 1.0) * math.sin(rad)
            x2 = cx + (gear_rad + tooth_len) * math.cos(rad)
            y2 = cy + (gear_rad + tooth_len) * math.sin(rad)
            p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

        # 3. Inner Bearing Race & Bolt Circle
        p.setBrush(QColor("#0F172A"))
        p.setPen(QPen(QColor(255, 255, 255, 40), 1.0))
        p.drawEllipse(QPointF(cx, cy), 17.0, 17.0)

        # 6 Drive flange bolt heads
        p.setBrush(QColor("#CBD5E1"))
        p.setPen(Qt.NoPen)
        for i in range(6):
            b_rad = math.radians(i * 60.0)
            bx = cx + 14.0 * math.cos(b_rad)
            by = cy + 14.0 * math.sin(b_rad)
            p.drawEllipse(QPointF(bx, by), 1.6, 1.6)

        # Architectural Engineering Annotation matching user drawing: "Gear System"
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        gear_lbl_col = QColor("#00F0FF") if is_moving else (QColor("#38BDF8") if theme.is_dark else QColor("#0284C7"))
        p.setPen(gear_lbl_col)
        p.drawText(QRectF(cx - 45.0, cy + gear_rad + 6.0, 90.0, 14.0), Qt.AlignCenter, "▲ GEAR SYSTEM")

    def _draw_motor_smoke(self, p: QPainter, cx: float, cy: float):
        """
        Renders authentic turbulent animated smoke puffs billowing upward
        from the side-mounted electric motor casing during overcurrent.
        """
        p.save()
        p.setPen(Qt.NoPen)

        for sm in self._smoke_particles:
            px = cx + sm["rel_x"]
            py = cy + sm["rel_y"]
            r = sm["radius"]
            alpha = max(0.0, min(1.0, sm["alpha"]))

            if sm["is_ember"]:
                ember_grad = QRadialGradient(px, py, r)
                ember_grad.setColorAt(0.0, QColor(255, 200, 50, int(255 * alpha)))
                ember_grad.setColorAt(0.5, QColor(239, 68, 68, int(200 * alpha)))
                ember_grad.setColorAt(1.0, QColor(239, 68, 68, 0))
                p.setBrush(QBrush(ember_grad))
                p.drawEllipse(QPointF(px, py), r * 0.6, r * 0.6)
            else:
                smoke_grad = QRadialGradient(px, py, r)
                smoke_grad.setColorAt(0.0, QColor(50, 50, 60, int(180 * alpha)))
                smoke_grad.setColorAt(0.6, QColor(80, 85, 95, int(110 * alpha)))
                smoke_grad.setColorAt(1.0, QColor(100, 105, 115, 0))
                p.setBrush(QBrush(smoke_grad))
                p.drawEllipse(QPointF(px, py), r, r)

        p.restore()

    def _draw_hud_capsules(
        self,
        p: QPainter,
        w: float,
        h: float,
        cx: float,
        cy: float,
        is_moving: bool,
        is_overcurrent: bool,
        theme: Any,
    ):
        """
        Renders floating frosted aero-glass HUD telemetry capsules.
        Dynamically adapts background and text color to active Theme (Dark vs Light).
        """
        hud_w = min(250.0, w * 0.44)
        hud_h = 62.0
        hud_x = 16.0
        hud_y = 14.0
        hud_rect = QRectF(hud_x, hud_y, hud_w, hud_h)

        if theme.is_dark:
            hud_bg = QColor(15, 23, 42, 200)
            hud_border = QColor(6, 182, 212, 130)
            text_num = QColor("#00F0FF")
            text_sub = QColor("#94A3B8")
        else:
            hud_bg = QColor(255, 255, 255, 215)
            hud_border = QColor(203, 213, 225, 230)
            text_num = QColor("#0284C7")
            text_sub = QColor("#475569")

        p.setBrush(hud_bg)
        p.setPen(QPen(hud_border, 1.2))
        p.drawRoundedRect(hud_rect, 12, 12)

        p.setFont(QFont("Segoe UI Emoji", 14))
        p.drawText(QRectF(hud_x + 10, hud_y + 8, 26, 26), Qt.AlignCenter, "⚡")

        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.setPen(text_num)
        p.drawText(QRectF(hud_x + 40, hud_y + 6, 95, 26), Qt.AlignLeft, f"{self._displayed_angle:+.1f}°")

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(text_sub)
        p.drawText(QRectF(hud_x + 138, hud_y + 10, 105, 20), Qt.AlignLeft, f"Tgt {self._target_angle:+.1f}°")

        if is_overcurrent:
            status_text = f"⚠️ MOTOR OVERCURRENT • {self._motor_current:.2f}A"
            status_col = QColor("#EF4444")
        elif self._tracking_error <= 0.6 and not is_moving:
            status_text = f"✓ Aligned Zenith • {self._pv_power:.0f}W"
            status_col = QColor("#10B981")
        elif is_moving:
            chevron = "▶▶" if "WEST" in self._motor_state else "◀◀"
            status_text = f"{chevron} Slew Moving • {self._motor_current:.2f}A"
            status_col = QColor("#0284C7")
        else:
            status_text = f"Delta {self._tracking_error:.2f}° • {self._pv_power:.0f}W"
            status_col = QColor("#F59E0B")

        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(status_col)
        p.drawText(QRectF(hud_x + 40, hud_y + 34, hud_w - 46, 20), Qt.AlignLeft, status_text)

        # Right HUD Capsule: Live Array Power Yield & Motor Draw
        if w > 740:
            sc_w, sc_h = 240.0, 62.0
            sc_x = w - sc_w - 16.0
            sc_y = 14.0
            sc_rect = QRectF(sc_x, sc_y, sc_w, sc_h)

            if theme.is_dark:
                sc_bg = QColor(15, 23, 42, 200)
                sc_border = QColor(239, 68, 68, 180) if is_overcurrent else QColor(245, 158, 11, 130)
                sub_lbl_col = QColor("#94A3B8")
            else:
                sc_bg = QColor(255, 255, 255, 215)
                sc_border = QColor(239, 68, 68, 180) if is_overcurrent else QColor(203, 213, 225, 230)
                sub_lbl_col = QColor("#475569")

            p.setBrush(sc_bg)
            p.setPen(QPen(sc_border, 1.2))
            p.drawRoundedRect(sc_rect, 12, 12)

            p.setFont(QFont("Segoe UI Emoji", 14))
            p.drawText(QRectF(sc_x + 10, sc_y + 8, 26, 26), Qt.AlignCenter, "☀️")

            p.setFont(QFont("Segoe UI", 16, QFont.Bold))
            p.setPen(QColor("#F59E0B"))
            p.drawText(QRectF(sc_x + 40, sc_y + 6, 95, 26), Qt.AlignLeft, f"{self._pv_power:.0f} W")

            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            p.setPen(sub_lbl_col)
            p.drawText(QRectF(sc_x + 138, sc_y + 10, 95, 20), Qt.AlignLeft, "Array Yield")

            p.setFont(QFont("Segoe UI", 9, QFont.Bold))
            m_col = QColor("#EF4444") if is_overcurrent else (QColor("#10B981") if is_moving else (QColor("#CBD5E1") if theme.is_dark else QColor("#334155")))
            p.setPen(m_col)
            state_label = "OVERCURRENT" if is_overcurrent else ("MOVING" if is_moving else "IDLE")
            p.drawText(QRectF(sc_x + 40, sc_y + 34, sc_w - 46, 20), Qt.AlignLeft, f"Mtr: {self._motor_current:.2f}A • {state_label}")

    def _draw_flood_inundation(self, p: QPainter, w: float, h: float, cx: float, cy: float, atmo: Any):
        """Renders animated water flood submersion at pedestal base."""
        flood_fraction = getattr(atmo, "flood_water_level", 0.65)
        foundation_bottom_y = cy + 139.0
        water_surface_y = foundation_bottom_y - (flood_fraction * 75.0)

        water_path = QPainterPath()
        water_path.moveTo(0, h)
        water_path.lineTo(0, water_surface_y)

        step = 16.0
        x_pts = int(w / step) + 2
        for i in range(x_pts):
            wx = i * step
            wy = water_surface_y + 4.5 * math.sin(wx * 0.035 + self._flood_phase) + 2.5 * math.cos(wx * 0.07 - self._flood_phase * 1.3)
            water_path.lineTo(wx, wy)

        water_path.lineTo(w, h)
        water_path.closeSubpath()

        water_grad = QLinearGradient(0, water_surface_y, 0, h)
        water_grad.setColorAt(0.0, QColor(14, 165, 233, 195))
        water_grad.setColorAt(0.35, QColor(8, 145, 178, 220))
        water_grad.setColorAt(0.70, QColor(15, 118, 110, 235))
        water_grad.setColorAt(1.0, QColor(19, 78, 74, 250))

        p.setPen(Qt.NoPen)
        p.fillPath(water_path, QBrush(water_grad))

        # White foam wave crest
        crest_pen = QPen(QColor(255, 255, 255, 215), 2.2)
        p.setPen(crest_pen)
        foam_path = QPainterPath()
        foam_path.moveTo(0, water_surface_y + 4.5 * math.sin(self._flood_phase))
        for i in range(1, x_pts):
            wx = i * step
            wy = water_surface_y + 4.5 * math.sin(wx * 0.035 + self._flood_phase) + 2.5 * math.cos(wx * 0.07 - self._flood_phase * 1.3)
            foam_path.lineTo(wx, wy)
        p.drawPath(foam_path)

        badge_w, badge_h = 360.0, 36.0
        badge_x = cx - badge_w * 0.5
        badge_y = water_surface_y - 48.0

        p.setBrush(QColor(15, 23, 42, 230))
        p.setPen(QPen(QColor("#06B6D4"), 1.8))
        p.drawRoundedRect(QRectF(badge_x, badge_y, badge_w, badge_h), 10, 10)

        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(QColor("#06B6D4"))
        p.drawText(
            QRectF(badge_x, badge_y, badge_w, badge_h),
            Qt.AlignCenter,
            f"🌊 FLOOD LEVEL {flood_fraction * 1.2:.2f}m • PEDESTAL SUBMERGED • SAFE STOW"
        )
