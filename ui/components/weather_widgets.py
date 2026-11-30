"""Custom animated weather monitoring widgets.

Includes:
1. ThermometerWidget - Fluid level with rising heat wave ripples
2. WindCompassWidget - 360-degree compass rose with directional airflow streams
3. RainfallWidget - Rain gauge with dynamic falling water droplets and splashes
4. PressureGaugeWidget - Aneroid barometric dial with moving needle
5. HumidityWaveWidget - Circular vessel with animated sine liquid wave sloshing
6. SolarRadiationWidget - Radiant animated sun with rotating corona rays
"""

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


class ThermometerWidget(QWidget):
    """Animated thermometer with temperature fluid level and rising heat-wave particles."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(140, 220)
        self.temperature: float = 31.2
        self._displayed_temp: float = 31.2
        self._tick: float = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(40)

    def set_temperature(self, temp: float):
        self.temperature = temp

    def _animate(self):
        self._tick += 0.08
        diff = self.temperature - self._displayed_temp
        if abs(diff) > 0.05:
            self._displayed_temp += diff * 0.1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0 - 15

        # Thermometer geometry
        bulb_r = 18.0
        bulb_cy = h - 35.0
        stem_w = 14.0
        stem_top = 35.0
        stem_bottom = bulb_cy - 12.0
        stem_h = stem_bottom - stem_top

        # Dynamic fluid color
        temp = self._displayed_temp
        if temp < 15.0:
            fluid_color = QColor(COLOR_CYAN)
        elif temp < 30.0:
            fluid_color = QColor(COLOR_PRIMARY_BLUE)
        elif temp < 36.0:
            fluid_color = QColor(COLOR_WARNING)
        else:
            fluid_color = QColor(COLOR_CRITICAL)

        # 1. Glass Tube Background & Housing
        p.setBrush(QColor("#F1F5F9"))
        p.setPen(QPen(QColor("#CBD5E1"), 2.0))
        tube_path = QPainterPath()
        tube_path.moveTo(cx - stem_w / 2.0, stem_top)
        tube_path.arcTo(QRectF(cx - stem_w / 2.0, stem_top - stem_w / 2.0, stem_w, stem_w), 180, -180)
        tube_path.lineTo(cx + stem_w / 2.0, stem_bottom)
        tube_path.lineTo(cx - stem_w / 2.0, stem_bottom)
        tube_path.closeSubpath()
        p.drawPath(tube_path)

        # 2. Glass Bulb Background
        p.drawEllipse(QPointF(cx, bulb_cy), bulb_r, bulb_r)

        # 3. Fluid Column Fill (-10 to 50 C scale)
        norm_temp = max(0.0, min(1.0, (temp + 10.0) / 60.0))
        fluid_top = stem_bottom - norm_temp * stem_h

        fluid_path = QPainterPath()
        fluid_path.moveTo(cx - stem_w / 2.0 + 2, stem_bottom)
        fluid_path.lineTo(cx - stem_w / 2.0 + 2, fluid_top)
        fluid_path.lineTo(cx + stem_w / 2.0 - 2, fluid_top)
        fluid_path.lineTo(cx + stem_w / 2.0 - 2, stem_bottom)
        fluid_path.closeSubpath()

        fluid_grad = QLinearGradient(cx - stem_w / 2.0, 0, cx + stem_w / 2.0, 0)
        fluid_grad.setColorAt(0.0, fluid_color.lighter(110))
        fluid_grad.setColorAt(0.5, fluid_color)
        fluid_grad.setColorAt(1.0, fluid_color.darker(120))
        p.setBrush(fluid_grad)
        p.setPen(Qt.NoPen)
        p.drawPath(fluid_path)

        # Fluid Bulb
        bulb_grad = QRadialGradient(cx - 4, bulb_cy - 4, bulb_r)
        bulb_grad.setColorAt(0.0, fluid_color.lighter(130))
        bulb_grad.setColorAt(0.7, fluid_color)
        bulb_grad.setColorAt(1.0, fluid_color.darker(130))
        p.setBrush(bulb_grad)
        p.drawEllipse(QPointF(cx, bulb_cy), bulb_r - 2, bulb_r - 2)

        # 4. Glass Reflection Highlights
        p.setPen(QPen(QColor(255, 255, 255, 140), 1.5))
        p.drawLine(QPointF(cx - 3, stem_top + 6), QPointF(cx - 3, stem_bottom - 2))
        p.drawArc(QRectF(cx - bulb_r + 5, bulb_cy - bulb_r + 5, bulb_r, bulb_r), 90 * 16, 90 * 16)

        # 5. Graduation Ticks & Labels on Right
        p.setFont(QFont("Segoe UI", 8))
        ticks = [0, 15, 30, 45]
        for t in ticks:
            ny = stem_bottom - ((t + 10.0) / 60.0) * stem_h
            p.setPen(QPen(QColor("#94A3B8"), 1.2))
            p.drawLine(QPointF(cx + stem_w / 2.0 + 2, ny), QPointF(cx + stem_w / 2.0 + 8, ny))
            p.setPen(QColor(COLOR_SECONDARY_TEXT))
            p.drawText(QRectF(cx + stem_w / 2.0 + 12, ny - 7, 30, 14), Qt.AlignLeft, f"{t}°")

        # 6. Heat Waves when temp > 28°C
        if temp > 28.0:
            p.setPen(QPen(QColor(COLOR_WARNING), 1.0))
            for i in range(3):
                wave_x = cx - 10 + i * 10
                wave_y0 = stem_top - 6 - ((self._tick * 15 + i * 8) % 22)
                alpha = max(0, int(180 * (1.0 - (stem_top - wave_y0) / 28.0)))
                wave_col = QColor(COLOR_WARNING)
                wave_col.setAlpha(alpha)
                p.setPen(QPen(wave_col, 1.2))
                
                wave_path = QPainterPath()
                wave_path.moveTo(wave_x, wave_y0)
                wave_path.cubicTo(
                    wave_x + math.sin(self._tick + i) * 4, wave_y0 - 5,
                    wave_x - math.sin(self._tick + i) * 4, wave_y0 - 10,
                    wave_x, wave_y0 - 15
                )
                p.drawPath(wave_path)

        # 7. Big Readout
        p.setFont(QFont("Segoe UI", 14, QFont.Bold))
        p.setPen(fluid_color)
        p.drawText(QRectF(cx + stem_w / 2.0 + 10, bulb_cy - 12, 60, 24), Qt.AlignLeft, f"{temp:.1f}°C")


class WindCompassWidget(QWidget):
    """Rotating wind compass rose with directional airflow streams."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(180, 180)
        self.wind_speed: float = 12.5
        self.wind_direction: float = 135.0
        self._displayed_angle: float = 135.0
        self._airflow_particles: List[Tuple[float, float, float]] = []  # (r, theta, life)
        self._tick: float = 0.0

        for _ in range(12):
            self._airflow_particles.append((random.uniform(25, 75), random.uniform(0, 360), random.random()))

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(35)

    def set_wind(self, speed: float, direction: float):
        self.wind_speed = speed
        self.wind_direction = direction

    def _animate(self):
        self._tick += 0.05
        # Angular interpolation
        diff = (self.wind_direction - self._displayed_angle + 180) % 360 - 180
        if abs(diff) > 0.1:
            self._displayed_angle += diff * 0.12
        
        # Advance airflow particles along the wind vector
        speed_factor = max(0.5, self.wind_speed / 10.0)
        updated = []
        for r, theta, life in self._airflow_particles:
            life += 0.03 * speed_factor
            theta += (self.wind_speed * 0.15)
            if life >= 1.0:
                updated.append((random.uniform(25, 75), self.wind_direction + random.uniform(-40, 40), 0.0))
            else:
                updated.append((r, theta, life))
        self._airflow_particles = updated
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        radius = min(w, h) / 2.0 - 14

        # Compass Outer Ring
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 2.0))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        # Secondary bezel ring
        p.setPen(QPen(QColor("#E2E8F0"), 1.0))
        p.drawEllipse(QPointF(cx, cy), radius - 10, radius - 10)

        # Cardinal Points
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        cardinals = [("N", 0, COLOR_CRITICAL), ("E", 90, COLOR_MAIN_TEXT), ("S", 180, COLOR_MAIN_TEXT), ("W", 270, COLOR_MAIN_TEXT)]
        for name, deg, col in cardinals:
            rad = math.radians(deg - 90)
            tx = cx + (radius - 18) * math.cos(rad)
            ty = cy + (radius - 18) * math.sin(rad)
            p.setPen(QColor(col))
            p.drawText(QRectF(tx - 10, ty - 8, 20, 16), Qt.AlignCenter, name)

        # Dial Ticks
        p.setPen(QPen(QColor("#CBD5E1"), 1.0))
        for deg in range(0, 360, 30):
            rad = math.radians(deg - 90)
            p1 = QPointF(cx + (radius - 8) * math.cos(rad), cy + (radius - 8) * math.sin(rad))
            p2 = QPointF(cx + radius * math.cos(rad), cy + radius * math.sin(rad))
            p.drawLine(p1, p2)

        # Airflow streak particles
        for r, theta, life in self._airflow_particles:
            rad = math.radians(theta - 90)
            px = cx + r * math.cos(rad)
            py = cy + r * math.sin(rad)
            alpha = int(180 * math.sin(life * math.pi))
            col = QColor(COLOR_CYAN)
            col.setAlpha(alpha)
            p.setPen(Qt.NoPen)
            p.setBrush(col)
            p.drawEllipse(QPointF(px, py), 2.2, 2.2)

        # Rotating Wind Needle
        p.save()
        p.translate(cx, cy)
        p.rotate(self._displayed_angle)

        needle_len = radius - 24

        # North (Arrowhead pointing wind direction)
        north_needle = QPainterPath()
        north_needle.moveTo(0, -needle_len)
        north_needle.lineTo(-6, -4)
        north_needle.lineTo(0, 0)
        north_needle.closeSubpath()
        p.fillPath(north_needle, QColor(COLOR_CRITICAL))

        north_shade = QPainterPath()
        north_shade.moveTo(0, -needle_len)
        north_shade.lineTo(6, -4)
        north_shade.lineTo(0, 0)
        north_shade.closeSubpath()
        p.fillPath(north_shade, QColor("#B91C1C"))

        # South Tail
        south_needle = QPainterPath()
        south_needle.moveTo(0, needle_len * 0.7)
        south_needle.lineTo(-5, 2)
        south_needle.lineTo(0, 0)
        south_needle.closeSubpath()
        p.fillPath(south_needle, QColor("#94A3B8"))

        south_shade = QPainterPath()
        south_shade.moveTo(0, needle_len * 0.7)
        south_shade.lineTo(5, 2)
        south_shade.lineTo(0, 0)
        south_shade.closeSubpath()
        p.fillPath(south_shade, QColor("#64748B"))

        p.restore()

        # Center Bearing Cap
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(COLOR_PRIMARY_BLUE), 2.5))
        p.drawEllipse(QPointF(cx, cy), 16, 16)

        # Center Speed Readout
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(COLOR_PRIMARY_BLUE))
        p.drawText(QRectF(cx - 20, cy - 8, 40, 16), Qt.AlignCenter, f"{int(self.wind_speed)}")


