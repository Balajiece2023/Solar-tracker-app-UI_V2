"""Full-screen living environmental background canvas reacting to scenario transitions.

Faithfully implements the organic, natural, illustrated weather aesthetics
from the reference guide:
- Volumetric, puffy cumulus cloud banks with two-tone sunlit/shadowed shading (united organic paths, no flat geometric ellipses)
- Aerodynamic sweeping wind breeze currents and tumbling airborne foliage/leaves (no rigid sine waves)
- Angled, speed-blurred rain curtains with ground splash crowns and atmospheric rain haze
- Multi-branching electric lightning with plasma corona and ambient cloud illumination
- Brilliant golden sun with fanning crepuscular sunbeam light shafts
- Gentle drifting snowflakes with flutter physics during cold scenarios
- Atmospheric heat haze mirage waves and low-visibility fog mist
- Sloshing flood waters with frothing foam crests during flood conditions
"""

import math
import random
from typing import List, Dict, Any
from PySide6.QtCore import Qt, QTimer, QRectF, QPointF
from PySide6.QtGui import (
    QPainter,
    QColor,
    QLinearGradient,
    QRadialGradient,
    QPainterPath,
    QPen,
    QBrush,
    QFont,
)
from PySide6.QtWidgets import QWidget
from scenario_engine.scenario_state import ScenarioCompositeState, AtmosphereStyle
from scenario_engine.scenario_manager import scenario_manager
from ui.themes.theme_manager import theme_manager


