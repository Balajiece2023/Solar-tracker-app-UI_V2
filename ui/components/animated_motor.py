"""Animated Slew Drive Motor component showing mechanical actuation dynamics."""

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
from ui.themes.theme_manager import theme_manager
from core.constants import COLOR_PRIMARY_BLUE, COLOR_CYAN, COLOR_CRITICAL, COLOR_SUCCESS


class AnimatedMotor(QWidget):
    """
    Renders the industrial tracker slewing drive motor:
    - Rotating electromagnetic stator & rotor poles
    - Current draw intensity illumination
    - Overcurrent warning aura
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(180, 160)
        self.motor_current: float = 0.05
        self.motor_voltage: float = 12.0
        self.motor_state: str = "IDLE"
        self._rotation_angle: float = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(35)

    def set_motor_data(self, current: float, voltage: float, state: str):
        self.motor_current = current
        self.motor_voltage = voltage
        self.motor_state = state

    def _animate(self):
        # Rotate when active
        if "MOVING" in self.motor_state:
            direction = 1.0 if "WEST" in self.motor_state else -1.0
            speed = max(2.0, min(10.0, self.motor_current * 3.0))
            self._rotation_angle = (self._rotation_angle + speed * direction) % 360.0
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = float(self.width())
        h = float(self.height())
        cx = w / 2.0
        cy = h / 2.0 - 10.0
        radius = min(w, h) * 0.32
        theme = theme_manager.current_theme

        # Active status
        is_moving = "MOVING" in self.motor_state
        is_fault = (self.motor_current > 4.5)

        # Outer electromagnetic stator ring
        stator_col = QColor(COLOR_CRITICAL) if is_fault else QColor(theme.primary_accent if is_moving else theme.card_border)
        p.setBrush(QColor(15, 23, 42, 240) if theme.is_dark else QColor(241, 245, 249))
        p.setPen(QPen(stator_col, 2.5))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        # Stator coil teeth
        num_coils = 8
        for i in range(num_coils):
            ang = math.radians(i * (360.0 / num_coils))
            tx = cx + (radius - 6) * math.cos(ang)
            ty = cy + (radius - 6) * math.sin(ang)
            p.setBrush(QColor(COLOR_CYAN if is_moving else "#94A3B8"))
            p.setPen(Qt.NoPen)
            p.drawEllipse(QPointF(tx, ty), 4, 4)

        # Rotating Rotor Armature
        p.save()
        p.translate(cx, cy)
        p.rotate(self._rotation_angle)

        rotor_r = radius * 0.65
        rotor_grad = QLinearGradient(-rotor_r, 0, rotor_r, 0)
        rotor_grad.setColorAt(0.0, QColor("#334155"))
        rotor_grad.setColorAt(0.5, QColor("#94A3B8"))
        rotor_grad.setColorAt(1.0, QColor("#1E293B"))
        p.setBrush(rotor_grad)
        p.setPen(QPen(QColor("#0F172A"), 1.5))
        p.drawEllipse(QPointF(0, 0), rotor_r, rotor_r)

        # Shaft crossbars
        p.setPen(QPen(QColor("#0F172A"), 3.0))
        p.drawLine(QPointF(-rotor_r + 4, 0), QPointF(rotor_r - 4, 0))
        p.drawLine(QPointF(0, -rotor_r + 4), QPointF(0, rotor_r - 4))

        # Center metallic hub
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(theme.primary_accent), 2.0))
        p.drawEllipse(QPointF(0, 0), 6, 6)

        p.restore()

        # Readout text below
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.setPen(QColor(COLOR_CRITICAL if is_fault else theme.primary_accent if is_moving else theme.text_primary))
        state_txt = f"{self.motor_current:.2f} A  •  {self.motor_state.replace('_', ' ')}"
        p.drawText(QRectF(10, h - 26, w - 20, 20), Qt.AlignCenter, state_txt)