class RainfallWidget(QWidget):
    """Falling animated water droplets with dynamic rain intensity."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(140, 180)
        self.rain_rate: float = 0.0
        self.rain_daily: float = 2.4
        self._drops: List[List[float]] = []  # [x, y, speed, len]
        self._splashes: List[List[float]] = []  # [x, y, r, alpha]

        for _ in range(25):
            self._drops.append([random.uniform(10, 130), random.uniform(0, 180), random.uniform(3, 7), random.uniform(6, 12)])

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(30)

    def set_rain(self, rate: float, daily: float):
        self.rain_rate = rate
        self.rain_daily = daily

    def _animate(self):
        w = max(100, self.width())
        h = max(100, self.height())
        ground_y = h - 25

        # Speed proportional to rain rate (with minimum visual trickle if raining)
        mult = max(0.8, min(self.rain_rate * 1.5, 4.0)) if self.rain_rate > 0.0 else 0.4

        for d in self._drops:
            d[1] += d[2] * mult
            if d[1] >= ground_y:
                if self.rain_rate > 0.1:
                    self._splashes.append([d[0], ground_y, 1.0, 180.0])
                d[1] = random.uniform(-20, 0)
                d[0] = random.uniform(10, w - 10)

        # Animate ripples / splashes
        alive_splashes = []
        for s in self._splashes:
            s[2] += 0.8
            s[3] -= 15.0
            if s[3] > 0:
                alive_splashes.append(s)
        self._splashes = alive_splashes
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        ground_y = h - 25

        # Subtle cloud sky background
        sky = QLinearGradient(0, 0, 0, ground_y)
        sky.setColorAt(0.0, QColor("#F1F5F9"))
        sky.setColorAt(1.0, QColor("#E2E8F0"))
        p.fillRect(QRectF(0, 0, w, ground_y), sky)

        # Ground accumulation puddle
        puddle = QLinearGradient(0, ground_y, 0, h)
        puddle.setColorAt(0.0, QColor(COLOR_CYAN).lighter(120))
        puddle.setColorAt(1.0, QColor(COLOR_PRIMARY_BLUE))
        p.fillRect(QRectF(0, ground_y, w, h - ground_y), puddle)

        # Falling rain drops
        p.setPen(QPen(QColor(6, 182, 212, 190), 1.8, Qt.SolidLine, Qt.RoundCap))
        for x, y, speed, length in self._drops:
            # Slight wind slant
            p.drawLine(QPointF(x, y), QPointF(x - 2, y + length))

        # Splashes
        for sx, sy, sr, sa in self._splashes:
            col = QColor(COLOR_CYAN)
            col.setAlpha(int(sa))
            p.setPen(QPen(col, 1.2))
            p.setBrush(Qt.NoPen)
            p.drawEllipse(QPointF(sx, sy), sr * 1.5, sr * 0.5)

        # Readout text
        p.setFont(QFont("Segoe UI", 10, QFont.Bold))
        p.setPen(QColor("#FFFFFF"))
        p.drawText(QRectF(10, ground_y + 4, w - 20, 18), Qt.AlignCenter, f"{self.rain_daily:.1f} mm total")


class PressureGaugeWidget(QWidget):
    """Circular aneroid barometric dial with calibrated arc zones and moving needle."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(180, 180)
        self.pressure: float = 1012.8
        self._displayed_p: float = 1012.8

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(40)

    def set_pressure(self, press: float):
        self.pressure = press

    def _animate(self):
        diff = self.pressure - self._displayed_p
        if abs(diff) > 0.05:
            self._displayed_p += diff * 0.1
            self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        radius = min(w, h) / 2.0 - 12

        # Outer Bezel
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 2.0))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        # Scale range: 970 hPa to 1040 hPa spanning 240 degrees (from 150 deg to 390 deg)
        start_angle = 150.0
        total_span = 240.0
        p_min, p_max = 970.0, 1040.0

        # Calibrated colored arcs (Stormy, Rain, Change, Fair, Dry)
        arc_rect = QRectF(cx - radius + 8, cy - radius + 8, (radius - 8) * 2, (radius - 8) * 2)
        
        # Draw ticks and graduations
        p.setFont(QFont("Segoe UI", 7, QFont.Bold))
        for val in range(970, 1045, 10):
            norm = (val - p_min) / (p_max - p_min)
            ang_deg = start_angle + norm * total_span
            rad = math.radians(ang_deg)

            r1 = radius - 8
            r2 = radius - 16 if val % 20 == 0 else radius - 12
            p1 = QPointF(cx + r1 * math.cos(rad), cy + r1 * math.sin(rad))
            p2 = QPointF(cx + r2 * math.cos(rad), cy + r2 * math.sin(rad))

            p.setPen(QPen(QColor(COLOR_NAVY if val % 20 == 0 else "#94A3B8"), 1.5))
            p.drawLine(p1, p2)

            if val in (980, 1000, 1020, 1040):
                r_txt = radius - 26
                tx = cx + r_txt * math.cos(rad)
                ty = cy + r_txt * math.sin(rad)
                p.setPen(QColor(COLOR_SECONDARY_TEXT))
                p.drawText(QRectF(tx - 15, ty - 7, 30, 14), Qt.AlignCenter, str(val))

        # Needle Rotation
        norm_val = max(0.0, min(1.0, (self._displayed_p - p_min) / (p_max - p_min)))
        needle_deg = start_angle + norm_val * total_span
        needle_rad = math.radians(needle_deg)

        needle_len = radius - 18
        nx = cx + needle_len * math.cos(needle_rad)
        ny = cy + needle_len * math.sin(needle_rad)

        p.setPen(QPen(QColor(COLOR_CRITICAL), 2.2, Qt.SolidLine, Qt.RoundCap))
        p.drawLine(QPointF(cx, cy), QPointF(nx, ny))

        # Center metallic spindle
        spindle = QRadialGradient(cx - 2, cy - 2, 8)
        spindle.setColorAt(0.0, QColor("#F8FAFC"))
        spindle.setColorAt(1.0, QColor("#64748B"))
        p.setBrush(spindle)
        p.setPen(QPen(QColor(COLOR_NAVY), 1.5))
        p.drawEllipse(QPointF(cx, cy), 8, 8)

        # Bottom Digital Readout
        p.setFont(QFont("Segoe UI", 11, QFont.Bold))
        p.setPen(QColor(COLOR_NAVY))
        p.drawText(QRectF(cx - 45, cy + radius * 0.4, 90, 20), Qt.AlignCenter, f"{self._displayed_p:.1f} hPa")


