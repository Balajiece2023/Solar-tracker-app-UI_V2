"""Industrial DC Drive Motor Electrical & Mechanical Schematic Visualizer."""

import math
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
from PySide6.QtWidgets import QWidget
from ui.themes.theme_manager import theme_manager
from core.constants import COLOR_CYAN, COLOR_CRITICAL, COLOR_SUCCESS, COLOR_WARNING


class AnimatedMotor(QWidget):
    """
    Renders a clean engineering Motor Schematic (Electrical + Mechanical):
    - DC Bus & Shunt Current Sensor schematic circuit (+Vbus -> Fuse/Shunt -> H-Bridge -> Motor M)
    - Detailed Drive Motor schematic cutaway (N/S Stator Poles, Brushes B+/B-, Armature Coil, Rotating Output Shaft)
    - Live Voltage (V), Current (A), Power (W), and Direction/Running indicators
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(300, 190)
        self.motor_current: float = 0.0
        self.motor_voltage: float = 0.0
        self.motor_state: str = "IDLE"
        self._has_data: bool = False
        self._rotation_angle: float = 0.0
        self._pulse_phase: float = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(35)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, _theme=None):
        try:
            self.update()
        except RuntimeError:
            pass

    def set_motor_data(self, current: float, voltage: float, state: str):
        self.motor_current = float(current)
        self.motor_voltage = float(voltage)
        self.motor_state = str(state).upper()
        self._has_data = True
        self.update()

    def _animate(self):
        self._pulse_phase = (self._pulse_phase + 0.12) % (2.0 * math.pi)
        if "MOVING" in self.motor_state or self.motor_current > 0.35:
            direction = 1.0 if "WEST" in self.motor_state else -1.0
            speed = max(2.5, min(12.0, self.motor_current * 4.0))
            self._rotation_angle = (self._rotation_angle + speed * direction) % 360.0
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)

        w = float(self.width())
        h = float(self.height())
        theme = theme_manager.current_theme
        is_dark = theme.is_dark

        # Palette tokens
        wire_col = QColor("#38BDF8") if is_dark else QColor("#0284C7")
        muted_col = QColor("#64748B") if is_dark else QColor("#64748B")
        text_col = QColor("#F8FAFC") if is_dark else QColor("#0F172A")
        sub_col = QColor("#94A3B8") if is_dark else QColor("#475569")
        box_bg = QColor(15, 23, 42, 180) if is_dark else QColor(248, 250, 252, 220)
        grid_col = QColor(255, 255, 255, 10) if is_dark else QColor(15, 23, 42, 12)

        is_moving = "MOVING" in self.motor_state or self.motor_current > 0.35
        is_fault = self.motor_current > 2.5

        active_col = QColor(COLOR_CRITICAL) if is_fault else (QColor("#10B981") if is_moving else wire_col)

        # 1. Subtle Blueprint Schematic Frame & Grid
        p.setBrush(box_bg)
        p.setPen(QPen(QColor(255, 255, 255, 25) if is_dark else QColor(203, 213, 225), 1.0))
        p.drawRoundedRect(QRectF(4, 4, w - 8, h - 8), 10, 10)

        p.setPen(QPen(grid_col, 1.0))
        step = 18.0
        gx = 14.0
        while gx < w - 10:
            p.drawLine(QPointF(gx, 8), QPointF(gx, h - 8))
            gx += step
        gy = 14.0
        while gy < h - 10:
            p.drawLine(QPointF(8, gy), QPointF(w - 8, gy))
            gy += step

        # Schematic Header Tag
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.setPen(sub_col)
        p.drawText(QRectF(14, 10, w - 28, 16), Qt.AlignLeft | Qt.AlignVCenter, "FIG. 1 — DC DRIVE MOTOR & H-BRIDGE SCHEMATIC")

        cy = h * 0.50

        # -------------------------------------------------------------
        # Left Side: Electrical Schematic (+Vbus -> Shunt -> H-Bridge)
        # -------------------------------------------------------------
        rail_left = 22.0
        top_y = cy - 34.0
        bot_y = cy + 34.0

        # +DC Bus Rail & GND Bus Rail
        p.setPen(QPen(active_col if is_moving else wire_col, 2.0))
        # Top positive trace
        p.drawLine(QPointF(rail_left, top_y), QPointF(rail_left + 32, top_y))
        # Current Shunt Resistor Zigzag Symbol
        shunt_x = rail_left + 32
        shunt_path = QPainterPath()
        shunt_path.moveTo(shunt_x, top_y)
        shunt_pts = [(4, -5), (10, 5), (16, -5), (22, 5), (28, -5), (32, 0)]
        for dx, dy in shunt_pts:
            shunt_path.lineTo(shunt_x + dx, top_y + dy)
        p.drawPath(shunt_path)
        shunt_end = shunt_x + 32

        # Wire from shunt to motor + terminal
        motor_cx = w * 0.48
        motor_r = min(34.0, h * 0.19)
        term_x = motor_cx - motor_r - 12
        p.drawLine(QPointF(shunt_end, top_y), QPointF(term_x, top_y))
        p.drawLine(QPointF(term_x, top_y), QPointF(term_x, cy - 12))
        p.drawLine(QPointF(term_x, cy - 12), QPointF(motor_cx - motor_r, cy - 12))

        # Bottom GND return trace
        p.setPen(QPen(muted_col, 2.0))
        p.drawLine(QPointF(rail_left, bot_y), QPointF(term_x, bot_y))
        p.drawLine(QPointF(term_x, bot_y), QPointF(term_x, cy + 12))
        p.drawLine(QPointF(term_x, cy + 12), QPointF(motor_cx - motor_r, cy + 12))

        # +V / GND terminal circles & schematic labels
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.setPen(text_col)
        v_str = f"+{self.motor_voltage:.1f}V" if self._has_data else "+DC"
        p.drawText(QRectF(rail_left - 4, top_y - 20, 58, 15), Qt.AlignLeft, v_str)
        p.setPen(muted_col)
        p.drawText(QRectF(rail_left - 4, bot_y + 4, 48, 15), Qt.AlignLeft, "GND")

        # Current sensor callout over shunt
        p.setPen(active_col)
        i_str = f"I={self.motor_current:.2f}A" if self._has_data else "I=-- A"
        p.drawText(QRectF(shunt_x - 8, top_y - 22, 64, 15), Qt.AlignCenter, i_str)

        p.setBrush(box_bg)
        p.setPen(QPen(wire_col, 1.8))
        p.drawEllipse(QPointF(rail_left, top_y), 3.5, 3.5)
        p.setPen(QPen(muted_col, 1.8))
        p.drawEllipse(QPointF(rail_left, bot_y), 3.5, 3.5)

        # -------------------------------------------------------------
        # Center: IEC / Cutaway Motor Symbol ( M ) with N/S Stator & Brushes
        # -------------------------------------------------------------
        # Commutator brush blocks B+ and B-
        p.setBrush(QColor("#F59E0B") if is_moving else muted_col)
        p.setPen(Qt.NoPen)
        p.drawRect(QRectF(motor_cx - motor_r - 5, cy - 16, 6, 8))
        p.drawRect(QRectF(motor_cx - motor_r - 5, cy + 8, 6, 8))

        # Motor stator housing circle
        p.setBrush(QColor(15, 23, 42, 230) if is_dark else QColor("#FFFFFF"))
        p.setPen(QPen(active_col, 2.5))
        p.drawEllipse(QPointF(motor_cx, cy), motor_r, motor_r)

        # N / S Stator Pole arcs at top & bottom inside motor
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.setPen(QColor("#EF4444"))
        p.drawText(QRectF(motor_cx - 12, cy - motor_r + 3, 24, 12), Qt.AlignCenter, "N")
        p.setPen(QColor("#3B82F6"))
        p.drawText(QRectF(motor_cx - 12, cy + motor_r - 15, 24, 12), Qt.AlignCenter, "S")

        # Rotating inner rotor coil symbol + M label
        p.save()
        p.translate(motor_cx, cy)
        p.rotate(self._rotation_angle)
        coil_r = motor_r * 0.48
        p.setPen(QPen(QColor("#38BDF8") if is_moving else sub_col, 1.5, Qt.DashLine))
        p.drawEllipse(QPointF(0, 0), coil_r, coil_r)
        p.drawLine(QPointF(-coil_r, 0), QPointF(coil_r, 0))
        p.drawLine(QPointF(0, -coil_r), QPointF(0, coil_r))
        p.restore()

        # Center schematic "M" glyph
        p.setFont(QFont("Segoe UI", 13, QFont.Bold))
        p.setPen(text_col)
        p.drawText(QRectF(motor_cx - 16, cy - 12, 32, 24), Qt.AlignCenter, "M")

        # -------------------------------------------------------------
        # Right Side: Mechanical Drive Shaft + Coupling Schematic
        # -------------------------------------------------------------
        shaft_start_x = motor_cx + motor_r
        shaft_end_x = min(w - 28.0, motor_cx + motor_r + 86.0)

        # Mechanical drive shaft lines
        p.setBrush(QColor("#94A3B8"))
        p.setPen(QPen(QColor("#475569"), 1.5))
        p.drawRect(QRectF(shaft_start_x, cy - 5, (shaft_end_x - shaft_start_x) * 0.65, 10))

        # Coupled Gear / Pinion Schematic Box at end of shaft
        gear_x = shaft_start_x + (shaft_end_x - shaft_start_x) * 0.65
        gear_w = 24.0
        gear_h = 44.0
        p.setBrush(QColor("#1E293B") if is_dark else QColor("#E2E8F0"))
        p.setPen(QPen(active_col if is_moving else muted_col, 1.8))
        p.drawRoundedRect(QRectF(gear_x, cy - gear_h / 2.0, gear_w, gear_h), 4, 4)

        # Diagonal schematic gear teeth hatching
        p.setPen(QPen(active_col if is_moving else sub_col, 1.2))
        for ty in range(-14, 16, 7):
            p.drawLine(QPointF(gear_x + 4, cy + ty), QPointF(gear_x + gear_w - 4, cy + ty - 3))

        # Rotation / Direction Callout next to Shaft
        p.setFont(QFont("Consolas", 8, QFont.Bold))
        p.setPen(active_col)
        dir_lbl = "RUN ↻" if "WEST" in self.motor_state else ("RUN ↺" if "MOVING" in self.motor_state or self.motor_current > 0.35 else "HOLD")
        p.drawText(QRectF(shaft_start_x, cy - 26, shaft_end_x - shaft_start_x, 16), Qt.AlignCenter, dir_lbl)

        # -------------------------------------------------------------
        # Bottom Live Telemetry Footer inside Schematic
        # -------------------------------------------------------------
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(QColor(COLOR_CRITICAL) if is_fault else (QColor("#10B981") if is_moving else text_col))
        if self._has_data:
            state_txt = f"{self.motor_voltage:.1f} V  •  {self.motor_current:.2f} A  •  {self.motor_voltage * self.motor_current:.1f} W  •  {self.motor_state.replace('_', ' ')}"
        else:
            state_txt = "Awaiting DATA Frame Motor Telemetry..."
        p.drawText(QRectF(10, h - 28, w - 20, 20), Qt.AlignCenter, state_txt)