class FullScreenScenarioBackground(QWidget):
    """
    Full-Screen Living Environmental Background Canvas:
    - Renders natural, illustrative atmospheric transitions inspired by nature
    - Reacts in real time to the 21 scenario engine states
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_TransparentForMouseEvents, True)

        self._scenario_state: ScenarioCompositeState = scenario_manager.current_state

        # Particle Systems
        self._clouds: List[Dict[str, Any]] = []
        self._wind_currents: List[Dict[str, Any]] = []
        self._wind_leaves: List[Dict[str, Any]] = []
        self._rain_particles: List[Dict[str, Any]] = []
        self._splash_particles: List[Dict[str, Any]] = []
        self._snow_particles: List[Dict[str, Any]] = []
        self._heat_waves: List[Dict[str, Any]] = []
        self._stars: List[Dict[str, Any]] = []
        self._cyclone_debris: List[Dict[str, Any]] = []

        # Lightning State
        self._lightning_flash: float = 0.0
        self._lightning_trunk: List[QPointF] = []
        self._lightning_branches: List[List[QPointF]] = []

        # Cyclone vortex rotation
        self._cyclone_angle: float = 0.0
        self._animation_phase: float = 0.0

        self._init_particles()

        # 40 fps smooth animation loop
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(25)

        scenario_manager.scenario_changed.connect(self._on_scenario_changed)
        theme_manager.theme_changed.connect(self._on_theme_changed)

    def _on_theme_changed(self, theme):
        self.update()

    def _init_particles(self):
        random.seed(42)

        # -------------------------------------------------------------
        # 1. Volumetric Cumulus Cloud Templates (Organic United Shapes)
        # -------------------------------------------------------------
        def build_cumulus_path(lobes):
            """Takes list of (dx, dy, rx, ry) and merges into a seamless organic cloud outline."""
            united = QPainterPath()
            for dx, dy, rx, ry in lobes:
                p = QPainterPath()
                p.addEllipse(QPointF(dx, dy), rx, ry)
                united = united.united(p)
            return united

        # Template A: Classic Cauliflower Cumulus
        lobes_a = [
            (-70, 10, 42, 24), (-25, 14, 52, 28), (25, 14, 52, 28), (70, 10, 42, 24),
            (-45, -10, 48, 38), (0, -22, 62, 50), (45, -12, 50, 40),
            (-15, -44, 40, 34), (18, -40, 44, 36)
        ]
        top_lobes_a = [
            (-45, -10, 40, 32), (0, -22, 52, 42), (45, -12, 42, 34),
            (-15, -44, 34, 28), (18, -40, 36, 30)
        ]

        # Template B: Elongated Multi-Crown Cumulus
        lobes_b = [
            (-95, 12, 44, 25), (-50, 15, 52, 28), (0, 14, 56, 30), (50, 14, 50, 28), (95, 10, 42, 24),
            (-65, -8, 48, 38), (-20, -20, 54, 44), (25, -24, 58, 46), (65, -10, 46, 36),
            (-35, -42, 38, 32), (10, -46, 44, 36), (45, -40, 36, 30)
        ]
        top_lobes_b = [
            (-65, -8, 40, 32), (-20, -20, 46, 36), (25, -24, 48, 38), (65, -10, 38, 30),
            (-35, -42, 32, 26), (10, -46, 36, 30), (45, -40, 30, 24)
        ]

        # Template C: Compact Puffy Cloudlet
        lobes_c = [
            (-42, 10, 36, 22), (0, 12, 44, 26), (42, 10, 36, 22),
            (-20, -8, 40, 34), (15, -10, 42, 36), (0, -30, 38, 32)
        ]
        top_lobes_c = [
            (-20, -8, 34, 28), (15, -10, 36, 30), (0, -30, 32, 26)
        ]

        templates = [
            (build_cumulus_path(lobes_a), build_cumulus_path(top_lobes_a), 170.0),
            (build_cumulus_path(lobes_b), build_cumulus_path(top_lobes_b), 220.0),
            (build_cumulus_path(lobes_c), build_cumulus_path(top_lobes_c), 110.0),
        ]

        self._clouds = []
        # 10 clouds in upper sky
        for i in range(10):
            body_path, top_path, base_width = templates[i % len(templates)]
            layer = 0 if i < 5 else 1
            scale = random.uniform(1.1, 1.5) if layer == 0 else random.uniform(0.75, 1.15)
            self._clouds.append({
                "x": random.uniform(-100, 1920),
                "y": random.uniform(25, 110) if layer == 0 else random.uniform(60, 170),
                "speed": random.uniform(0.10, 0.22) if layer == 0 else random.uniform(0.24, 0.45),
                "scale": scale,
                "layer": layer,
                "base_width": base_width * scale,
                "body_path": body_path,
                "top_path": top_path,
                "alpha": random.uniform(0.85, 0.98),
            })

        # -------------------------------------------------------------
        # 2. Sweeping Aerodynamic Wind Streams & Tumbling Leaves
        # -------------------------------------------------------------
        self._wind_currents = [
            {
                "x": random.uniform(-300, 1920),
                "y": random.uniform(50, 750),
                "len": random.uniform(280, 520),
                "speed": random.uniform(7.0, 15.0),
                "arc_amp": random.uniform(14.0, 32.0),
                "phase": random.uniform(0, math.pi * 2),
                "thickness": random.uniform(1.8, 3.2),
                "alpha": random.randint(45, 120),
                "has_curl": (i % 3 == 0),
            }
            for i in range(20)
        ]

        leaf_colors = [
            QColor("#10B981"),  # Fresh green
            QColor("#059669"),  # Emerald
            QColor("#F59E0B"),  # Golden autumn
            QColor("#D97706"),  # Warm amber
            QColor("#84CC16"),  # Spring lime
        ]
        self._wind_leaves = [
            {
                "x": random.uniform(-100, 1920),
                "y": random.uniform(60, 780),
                "speed_x": random.uniform(5.5, 12.0),
                "speed_y_phase": random.uniform(0, math.pi * 2),
                "angle": random.uniform(0, 360),
                "spin": random.uniform(2.5, 6.5) * (1 if random.random() > 0.5 else -1),
                "size": random.uniform(9.0, 16.0),
                "color": random.choice(leaf_colors),
            }
            for _ in range(24)
        ]

        # -------------------------------------------------------------
        # 3. Slanted Rain Droplets & Splash Crowns
        # -------------------------------------------------------------
        self._rain_particles = [
            {
                "x": random.uniform(0, 1920),
                "y": random.uniform(-100, 1080),
                "len": random.uniform(28, 56),
                "speed": random.uniform(18.0, 34.0),
                "layer": random.choice([0, 1, 2]),
                "alpha": random.randint(90, 220),
            }
            for _ in range(200)
        ]

        self._splash_particles = [
            {
                "x": random.uniform(0, 1920),
                "y": random.uniform(680, 1000),
                "radius": random.uniform(2, 6),
                "max_radius": random.uniform(14, 26),
                "alpha": random.randint(70, 160),
            }
            for _ in range(35)
        ]

        # -------------------------------------------------------------
        # 4. Soft Drifting Snowflakes (Cold / Snowy Scenario)
        # -------------------------------------------------------------
        self._snow_particles = [
            {
                "x": random.uniform(0, 1920),
                "y": random.uniform(-50, 1080),
                "r": random.uniform(1.6, 4.2),
                "speed_y": random.uniform(1.2, 2.8),
                "drift_phase": random.uniform(0, math.pi * 2),
                "alpha": random.randint(110, 230),
            }
            for _ in range(75)
        ]

        # -------------------------------------------------------------
        # 5. Celestial Stars (Night Scenario)
        # -------------------------------------------------------------
        self._stars = [
            {
                "x": random.uniform(0, 1920),
                "y": random.uniform(10, 480),
                "r": random.uniform(1.0, 2.6),
                "alpha": random.randint(90, 240),
                "twinkle_speed": random.uniform(0.04, 0.12),
            }
            for _ in range(65)
        ]

        # -------------------------------------------------------------
        # 6. Heat Shimmer Waves (High Temp / Dry Scenario)
        # -------------------------------------------------------------
        self._heat_waves = [
            {
                "x": random.uniform(0, 1920),
                "y": random.uniform(650, 1000),
                "h": random.uniform(50, 120),
                "phase": random.uniform(0, math.pi * 2),
                "speed": random.uniform(0.08, 0.16),
            }
            for _ in range(18)
        ]

        # -------------------------------------------------------------
        # 7. Orbiting Cyclone Tornado Debris (Matching reference tornado)
        # -------------------------------------------------------------
        self._cyclone_debris = [
            {
                "angle": random.uniform(0, math.pi * 2),
                "speed": random.uniform(0.04, 0.12),
                "height_frac": random.uniform(0.12, 0.88),
                "radius_mult": random.uniform(0.65, 1.45),
                "size": random.uniform(2.5, 5.5),
                "color": random.choice([
                    QColor("#0F172A"),
                    QColor("#1E293B"),
                    QColor("#EA580C"),
                    QColor("#F59E0B"),
                    QColor("#334155"),
                ]),
            }
            for _ in range(40)
        ]

    def _on_scenario_changed(self, state: ScenarioCompositeState):
        self._scenario_state = state
        self.update()

    def _on_tick(self):
        self._animation_phase += 0.05
        atmo = self._scenario_state.atmosphere
        w = float(self.width() or 1366)
        h = float(self.height() or 768)

        # 1. Animate Volumetric Cumulus Clouds
        cloud_spd_mult = atmo.clouds_speed if atmo.clouds_visible else 0.2
        if atmo.wind_particles_active or atmo.wind_waves_active:
            cloud_spd_mult *= 2.0
        for cl in self._clouds:
            cl["x"] += cl["speed"] * cloud_spd_mult
            if cl["x"] > w + cl["base_width"]:
                cl["x"] = -cl["base_width"]
                cl["y"] = random.uniform(25, 140)

        # 2. Animate Sweeping Wind Currents & Tumbling Leaves
        speed_factor = atmo.wind_speed_factor if (atmo.wind_particles_active or atmo.wind_waves_active) else 0.8
        for wind in self._wind_currents:
            wind["x"] += wind["speed"] * speed_factor
            wind["phase"] += 0.06
            if wind["x"] > w + wind["len"] + 80:
                wind["x"] = -wind["len"] - 80
                wind["y"] = random.uniform(40, h - 80)

        if atmo.wind_particles_active or atmo.wind_waves_active:
            for leaf in self._wind_leaves:
                leaf["x"] += leaf["speed_x"] * speed_factor * 1.3
                leaf["speed_y_phase"] += 0.08
                leaf["y"] += math.sin(leaf["speed_y_phase"]) * 1.5
                leaf["angle"] += leaf["spin"] * speed_factor
                if leaf["x"] > w + 40:
                    leaf["x"] = -40
                    leaf["y"] = random.uniform(50, h - 120)

        # 3. Animate Rain Droplets & Ground Splashes
        if atmo.rain_active or atmo.heavy_rain_active:
            rain_spd_boost = 1.6 if atmo.heavy_rain_active else 1.0
            wind_slant = 0.30 if (atmo.wind_particles_active or atmo.wind_waves_active) else 0.15
            for r in self._rain_particles:
                r["y"] += r["speed"] * rain_spd_boost
                r["x"] -= r["speed"] * wind_slant
                if r["y"] > h - 30:
                    r["y"] = random.uniform(-60, 0)
                    r["x"] = random.uniform(0, w + 200)

            for s in self._splash_particles:
                s["radius"] += 0.9
                s["alpha"] = max(0, s["alpha"] - 6)
                if s["radius"] > s["max_radius"] or s["alpha"] <= 0:
                    s["radius"] = 2.0
                    s["alpha"] = random.randint(80, 160)
                    s["x"] = random.uniform(20, w - 20)
                    s["y"] = random.uniform(h - 240, h - 20)

        # 4. Animate Drifting Snowflakes
        if atmo.name.lower() in ("cold", "frost"):
            for sn in self._snow_particles:
                sn["y"] += sn["speed_y"]
                sn["drift_phase"] += 0.05
                sn["x"] += math.sin(sn["drift_phase"]) * 1.2
                if sn["y"] > h:
                    sn["y"] = -10
                    sn["x"] = random.uniform(0, w)

        # 5. Animate Cyclone Vortex & Orbiting Debris
        if atmo.cyclone_active:
            self._cyclone_angle += 2.8
            for deb in self._cyclone_debris:
                deb["angle"] += deb["speed"]

        # 6. Animate Dynamic Branching Lightning Strikes
        if atmo.lightning_active or atmo.cyclone_active:
            if self._lightning_flash > 0:
                self._lightning_flash = max(0.0, self._lightning_flash - 0.12)
            elif random.random() < 0.03:
                self._lightning_flash = 1.0
                self._generate_branching_lightning(w, h)

        self.update()

    def _generate_branching_lightning(self, w: float, h: float):
        """Generates realistic multi-forked branching lightning bolts."""
        start_x = random.uniform(w * 0.25, w * 0.65)
        start_y = 20.0
        trunk = [QPointF(start_x, start_y)]
        branches = []

        cur_x = start_x
        cur_y = start_y
        steps = random.randint(10, 15)
        dy = (h * 0.58) / steps

        for step in range(steps):
            cur_y += dy + random.uniform(-4, 8)
            cur_x += random.uniform(-28, 28)
            pt = QPointF(cur_x, cur_y)
            trunk.append(pt)

            if step in (3, 7, 10) and random.random() < 0.85:
                branch = [pt]
                bx, by = cur_x, cur_y
                branch_len = random.randint(4, 7)
                fork_dir = 1.0 if random.random() > 0.5 else -1.0
                for _ in range(branch_len):
                    by += dy * 0.70 + random.uniform(-4, 6)
                    bx += fork_dir * random.uniform(16, 34) + random.uniform(-8, 8)
                    branch.append(QPointF(bx, by))
                branches.append(branch)

        self._lightning_trunk = trunk
        self._lightning_branches = branches

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        w = float(self.width())
        h = float(self.height())
        atmo = self._scenario_state.atmosphere

        # -------------------------------------------------------------
        # 1. Sky Dome Atmospheric Background Gradient (Scenario Driven)
        # -------------------------------------------------------------
        sky_grad = QLinearGradient(0, 0, 0, h)
        name_l = atmo.name.lower()

        if atmo.cyclone_active:
            sky_grad.setColorAt(0.0, QColor("#090514"))
            sky_grad.setColorAt(0.45, QColor("#1E1338"))
            sky_grad.setColorAt(1.0, QColor("#0B071B"))
        elif atmo.heavy_rain_active or atmo.lightning_active:
            sky_grad.setColorAt(0.0, QColor("#0F172A"))
            sky_grad.setColorAt(0.50, QColor("#1E293B"))
            sky_grad.setColorAt(1.0, QColor("#090D16"))
        elif atmo.rain_active:
            sky_grad.setColorAt(0.0, QColor("#334155"))
            sky_grad.setColorAt(0.50, QColor("#475569"))
            sky_grad.setColorAt(1.0, QColor("#64748B"))
        elif atmo.flood_active:
            sky_grad.setColorAt(0.0, QColor("#0F172A"))
            sky_grad.setColorAt(0.50, QColor("#1E293B"))
            sky_grad.setColorAt(1.0, QColor("#0E232E"))
        elif name_l in ("cold", "frost"):
            sky_grad.setColorAt(0.0, QColor("#0284C7"))
            sky_grad.setColorAt(0.55, QColor("#7DD3FC"))
            sky_grad.setColorAt(1.0, QColor("#E0F2FE"))
        elif atmo.heat_waves_active or "dry" in name_l:
            sky_grad.setColorAt(0.0, QColor("#EA580C"))
            sky_grad.setColorAt(0.45, QColor("#F59E0B"))
            sky_grad.setColorAt(0.85, QColor("#FEF08A"))
            sky_grad.setColorAt(1.0, QColor("#78350F"))
        elif atmo.stars_visible:
            sky_grad.setColorAt(0.0, QColor("#030712"))
            sky_grad.setColorAt(0.55, QColor("#0F172A"))
            sky_grad.setColorAt(1.0, QColor("#020617"))
        elif "cloud" in name_l or "low_solar" in name_l:
            sky_grad.setColorAt(0.0, QColor("#64748B"))
            sky_grad.setColorAt(0.55, QColor("#94A3B8"))
            sky_grad.setColorAt(1.0, QColor("#CBD5E1"))
        else:  # Bright Sunny / Normal Sunny (Matching 'Sunny' in reference guide)
            sky_grad.setColorAt(0.0, QColor("#0284C7"))
            sky_grad.setColorAt(0.45, QColor("#38BDF8"))
            sky_grad.setColorAt(0.85, QColor("#BAE6FD"))
            sky_grad.setColorAt(1.0, QColor("#E0F2FE"))

        p.fillRect(QRectF(0, 0, w, h), sky_grad)

        # Ambient Lightning Sky Flash
        if (atmo.lightning_active or atmo.cyclone_active) and self._lightning_flash > 0.05:
            flash_alpha = int(150 * self._lightning_flash)
            p.fillRect(QRectF(0, 0, w, h), QColor(224, 242, 254, flash_alpha))
            self._draw_branching_lightning(p, self._lightning_flash)

        # -------------------------------------------------------------
        # 2. Celestial Stars & Moon in Night Mode
        # -------------------------------------------------------------
        if atmo.stars_visible:
            self._draw_stars_and_moon(p, w, h, atmo)

        # -------------------------------------------------------------
        # 3. Radiant Sun with Crepuscular Sunbeams (Sunny / Dry Scenario)
        # -------------------------------------------------------------
        if atmo.sun_visible and not atmo.stars_visible and not atmo.heavy_rain_active and not atmo.cyclone_active:
            self._draw_radiant_sun_and_crepuscular_rays(p, w, h, atmo)

        # -------------------------------------------------------------
        # 4. Swirling Cyclone Tornado Funnel Vortex (Matching media_1795853915379_745e9511.jpg)
        # -------------------------------------------------------------
        if atmo.cyclone_active:
            self._draw_tornado_cyclone_funnel(p, w, h)

        # -------------------------------------------------------------
        # 5. Volumetric Billowy Cumulus Clouds (United Organic Formations)
        # -------------------------------------------------------------
        if atmo.clouds_visible and not atmo.cyclone_active:
            self._draw_volumetric_cumulus_clouds(p, w, h, atmo)

        # -------------------------------------------------------------
        # 6. Sweeping Aerodynamic Wind Streams & Tumbling Leaf Particles
        # -------------------------------------------------------------
        if atmo.wind_particles_active or atmo.wind_waves_active:
            self._draw_aerodynamic_wind_and_leaves(p, w, h, atmo)

        # -------------------------------------------------------------
        # 7. Storm Vegetation & Downward Outflow Sheer Vectors
        #    (Matching media_1795853810874_2030c73f.jpg & media_1795854162364_720b965f.jpg)
        # -------------------------------------------------------------
        if atmo.heavy_rain_active or atmo.cyclone_active or (atmo.wind_particles_active and atmo.rain_active):
            self._draw_storm_vegetation_and_outflow(p, w, h, atmo)

        # -------------------------------------------------------------
        # 8. Precipitation, Splash Crowns & Atmospheric Rain Veils
        # -------------------------------------------------------------
        if atmo.rain_active or atmo.heavy_rain_active:
            self._draw_precipitation_system(p, w, h, atmo)

        # -------------------------------------------------------------
        # 8. Drifting Snowflakes (Cold / Snowy Scenario)
        # -------------------------------------------------------------
        if atmo.name.lower() in ("cold", "frost"):
            self._draw_snow_particles(p, w, h)

        # -------------------------------------------------------------
        # 9. Atmospheric Heat Haze Shimmer (High Temp / Dry Scenario)
        # -------------------------------------------------------------
        if atmo.heat_waves_active or "dry" in atmo.name.lower():
            self._draw_heat_haze_shimmer(p, w, h)

        # -------------------------------------------------------------
        # 10. Flash Flood Rising Water Submersion (Flooding Scenario)
        # -------------------------------------------------------------
        if atmo.flood_active:
            self._draw_flood_waters(p, w, h, atmo)

        # -------------------------------------------------------------
        # 11. Deep Automotive Bottom Vignette
        # -------------------------------------------------------------
        if not atmo.flood_active:
            vignette = QLinearGradient(0, h - 260, 0, h)
            vignette.setColorAt(0.0, QColor(0, 0, 0, 0))
            vignette.setColorAt(0.65, QColor(10, 25, 38, 140))
            vignette.setColorAt(1.0, QColor(6, 18, 28, 235))
            p.fillRect(QRectF(0, h - 260, w, 260), QBrush(vignette))

    # =========================================================================
    # RENDERERS: ORGANIC NATURAL WEATHER ELEMENTS
    # =========================================================================

    def _draw_volumetric_cumulus_clouds(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """
        Renders authentic volumetric cumulus clouds matching the reference illustration:
        - United organic cauliflower silhouette paths with flat bases
        - Ambient underside shading and bright sunlit upper domes
        - ZERO geometric lines or wireframe circles
        """
        p.save()
        p.setPen(Qt.NoPen)

        is_storm = atmo.heavy_rain_active or atmo.lightning_active or atmo.rain_active
        is_overcast = "cloud" in atmo.name.lower() or "low_solar" in atmo.name.lower()

        # In overcast or storm scenario: draw rolling upper cloud canopy
        if is_overcast or is_storm:
            deck_path = QPainterPath()
            deck_path.moveTo(0, 0)
            deck_path.lineTo(w, 0)
            deck_path.lineTo(w, 130)
            steps = 20
            for i in range(steps, -1, -1):
                ox = (i / float(steps)) * w
                oy = 130 + 18 * math.sin(ox * 0.015 + self._animation_phase * 0.3)
                deck_path.lineTo(ox, oy)
            deck_path.closeSubpath()

            deck_col = QColor("#1E293B") if is_storm else QColor("#94A3B8")
            deck_grad = QLinearGradient(0, 0, 0, 160)
            deck_grad.setColorAt(0.0, QColor(deck_col.red(), deck_col.green(), deck_col.blue(), 200))
            deck_grad.setColorAt(0.7, QColor(deck_col.red(), deck_col.green(), deck_col.blue(), 140))
            deck_grad.setColorAt(1.0, QColor(deck_col.red(), deck_col.green(), deck_col.blue(), 0))
            p.fillPath(deck_path, QBrush(deck_grad))

        # Cloud Palette:
        if is_storm:
            c_top = QColor(148, 163, 184, 220)
            c_mid = QColor(71, 85, 105, 230)
            c_bot = QColor(30, 41, 59, 240)
        elif is_overcast:
            c_top = QColor(255, 255, 255, 230)
            c_mid = QColor(226, 232, 240, 220)
            c_bot = QColor(148, 163, 184, 180)
        else:  # Bright Sunny / Clear Sky (Matching 'Sunny' and 'Cloudy' in reference guide)
            c_top = QColor(255, 255, 255, 250)
            c_mid = QColor(248, 250, 252, 235)
            c_bot = QColor(203, 213, 225, 170)

        # Draw clouds by layer (0: background soft, 1: foreground crisp)
        for layer_target in (0, 1):
            for cl in self._clouds:
                if cl["layer"] != layer_target:
                    continue

                cx = cl["x"]
                cy = cl["y"]
                scale = cl["scale"]
                body_path = cl["body_path"]
                top_path = cl["top_path"]
                alpha = cl["alpha"] * (0.80 if layer_target == 0 else 1.0)

                p.save()
                p.translate(cx, cy)
                p.scale(scale, scale)

                # 1. Main Volumetric Body Fill (Vertical linear gradient with soft shaded base)
                grad = QLinearGradient(0, -50, 0, 25)
                grad.setColorAt(0.0, QColor(c_top.red(), c_top.green(), c_top.blue(), int(c_top.alpha() * alpha)))
                grad.setColorAt(0.50, QColor(c_mid.red(), c_mid.green(), c_mid.blue(), int(c_mid.alpha() * alpha)))
                grad.setColorAt(1.0, QColor(c_bot.red(), c_bot.green(), c_bot.blue(), int(c_bot.alpha() * alpha)))

                p.fillPath(body_path, QBrush(grad))

                # 2. Internal 3D Billow Highlight (Upper cauliflower domes)
                if layer_target == 1 and not is_storm:
                    top_grad = QLinearGradient(0, -45, 0, 5)
                    top_grad.setColorAt(0.0, QColor(255, 255, 255, int(160 * alpha)))
                    top_grad.setColorAt(0.70, QColor(255, 255, 255, int(50 * alpha)))
                    top_grad.setColorAt(1.0, QColor(255, 255, 255, 0))
                    p.fillPath(top_path, QBrush(top_grad))

                p.restore()

        p.restore()

    def _draw_aerodynamic_wind_and_leaves(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """
        Renders sweeping aerodynamic breeze ribbons and tumbling leaves:
        - Smooth cubic Bézier wind current ribbons with alpha-tapered edges
        - Fluttering, rotating leaf particles dancing across the air (matching 'Windy' panel)
        """
        p.save()

        # 1. Sweeping Aerodynamic Breeze Wisps
        for current in self._wind_currents:
            wx = current["x"]
            wy = current["y"]
            wlen = current["len"]
            amp = current["arc_amp"]
            thick = current["thickness"]

            path = QPainterPath()
            path.moveTo(wx, wy)
            cp1 = QPointF(wx + wlen * 0.35, wy - amp * math.sin(current["phase"]))
            cp2 = QPointF(wx + wlen * 0.70, wy + amp * math.cos(current["phase"]))
            end_pt = QPointF(wx + wlen, wy - amp * 0.4)
            path.cubicTo(cp1, cp2, end_pt)

            if current["has_curl"]:
                path.cubicTo(
                    end_pt.x() + 22, end_pt.y() - 12,
                    end_pt.x() + 24, end_pt.y() + 16,
                    end_pt.x() + 8, end_pt.y() + 8
                )

            grad = QLinearGradient(wx, wy, end_pt.x() + 20, wy)
            glow_c = QColor(atmo.accent_glow)
            grad.setColorAt(0.0, QColor(255, 255, 255, 0))
            grad.setColorAt(0.30, QColor(255, 255, 255, current["alpha"]))
            grad.setColorAt(0.75, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), current["alpha"]))
            grad.setColorAt(1.0, QColor(glow_c.red(), glow_c.green(), glow_c.blue(), 0))

            p.setPen(QPen(QBrush(grad), thick, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(path)

        # 2. Tumbling Airborne Foliage / Leaf Particles (as depicted in 'Windy' tree panel)
        for leaf in self._wind_leaves:
            p.save()
            p.translate(leaf["x"], leaf["y"])
            p.rotate(leaf["angle"])

            sz = leaf["size"]
            leaf_path = QPainterPath()
            leaf_path.moveTo(-sz * 0.5, 0)
            leaf_path.cubicTo(-sz * 0.2, -sz * 0.35, sz * 0.2, -sz * 0.35, sz * 0.5, 0)
            leaf_path.cubicTo(sz * 0.2, sz * 0.35, -sz * 0.2, sz * 0.35, -sz * 0.5, 0)
            leaf_path.closeSubpath()

            p.setPen(QPen(QColor(0, 0, 0, 40), 0.8))
            p.setBrush(QBrush(leaf["color"]))
            p.drawPath(leaf_path)

            # Center vein
            p.setPen(QPen(QColor(255, 255, 255, 90), 0.8))
            p.drawLine(QPointF(-sz * 0.4, 0), QPointF(sz * 0.4, 0))

            p.restore()

        p.restore()

    def _draw_precipitation_system(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """
        Renders atmospheric precipitation:
        - Background vertical sheer mist rain curtains
        - Angled speed-blurred rain needles
        - Ground splash impact crowns and expanding oval ripples
        """
        p.save()

        # 1. Distant Atmospheric Rain Veils (Sheer vertical mist bands)
        veil_grad = QLinearGradient(0, 0, 0, h)
        veil_grad.setColorAt(0.0, QColor(186, 230, 253, 0))
        veil_grad.setColorAt(0.35, QColor(148, 163, 184, 30 if not atmo.heavy_rain_active else 65))
        veil_grad.setColorAt(0.75, QColor(148, 163, 184, 45 if not atmo.heavy_rain_active else 90))
        veil_grad.setColorAt(1.0, QColor(186, 230, 253, 0))
        p.fillRect(QRectF(0, 80, w, h - 80), QBrush(veil_grad))

        # 2. Slanted Rain Needle Streaks with Velocity Blur
        wind_slant_x = 7.0 if (atmo.wind_particles_active or atmo.wind_waves_active) else 3.5
        for r in self._rain_particles:
            rx = r["x"] % w
            ry = r["y"]
            rlen = r["len"]
            layer = r["layer"]

            stroke_w = 1.0 if layer == 0 else (1.4 if layer == 1 else 1.8)
            alpha = int(r["alpha"] * (0.6 if layer == 0 else (0.85 if layer == 1 else 1.0)))

            streak_grad = QLinearGradient(rx, ry, rx - wind_slant_x, ry + rlen)
            streak_grad.setColorAt(0.0, QColor(224, 242, 254, 0))
            streak_grad.setColorAt(0.35, QColor(186, 230, 253, alpha))
            streak_grad.setColorAt(1.0, QColor(255, 255, 255, alpha))

            p.setPen(QPen(QBrush(streak_grad), stroke_w, Qt.SolidLine, Qt.RoundCap))
            p.drawLine(QPointF(rx, ry), QPointF(rx - wind_slant_x, ry + rlen))

        # 3. Ground Splash Crowns & Expanding Ripples
        p.setBrush(Qt.NoBrush)
        for s in self._splash_particles:
            splash_pen = QPen(QColor(224, 242, 254, s["alpha"]), 1.2)
            p.setPen(splash_pen)
            p.drawEllipse(QPointF(s["x"], s["y"]), s["radius"], s["radius"] * 0.35)
            if s["radius"] < s["max_radius"] * 0.6:
                p.setPen(QPen(QColor(255, 255, 255, s["alpha"]), 1.5))
                p.drawPoint(QPointF(s["x"] - s["radius"] * 0.5, s["y"] - s["radius"] * 0.7))
                p.drawPoint(QPointF(s["x"] + s["radius"] * 0.5, s["y"] - s["radius"] * 0.6))

        p.restore()

    def _draw_branching_lightning(self, p: QPainter, flash: float):
        """Renders multi-forked branching electric lightning with plasma corona."""
        if not self._lightning_trunk:
            return

        p.save()
        corona_alpha = int(140 * flash)
        core_alpha = int(255 * flash)

        # Pass 1: Outer Plasma Corona Ionization (Violet/Cyan halo)
        corona_pen = QPen(QColor(168, 85, 247, corona_alpha), 10.0, Qt.SolidLine, Qt.RoundCap)
        p.setPen(corona_pen)
        for i in range(len(self._lightning_trunk) - 1):
            p.drawLine(self._lightning_trunk[i], self._lightning_trunk[i + 1])
        for branch in self._lightning_branches:
            for i in range(len(branch) - 1):
                p.drawLine(branch[i], branch[i + 1])

        # Pass 2: Electric Cyan Intermediate Core
        cyan_pen = QPen(QColor(56, 189, 248, int(200 * flash)), 5.0, Qt.SolidLine, Qt.RoundCap)
        p.setPen(cyan_pen)
        for i in range(len(self._lightning_trunk) - 1):
            p.drawLine(self._lightning_trunk[i], self._lightning_trunk[i + 1])
        for branch in self._lightning_branches:
            for i in range(len(branch) - 1):
                p.drawLine(branch[i], branch[i + 1])

        # Pass 3: White-Hot Center Lightning Core
        core_pen = QPen(QColor(255, 255, 255, core_alpha), 2.2, Qt.SolidLine, Qt.RoundCap)
        p.setPen(core_pen)
        for i in range(len(self._lightning_trunk) - 1):
            p.drawLine(self._lightning_trunk[i], self._lightning_trunk[i + 1])
        for branch in self._lightning_branches:
            for i in range(len(branch) - 1):
                p.drawLine(branch[i], branch[i + 1])

        p.restore()

    def _draw_radiant_sun_and_crepuscular_rays(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """
        Renders vibrant golden sun with fanning crepuscular sunbeam light shafts
        (faithfully matching the 'Sunny' panel in the reference illustration).
        """
        p.save()

        # Positioned in open celestial sky above the solar tracker
        sun_x = w * 0.44
        sun_y = 95.0
        sun_rad = 50.0 * atmo.sun_intensity

        # 1. Radiating Crepuscular Sunbeams (Light Shafts)
        num_rays = 12
        ray_length = max(w, h) * 0.85
        p.setPen(Qt.NoPen)
        for i in range(num_rays):
            angle = (i * (math.pi * 2 / num_rays)) + (self._animation_phase * 0.02)
            ray_width_angle = 0.08

            p1 = QPointF(sun_x, sun_y)
            p2 = QPointF(sun_x + ray_length * math.cos(angle - ray_width_angle), sun_y + ray_length * math.sin(angle - ray_width_angle))
            p3 = QPointF(sun_x + ray_length * math.cos(angle + ray_width_angle), sun_y + ray_length * math.sin(angle + ray_width_angle))

            ray_path = QPainterPath()
            ray_path.moveTo(p1)
            ray_path.lineTo(p2)
            ray_path.lineTo(p3)
            ray_path.closeSubpath()

            ray_grad = QRadialGradient(sun_x, sun_y, ray_length)
            ray_grad.setColorAt(0.0, QColor(254, 240, 138, int(75 * atmo.sun_intensity)))
            ray_grad.setColorAt(0.35, QColor(253, 224, 71, int(35 * atmo.sun_intensity)))
            ray_grad.setColorAt(1.0, QColor(253, 224, 71, 0))

            p.fillPath(ray_path, QBrush(ray_grad))

        # 2. Multi-tier Atmospheric Solar Corona
        corona_rad = sun_rad * 3.4
        glow_grad = QRadialGradient(sun_x, sun_y, corona_rad)
        glow_grad.setColorAt(0.0, QColor(255, 235, 130, int(150 * atmo.sun_intensity)))
        glow_grad.setColorAt(0.30, QColor(251, 191, 36, int(80 * atmo.sun_intensity)))
        glow_grad.setColorAt(0.65, QColor(245, 158, 11, int(30 * atmo.sun_intensity)))
        glow_grad.setColorAt(1.0, QColor(245, 158, 11, 0))
        p.setBrush(QBrush(glow_grad))
        p.drawEllipse(QPointF(sun_x, sun_y), corona_rad, corona_rad)

        # 3. Brilliant Golden Sun Disk with Solar Limb Darkening
        disc_grad = QRadialGradient(sun_x, sun_y, sun_rad)
        disc_grad.setColorAt(0.0, QColor("#FFFFFF"))
        disc_grad.setColorAt(0.40, QColor("#FEF08A"))
        disc_grad.setColorAt(0.75, QColor("#F59E0B"))
        disc_grad.setColorAt(1.0, QColor("#D97706"))
        p.setBrush(QBrush(disc_grad))
        p.drawEllipse(QPointF(sun_x, sun_y), sun_rad, sun_rad)

        p.restore()

    def _draw_snow_particles(self, p: QPainter, w: float, h: float):
        """Renders soft drifting snowflakes during cold scenarios."""
        p.save()
        p.setPen(Qt.NoPen)
        for sn in self._snow_particles:
            snow_grad = QRadialGradient(sn["x"], sn["y"], sn["r"])
            snow_grad.setColorAt(0.0, QColor(255, 255, 255, sn["alpha"]))
            snow_grad.setColorAt(0.8, QColor(240, 249, 255, int(sn["alpha"] * 0.7)))
            snow_grad.setColorAt(1.0, QColor(224, 242, 254, 0))
            p.setBrush(QBrush(snow_grad))
            p.drawEllipse(QPointF(sn["x"], sn["y"]), sn["r"], sn["r"])
        p.restore()

    def _draw_heat_haze_shimmer(self, p: QPainter, w: float, h: float):
        """Renders atmospheric vertical heat haze distortion waves."""
        p.save()
        p.setBrush(Qt.NoBrush)
        for hw in self._heat_waves:
            hw["phase"] += hw["speed"]
            hx = hw["x"]
            hy = hw["y"]
            hh = hw["h"]

            shimmer_path = QPainterPath()
            shimmer_path.moveTo(hx, hy)
            steps = 10
            dh = hh / float(steps)
            for i in range(1, steps + 1):
                cy = hy - i * dh
                cx = hx + 4.5 * math.sin(hw["phase"] + i * 0.6)
                shimmer_path.lineTo(cx, cy)

            p.setPen(QPen(QColor(254, 240, 138, 35), 2.5, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(shimmer_path)
        p.restore()

    def _draw_stars_and_moon(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """Renders celestial night stars and crescent moon."""
        p.save()
        for s in self._stars:
            twinkle = 0.5 + 0.5 * math.sin(self._animation_phase * s["twinkle_speed"] * 10)
            alpha = int(s["alpha"] * twinkle)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(255, 255, 255, alpha))
            p.drawEllipse(QPointF(s["x"] % w, s["y"]), s["r"], s["r"])

        moon_x, moon_y = w - 120, 80
        moon_grad = QRadialGradient(moon_x, moon_y, 40)
        moon_grad.setColorAt(0.0, QColor(255, 255, 240, 220))
        moon_grad.setColorAt(0.8, QColor(240, 240, 220, 150))
        moon_grad.setColorAt(1.0, QColor(240, 240, 220, 0))
        p.setBrush(QBrush(moon_grad))
        p.drawEllipse(QPointF(moon_x, moon_y), 32, 32)
        p.setBrush(QColor(atmo.sky_gradient_top))
        p.drawEllipse(QPointF(moon_x - 10, moon_y - 6), 28, 28)
        p.restore()

    def _draw_tornado_cyclone_funnel(self, p: QPainter, w: float, h: float):
        """
        Renders an epic, volumetric tornado funnel cloud and supercell vortex
        matching the dramatic illustrative reference (media_1795853915379_745e9511.jpg):
        - Rolling supercell mesocyclone anvil deck across the upper troposphere
        - Sinuous volumetric tornado funnel descending and tapering toward ground
        - Multi-layer storm gradients (indigo, charcoal, cyan ionization rim)
        - Swirling helical striation bands wrapped around the funnel
        - Touchdown debris bowl illuminated by intense fiery amber/orange ground glow
        - Fast-orbiting storm debris particles
        """
        p.save()

        cx = w * 0.48
        top_y = 20.0
        funnel_base_y = h * 0.70
        ground_y = h * 0.82

        # 1. Rolling Mesocyclone Supercell Anvil Deck (Top)
        anvil_path = QPainterPath()
        anvil_path.moveTo(0, 0)
        anvil_path.lineTo(w, 0)
        anvil_path.lineTo(w, 140)
        # Organic rolling thunderhead lobes
        steps = 24
        for i in range(steps, -1, -1):
            ox = (i / float(steps)) * w
            oy = 140 + 24 * math.sin(ox * 0.012 + self._animation_phase * 0.4) + 12 * math.cos(ox * 0.024 - self._animation_phase * 0.2)
            anvil_path.lineTo(ox, oy)
        anvil_path.closeSubpath()

        anvil_grad = QLinearGradient(cx, 0, cx, 160)
        anvil_grad.setColorAt(0.0, QColor("#090514"))
        anvil_grad.setColorAt(0.4, QColor("#1E1338"))
        anvil_grad.setColorAt(0.85, QColor("#0F172A"))
        anvil_grad.setColorAt(1.0, QColor(15, 23, 42, 0))
        p.setPen(Qt.NoPen)
        p.fillPath(anvil_path, QBrush(anvil_grad))

        # 2. Glowing Fiery Touchdown Debris Cone / Ground Dust Basin
        # (Faithfully reproducing the striking amber/crimson ground radiance in media_1795853915379_745e9511.jpg)
        debris_bowl = QPainterPath()
        debris_bowl.moveTo(cx - 32, funnel_base_y)
        debris_bowl.cubicTo(
            cx - 80, funnel_base_y + 35,
            cx - 240, ground_y - 15,
            cx - 320, ground_y + 40
        )
        debris_bowl.lineTo(cx + 320, ground_y + 40)
        debris_bowl.cubicTo(
            cx + 240, ground_y - 15,
            cx + 80, funnel_base_y + 35,
            cx + 32, funnel_base_y
        )
        debris_bowl.closeSubpath()

        debris_grad = QRadialGradient(cx, ground_y, 340)
        debris_grad.setColorAt(0.0, QColor(245, 158, 11, 230))
        debris_grad.setColorAt(0.25, QColor(234, 88, 12, 210))
        debris_grad.setColorAt(0.55, QColor(180, 29, 29, 180))
        debris_grad.setColorAt(0.80, QColor(88, 28, 28, 120))
        debris_grad.setColorAt(1.0, QColor(30, 10, 10, 0))
        p.fillPath(debris_bowl, QBrush(debris_grad))

        # 3. Main Volumetric Tornado Funnel Cloud Body
        funnel_path = QPainterPath()
        funnel_path.moveTo(cx - 220, top_y)
        # Left curving contour
        funnel_path.cubicTo(
            cx - 160, top_y + 120,
            cx - 95, funnel_base_y - 160,
            cx - 28, funnel_base_y
        )
        # Touchdown base lip
        funnel_path.lineTo(cx + 28, funnel_base_y)
        # Right curving contour
        funnel_path.cubicTo(
            cx + 95, funnel_base_y - 160,
            cx + 160, top_y + 120,
            cx + 220, top_y
        )
        funnel_path.closeSubpath()

        # Multi-stage volumetric shading across the funnel
        funnel_grad = QLinearGradient(cx - 200, top_y, cx + 200, funnel_base_y)
        funnel_grad.setColorAt(0.0, QColor(15, 23, 42, 245))
        funnel_grad.setColorAt(0.25, QColor(30, 19, 56, 240))
        funnel_grad.setColorAt(0.55, QColor(15, 23, 42, 250))
        funnel_grad.setColorAt(0.85, QColor(40, 20, 20, 250))
        funnel_grad.setColorAt(1.0, QColor(24, 8, 8, 255))
        p.fillPath(funnel_path, QBrush(funnel_grad))

        # Electric Cyan / Violet Atmospheric Rim Lighting on the Funnel Edge
        rim_pen = QPen(QColor(56, 189, 248, 110), 2.8, Qt.SolidLine, Qt.RoundCap)
        p.setPen(rim_pen)
        p.drawPath(funnel_path)

        # 4. Swirling Helical Sheath Striation Bands
        p.setBrush(Qt.NoBrush)
        num_bands = 10
        for i in range(num_bands):
            frac = i / float(num_bands)
            by = top_y + frac * (funnel_base_y - top_y)
            w_at_y = 220.0 * (1.0 - frac * 0.86)
            phase = self._animation_phase * 2.2 + (i * 0.75)
            band_offset_x = math.sin(phase) * (w_at_y * 0.35)

            band_path = QPainterPath()
            band_path.moveTo(cx - w_at_y + band_offset_x, by)
            band_path.cubicTo(
                cx - (w_at_y * 0.4), by + 16 + math.cos(phase) * 6,
                cx + (w_at_y * 0.4), by - 12 + math.sin(phase) * 6,
                cx + w_at_y + band_offset_x, by
            )

            if frac > 0.65:
                band_col = QColor(245, 158, 11, int(160 * (frac - 0.4)))
                stroke_w = 2.4
            else:
                band_col = QColor(168, 85, 247, int(130 * (1.0 - frac * 0.4)))
                stroke_w = 2.0

            p.setPen(QPen(band_col, stroke_w, Qt.SolidLine, Qt.RoundCap))
            p.drawPath(band_path)

        # 5. Fast-Orbiting Airborne Storm Debris Fragments
        p.setPen(Qt.NoPen)
        for deb in self._cyclone_debris:
            frac = deb["height_frac"]
            cy_pos = top_y + frac * (funnel_base_y - top_y)
            r_at_y = (200.0 * (1.0 - frac * 0.84)) * deb["radius_mult"]
            ang = deb["angle"]

            dx = cx + r_at_y * math.cos(ang)
            dy = cy_pos + (r_at_y * 0.28) * math.sin(ang)

            col = QColor("#F59E0B") if frac > 0.65 else deb["color"]
            p.setBrush(col)
            p.drawEllipse(QPointF(dx, dy), deb["size"], deb["size"] * 0.8)

        p.restore()

    def _draw_storm_vegetation_and_outflow(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """
        Renders illustrative storm elements based on reference schematics (media_1795853810874 & media_1795854162):
        - Dramatic wind-whipped coastal trees bending under hurricane-force wind
        - Downward atmospheric storm downburst / outflow arrows spreading across horizon
        - Dense atmospheric rain sheets with directional wind shear
        """
        p.save()

        # -------------------------------------------------------------
        # A. Atmospheric Storm Outflow Sheer Vectors (Evaporative Cooling Downburst)
        # -------------------------------------------------------------
        outflow_alpha = 130 if atmo.cyclone_active else (100 if atmo.heavy_rain_active else 65)
        outflow_pen = QPen(QColor(56, 189, 248, outflow_alpha), 3.2, Qt.SolidLine, Qt.RoundCap)
        p.setPen(outflow_pen)
        p.setBrush(Qt.NoBrush)

        center_x = w * 0.50
        downburst_top_y = 90.0
        ground_curve_y = h * 0.76

        # Left Downburst & Outflow Branch
        left_downburst = QPainterPath()
        left_downburst.moveTo(center_x - 30, downburst_top_y)
        left_downburst.lineTo(center_x - 30, ground_curve_y - 45)
        left_downburst.quadTo(center_x - 30, ground_curve_y, center_x - 140, ground_curve_y)
        left_downburst.lineTo(center_x - 320, ground_curve_y)
        p.drawPath(left_downburst)

        # Left Arrowhead
        arr_left = QPainterPath()
        arr_left.moveTo(center_x - 320, ground_curve_y)
        arr_left.lineTo(center_x - 305, ground_curve_y - 8)
        arr_left.lineTo(center_x - 305, ground_curve_y + 8)
        arr_left.closeSubpath()
        p.fillPath(arr_left, QColor(56, 189, 248, outflow_alpha))

        # Right Downburst & Outflow Branch
        right_downburst = QPainterPath()
        right_downburst.moveTo(center_x + 30, downburst_top_y)
        right_downburst.lineTo(center_x + 30, ground_curve_y - 45)
        right_downburst.quadTo(center_x + 30, ground_curve_y, center_x + 140, ground_curve_y)
        right_downburst.lineTo(center_x + 320, ground_curve_y)
        p.drawPath(right_downburst)

        # Right Arrowhead
        arr_right = QPainterPath()
        arr_right.moveTo(center_x + 320, ground_curve_y)
        arr_right.lineTo(center_x + 305, ground_curve_y - 8)
        arr_right.lineTo(center_x + 305, ground_curve_y + 8)
        arr_right.closeSubpath()
        p.fillPath(arr_right, QColor(56, 189, 248, outflow_alpha))

        # Outflow Label Badges
        p.setFont(QFont("Segoe UI", 9, QFont.Bold))
        p.setPen(QColor(186, 230, 253, int(outflow_alpha * 1.5)))
        p.drawText(QRectF(center_x - 260, ground_curve_y - 24, 120, 20), Qt.AlignCenter, "◄ Outflow")
        p.drawText(QRectF(center_x + 140, ground_curve_y - 24, 120, 20), Qt.AlignCenter, "Outflow ►")

        # -------------------------------------------------------------
        # B. Wind-Whipped Bending Storm Trees (Coastal Palms)
        # -------------------------------------------------------------
        sway = math.sin(self._animation_phase * 2.2) * 14.0

        # Tree configs: (base_x, base_y, height, trunk_bend_dir)
        trees = [
            (w * 0.08, h * 0.94, 210.0, 1.0),
            (w * 0.16, h * 0.92, 175.0, 1.0),
            (w * 0.84, h * 0.92, 185.0, 1.0),
            (w * 0.92, h * 0.94, 220.0, 1.0),
        ]

        for bx, by, th, bdir in trees:
            crown_x = bx + (th * 0.42 * bdir) + (sway * bdir)
            crown_y = by - th + math.cos(self._animation_phase * 2.2) * 5.0
            mid_x = bx + (th * 0.18 * bdir) + (sway * 0.4 * bdir)
            mid_y = by - (th * 0.55)

            trunk = QPainterPath()
            trunk.moveTo(bx - 6, by)
            trunk.quadTo(mid_x - 4, mid_y, crown_x - 3, crown_y)
            trunk.lineTo(crown_x + 3, crown_y)
            trunk.quadTo(mid_x + 4, mid_y, bx + 6, by)
            trunk.closeSubpath()

            trunk_grad = QLinearGradient(bx, by, crown_x, crown_y)
            trunk_grad.setColorAt(0.0, QColor("#451A03"))
            trunk_grad.setColorAt(0.5, QColor("#78350F"))
            trunk_grad.setColorAt(1.0, QColor("#92400E"))
            p.setBrush(QBrush(trunk_grad))
            p.setPen(QPen(QColor("#291205"), 1.2))
            p.fillPath(trunk, QBrush(trunk_grad))

            # Wind-Whipped Palm Fronds (streaming downwind)
            frond_colors = [
                QColor("#15803D"),
                QColor("#16A34A"),
                QColor("#22C55E"),
                QColor("#4ADE80"),
                QColor("#14532D"),
            ]
            num_fronds = 6
            for fi in range(num_fronds):
                f_angle = (fi * 0.28) - 0.4
                flen = 65.0 + (fi * 5.0)

                frond = QPainterPath()
                frond.moveTo(crown_x, crown_y)
                tip_x = crown_x + (flen * bdir) + math.cos(f_angle) * 20.0 + sway * 0.8
                tip_y = crown_y + math.sin(f_angle) * 35.0 + (fi * 6.0)

                ctrl_x = crown_x + (flen * 0.55 * bdir)
                ctrl_y = crown_y - 12.0 + math.sin(f_angle) * 15.0

                frond.quadTo(ctrl_x, ctrl_y, tip_x, tip_y)
                frond.quadTo(ctrl_x + 4, ctrl_y + 8, crown_x, crown_y + 4)
                frond.closeSubpath()

                p.setBrush(frond_colors[fi % len(frond_colors)])
                p.setPen(QPen(QColor("#052E16"), 1.0))
                p.drawPath(frond)

        p.restore()

    def _draw_flood_waters(self, p: QPainter, w: float, h: float, atmo: AtmosphereStyle):
        """Renders rising flood waters with sloshing wave crests."""
        p.save()
        water_height = h * 0.32
        water_y = h - water_height

        water_path = QPainterPath()
        water_path.moveTo(0, h)
        water_path.lineTo(0, water_y)

        wave_steps = 40
        dx = w / float(wave_steps)
        for i in range(wave_steps + 1):
            cur_x = i * dx
            wave_y = water_y + (
                8.0 * math.sin((cur_x / 90.0) + self._animation_phase * 2.2) +
                4.5 * math.cos((cur_x / 55.0) - self._animation_phase * 1.6)
            )
            water_path.lineTo(cur_x, wave_y)

        water_path.lineTo(w, h)
        water_path.closeSubpath()

        flood_grad = QLinearGradient(0, water_y - 10, 0, h)
        flood_grad.setColorAt(0.0, QColor(30, 70, 95, 200))
        flood_grad.setColorAt(0.2, QColor(20, 50, 70, 235))
        flood_grad.setColorAt(0.7, QColor(12, 32, 45, 250))
        flood_grad.setColorAt(1.0, QColor(6, 18, 25, 255))

        p.setBrush(QBrush(flood_grad))
        p.setPen(Qt.NoPen)
        p.fillPath(water_path, QBrush(flood_grad))

        # Frothing white wave foam crest along water surface
        foam_pen = QPen(QColor(220, 245, 255, 180), 2.5, Qt.SolidLine, Qt.RoundCap)
        p.setPen(foam_pen)
        foam_path = QPainterPath()
        foam_path.moveTo(0, water_y + 8.0 * math.sin(self._animation_phase * 2.2))
        for i in range(1, wave_steps + 1):
            cur_x = i * dx
            wave_y = water_y + (
                8.0 * math.sin((cur_x / 90.0) + self._animation_phase * 2.2) +
                4.5 * math.cos((cur_x / 55.0) - self._animation_phase * 1.6)
            )
            foam_path.lineTo(cur_x, wave_y)

        p.drawPath(foam_path)
        p.restore()