class HumidityWaveWidget(QWidget):
    """Circular gauge with animated liquid water-wave sloshing."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(160, 160)
        self.humidity: float = 68.0
        self._displayed_h: float = 68.0
        self._phase: float = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(35)

    def set_humidity(self, hum: float):
        self.humidity = hum

    def _animate(self):
        self._phase += 0.08
        diff = self.humidity - self._displayed_h
        if abs(diff) > 0.1:
            self._displayed_h += diff * 0.1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        radius = min(w, h) / 2.0 - 10

        # Circular clip path for the liquid
        clip_path = QPainterPath()
        clip_path.addEllipse(QPointF(cx, cy), radius, radius)

        # Outer Ring Border
        p.setBrush(QColor("#FFFFFF"))
        p.setPen(QPen(QColor(COLOR_CARD_BORDER), 2.0))
        p.drawEllipse(QPointF(cx, cy), radius, radius)

        p.save()
        p.setClipPath(clip_path)

        # Water level height
        norm = max(0.0, min(1.0, self._displayed_h / 100.0))
        water_y = (cy + radius) - norm * (radius * 2.0)

        # Draw sine wave
        wave_path = QPainterPath()
        wave_path.moveTo(cx - radius - 5, cy + radius + 5)
        wave_path.lineTo(cx - radius - 5, water_y)

        steps = 40
        for i in range(steps + 1):
            wx = (cx - radius) + i * (radius * 2.0 / steps)
            wy = water_y + math.sin(self._phase + i * 0.3) * 4.5
            wave_path.lineTo(wx, wy)

        wave_path.lineTo(cx + radius + 5, cy + radius + 5)
        wave_path.closeSubpath()

        wave_grad = QLinearGradient(0, water_y, 0, cy + radius)
        wave_grad.setColorAt(0.0, QColor(COLOR_CYAN))
        wave_grad.setColorAt(1.0, QColor(COLOR_PRIMARY_BLUE))
        p.fillPath(wave_path, wave_grad)
        p.restore()

        # Center Readout
        p.setFont(QFont("Segoe UI", 16, QFont.Bold))
        p.setPen(QColor(COLOR_MAIN_TEXT if norm < 0.55 else "#FFFFFF"))
        p.drawText(QRectF(cx - 40, cy - 14, 80, 28), Qt.AlignCenter, f"{int(self._displayed_h)}%")


class SolarRadiationWidget(QWidget):
    """Radiant animated sun with glowing corona and rotating solar rays."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(160, 160)
        self.radiation: float = 785.0
        self.uv_index: float = 6.4
        self._displayed_rad: float = 785.0
        self._angle: float = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(40)

    def set_solar(self, rad: float, uv: float):
        self.radiation = rad
        self.uv_index = uv

    def _animate(self):
        self._angle = (self._angle + 0.8) % 360.0
        diff = self.radiation - self._displayed_rad
        if abs(diff) > 0.5:
            self._displayed_rad += diff * 0.1
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0
        sun_r = 30.0

        # Outer glowing corona
        corona = QRadialGradient(cx, cy, 65)
        corona.setColorAt(0.0, QColor(245, 158, 11, 140))
        corona.setColorAt(0.5, QColor(253, 230, 138, 60))
        corona.setColorAt(1.0, QColor(255, 255, 255, 0))
        p.setBrush(corona)
        p.setPen(Qt.NoPen)
        p.drawEllipse(QPointF(cx, cy), 65, 65)

        # Rotating Solar Flare Rays
        p.save()
        p.translate(cx, cy)
        p.rotate(self._angle)
        num_rays = 12
        for i in range(num_rays):
            p.rotate(360.0 / num_rays)
            p.setPen(QPen(QColor("#F59E0B"), 2.2, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(0, -sun_r - 4), QPointF(0, -sun_r - 14))
        p.restore()

        # Sun Core
        core = QRadialGradient(cx - 6, cy - 6, sun_r)
        core.setColorAt(0.0, QColor("#FEF08A"))
        core.setColorAt(0.7, QColor("#F59E0B"))
        core.setColorAt(1.0, QColor("#D97706"))
        p.setBrush(core)
        p.setPen(QPen(QColor("#B45309"), 1.0))
        p.drawEllipse(QPointF(cx, cy), sun_r, sun_r)

        # Numeric Readout
        p.setFont(QFont("Segoe UI", 12, QFont.Bold))
        p.setPen(QColor(COLOR_NAVY))
        p.drawText(QRectF(cx - 50, cy + 38, 100, 20), Qt.AlignCenter, f"{int(self._displayed_rad)} W/m²")

        # UV Badge
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(COLOR_WARNING))
        p.drawText(QRectF(cx - 40, cy + 56, 80, 18), Qt.AlignCenter, f"UV Index {self.uv_index:.1f}")
