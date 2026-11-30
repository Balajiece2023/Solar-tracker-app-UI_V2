"""Immersive Overview Dashboard with full-screen background, real-image tracker, and automotive EV-cluster UI."""

from typing import Dict, Any, List
from PySide6.QtCore import Qt, Slot, QTimer
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
    QScrollArea,
    QStackedLayout,
    QSizePolicy,
)
import pyqtgraph as pg

from ui.components.full_screen_scenario_background import FullScreenScenarioBackground
from ui.components.real_solar_panel_tracker import RealSolarPanelTracker
from ui.components.automotive_arc_gauge import AutomotiveArcGauge
from ui.components.automotive_kpi_tile import AutomotiveKpiTile
from ui.components.automotive_status_bar import AutomotiveStatusBar
from ui.components.animated_battery import AnimatedBattery
from ui.components.animated_motor import AnimatedMotor
from ui.components.weather_widgets import (
    ThermometerWidget,
    WindCompassWidget,
    RainfallWidget,
    PressureGaugeWidget,
    HumidityWaveWidget,
    SolarRadiationWidget,
)

from scenario_engine.scenario_state import ScenarioCompositeState
from scenario_engine.scenario_manager import scenario_manager
from ui.themes.theme_manager import theme_manager
from ui.themes.theme_gallery import ThemeGalleryDialog
from ui.customization.layout_manager import layout_manager
from ui.customization.dashboard_editor import DashboardEditorDialog
from ui.dialogs.weather_mode_config_dialog import WeatherModeConfigDialog
from ui.dialogs.scenario_simulator_dialog import ScenarioSimulatorDialog
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from core.signals import signals


class OverviewPage(QWidget):
    """
    Automotive-Inspired Immersive Solar Intelligence Platform:
    - Layer 0: Full-Screen living scenario transition background (sky, clouds, wind, rain, stars, vignette)
    - Layer 1: Translucent frosted-glass dashboard cards reacting to layout customization
    - Hero Real Solar Panel Tracker aligned with measured current angle
    - Dual Semi-Circular Automotive Arc Gauges (Battery SOC & PV Voltage)
    - Spread of frosted glass KPI parameter tiles
    - Dynamic customizable layout reordering & sizing
    - Bottom automotive status indicators
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self._gauge_cards = []
        self._gauge_titles = []

        # -------------------------------------------------------------
        # Root Stacked Layout: Full-Screen Background + Foreground Content
        # -------------------------------------------------------------
        stacked = QStackedLayout(self)
        stacked.setStackingMode(QStackedLayout.StackAll)

        # Layer 0: Full-Screen Environmental Canvas
        self.background_canvas = FullScreenScenarioBackground(self)
        stacked.addWidget(self.background_canvas)

        # Layer 1: Foreground Scroll Area
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea { background: transparent; border: none; }
            QScrollBar:vertical {
                background: rgba(15, 23, 42, 0.40);
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.25);
                border-radius: 5px;
            }
        """)
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        self.scroll_area.viewport().setAttribute(Qt.WA_TranslucentBackground, True)

        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.container.setAttribute(Qt.WA_TranslucentBackground, True)
        self.content_layout = QVBoxLayout(self.container)
        self.content_layout.setContentsMargins(20, 16, 20, 24)
        self.content_layout.setSpacing(16)

        # -------------------------------------------------------------
        # Top Header Bar: Scenario Storyline & Quick Studio Action Buttons
        # -------------------------------------------------------------
        self.narrative_bar = self._create_narrative_bar()
        self.content_layout.addWidget(self.narrative_bar)

        # -------------------------------------------------------------
        # Instantiate All Customizable Dashboard Modules
        # -------------------------------------------------------------
        self._modules: Dict[str, QWidget] = {}
        self._init_dashboard_modules()

        # Wrap in scrollarea and add to stacked layout
        self.scroll_area.setWidget(self.container)
        stacked.addWidget(self.scroll_area)

        # CRITICAL: Raise foreground scroll_area to the top of the stack
        stacked.setCurrentWidget(self.scroll_area)

        # Connect signals
        scenario_manager.scenario_changed.connect(self._on_scenario_changed)
        theme_manager.theme_changed.connect(self._on_theme_changed)
        signals.tracker_data_updated.connect(self.update_tracker_data)
        signals.weather_data_updated.connect(self.update_weather_data)
        layout_manager.layout_changed.connect(self._apply_custom_layout)

        # Apply initial layout & theme glassmorphism
        self._apply_custom_layout()
        self._apply_theme_glassmorphism()

    def _get_glass_style(self, opacity: float = 0.50, border_radius: int = 16) -> str:
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state
        return theme.get_glass_style(opacity=opacity, border_radius=border_radius, scenario_state=sc_state)

    def _on_theme_changed(self, theme):
        self._apply_theme_glassmorphism()

    def _apply_theme_glassmorphism(self):
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state

        if hasattr(self, "narrative_bar"):
            self.narrative_bar.setStyleSheet(self._get_glass_style(0.55, 10))
        if hasattr(self, "hero_card"):
            self.hero_card.setStyleSheet(self._get_glass_style(0.45, 16))
        if hasattr(self, "battery_arc_section"):
            self.battery_arc_section.setStyleSheet(self._get_glass_style(0.50, 16))
        if hasattr(self, "motor_section"):
            self.motor_section.setStyleSheet(self._get_glass_style(0.50, 16))
        if hasattr(self, "motor_summary"):
            self.motor_summary.setStyleSheet(self._get_glass_style(0.40, 12) + " padding: 14px;")
        if hasattr(self, "kpi_grid_section"):
            self.kpi_grid_section.setStyleSheet(self._get_glass_style(0.50, 16))
        if hasattr(self, "weather_section"):
            self.weather_section.setStyleSheet(self._get_glass_style(0.50, 16))
        if hasattr(self, "chart_section"):
            self.chart_section.setStyleSheet(self._get_glass_style(0.50, 16))
        if hasattr(self, "status_bar_section"):
            self.status_bar_section.apply_theme_style()

        if hasattr(self, "_gauge_cards"):
            for gc in self._gauge_cards:
                gc.setStyleSheet(self._get_glass_style(0.40, 12) + " padding: 10px;")

        # Dynamic text colors for headings
        is_light = not theme.is_dark and getattr(sc_state.primary_scenario, "name", "") not in ("NIGHT", "CYCLONE")
        hdr_col = "#0F172A" if is_light else "#F8FAFC"
        sub_col = "#475569" if is_light else "#94A3B8"

        for h in [getattr(self, "battery_hdr", None), getattr(self, "motor_hdr", None),
                  getattr(self, "kpi_hdr", None), getattr(self, "weather_hdr", None),
                  getattr(self, "chart_hdr", None)]:
            if h:
                h.setStyleSheet(f"font-size: 11px; font-weight: 800; color: {sub_col}; letter-spacing: 0.6px;")

        if hasattr(self, "_gauge_titles"):
            for gt in self._gauge_titles:
                gt.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {sub_col}; text-transform: uppercase;")

        if hasattr(self, "scenario_headline"):
            self.scenario_headline.setStyleSheet(f"font-size: 12px; font-weight: 700; color: {hdr_col};")
        if hasattr(self, "scenario_subtext"):
            self.scenario_subtext.setStyleSheet(f"font-size: 11px; color: {sub_col};")

    def _create_narrative_bar(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        card.setStyleSheet(self._get_glass_style(0.55, 10))
        self.narrative_bar = card
        hl = QHBoxLayout(card)
        hl.setContentsMargins(14, 6, 14, 6)
        hl.setSpacing(10)

        self.scenario_badge = QLabel("● CLEAR SOLAR HORIZON")
        self.scenario_badge.setStyleSheet("font-size: 11px; font-weight: 800; color: #06B6D4; letter-spacing: 0.5px;")

        sep1 = QLabel("•")
        sep1.setStyleSheet("color: rgba(255, 255, 255, 0.3); font-weight: bold;")

        self.scenario_headline = QLabel("Optimal Solar Harvesting")
        self.scenario_headline.setStyleSheet("font-size: 12px; font-weight: 700; color: #FFFFFF;")
        self.scenario_headline.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.scenario_headline.setMinimumWidth(0)

        sep2 = QLabel("•")
        sep2.setStyleSheet("color: rgba(255, 255, 255, 0.3); font-weight: bold;")

        self.scenario_subtext = QLabel("Environmental conditions nominal • Slew drive aligned")
        self.scenario_subtext.setStyleSheet("font-size: 11px; color: #94A3B8;")
        self.scenario_subtext.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.scenario_subtext.setMinimumWidth(0)

        hl.addWidget(self.scenario_badge)
        hl.addWidget(sep1)
        hl.addWidget(self.scenario_headline, 1)
        hl.addWidget(sep2)
        hl.addWidget(self.scenario_subtext, 2)

        # Weather Mode Strip in Overview Header
        for m_code in ["WIND", "RAIN", "FLOOD", "SNOW"]:
            m_icon = {"WIND": "💨", "RAIN": "🌧️", "FLOOD": "🌊", "SNOW": "❄️"}[m_code]
            wm_btn = QPushButton(f"{m_icon} {m_code}")
            wm_btn.setFixedHeight(26)
            wm_btn.setToolTip(f"Open {m_code} Mode threshold & TX command configuration")
            wm_btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(30, 41, 59, 0.65);
                    border: 1px solid rgba(255, 255, 255, 0.15);
                    color: #E2E8F0;
                    border-radius: 6px;
                    font-size: 10px;
                    font-weight: 700;
                    padding: 0 8px;
                }
                QPushButton:hover {
                    background-color: rgba(2, 132, 199, 0.30);
                    border-color: #38BDF8;
                    color: #38BDF8;
                }
            """)
            wm_btn.clicked.connect(lambda _, code=m_code: WeatherModeConfigDialog(code, self).exec())
            hl.addWidget(wm_btn)

        # Quick Compact Simulator Launcher Icon on right of ticker
        self.btn_simulator = QPushButton("🧪 Simulator")
        self.btn_simulator.setFixedHeight(26)
        self.btn_simulator.setToolTip("Test All 21 Scenarios (Demo Simulator)")
        self.btn_simulator.setStyleSheet("""
            QPushButton {
                background-color: rgba(6, 182, 212, 0.20);
                color: #00F0FF;
                border: 1px solid rgba(6, 182, 212, 0.40);
                border-radius: 6px;
                font-size: 11px;
                font-weight: 700;
                padding: 0 10px;
            }
            QPushButton:hover {
                background-color: #06B6D4;
                color: #FFFFFF;
            }
        """)
        self.btn_simulator.clicked.connect(self._open_simulator)
        hl.addWidget(self.btn_simulator)

        return card

    def _init_dashboard_modules(self):
        # 1. Primary Hero Telemetry Tiles (6 tiles as specified in layout)
        self.kpi_angle = AutomotiveKpiTile("Current Angle", "☀️", "+18.4°", "Tgt +18.0° • Delta 0.4°", "#06B6D4")
        self.kpi_power = AutomotiveKpiTile("Array Yield", "⚡", "842 W", "34.2 A • Daily 2.8kWh", "#F59E0B")
        self.kpi_target = AutomotiveKpiTile("Target Zenith", "🎯", "+18.0°", "Optimal Solar Tracking", "#38BDF8")
        self.kpi_soc = AutomotiveKpiTile("Battery SOC", "🔋", "84%", "48.2 V • 12A Charging", "#10B981")
        self.kpi_motor = AutomotiveKpiTile("Motor Draw", "⚙️", "1.85 A", "24.0 V • Slew Drive", "#F59E0B")
        self.kpi_wind = AutomotiveKpiTile("Wind Velocity", "💨", "12.4 km/h", "Gust 16 km/h • Safe", "#38BDF8")

        # 2. Hero Split Card: Solar Tracker Canvas (Left) + 6 Telemetry Tiles (Right)
        self.hero_tracker = RealSolarPanelTracker()
        self.hero_tracker.setMinimumHeight(440)

        self.hero_card = QFrame()
        self.hero_card.setObjectName("cardFrame")
        self.hero_card.setStyleSheet(self._get_glass_style(0.45, 16))

        hero_layout = QHBoxLayout(self.hero_card)
        hero_layout.setContentsMargins(10, 10, 14, 10)
        hero_layout.setSpacing(14)

        # Left: Hero Solar Tracker Canvas (58% horizontal space)
        hero_layout.addWidget(self.hero_tracker, 58)

        # Sleek vertical glass divider
        self.hero_divider = QFrame()
        self.hero_divider.setFrameShape(QFrame.VLine)
        is_light = not theme_manager.current_theme.is_dark
        self.hero_divider.setStyleSheet("background-color: rgba(203, 213, 225, 0.40); width: 1px; border: none;" if is_light else "background-color: rgba(255, 255, 255, 0.12); width: 1px; border: none;")
        hero_layout.addWidget(self.hero_divider)

        # Right: 6-Tile Telemetry Grid Container (42% horizontal space)
        self.hero_telemetry_container = QWidget()
        self.hero_telemetry_container.setStyleSheet("background: transparent;")
        telemetry_layout = QVBoxLayout(self.hero_telemetry_container)
        telemetry_layout.setContentsMargins(4, 4, 4, 4)
        telemetry_layout.setSpacing(8)

        grid_hdr = QLabel("TELEMETRY SPREAD • SENSOR & CONTROL TILES")
        grid_hdr.setStyleSheet("font-size: 10px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        telemetry_layout.addWidget(grid_hdr)

        tiles_grid = QGridLayout()
        tiles_grid.setSpacing(10)
        tiles_grid.addWidget(self.kpi_angle, 0, 0)
        tiles_grid.addWidget(self.kpi_power, 0, 1)
        tiles_grid.addWidget(self.kpi_target, 1, 0)
        tiles_grid.addWidget(self.kpi_soc, 1, 1)
        tiles_grid.addWidget(self.kpi_motor, 2, 0)
        tiles_grid.addWidget(self.kpi_wind, 2, 1)
        telemetry_layout.addLayout(tiles_grid)

        hero_layout.addWidget(self.hero_telemetry_container, 42)
        self._modules["hero_tracker"] = self.hero_card

        # 3. Automotive Arc Gauges (Battery & Voltage) + Liquid Vessel
        self.battery_section = self._create_battery_arc_section()
        self._modules["battery_storage"] = self.battery_section

        # 4. Motor Kinematics Section
        self.motor_section = self._create_motor_section()
        self._modules["motor_kinematics"] = self.motor_section

        # 5. Weather Intelligence (6 Gauges)
        self.weather_section = self._create_weather_section()
        self._modules["weather_overview"] = self.weather_section

        # 6. Auxiliary Environmental Sensor Grid
        self.kpi_grid_section = self._create_kpi_grid_section()
        self._modules["kpi_grid"] = self.kpi_grid_section

        # 7. Real-Time Performance Curve
        self.chart_section = self._create_chart_section()
        self._modules["historical_trends"] = self.chart_section

        # 8. Automotive Status Bar
        self.status_bar_section = AutomotiveStatusBar()
        self._modules["system_health"] = self.status_bar_section

    def _create_battery_arc_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(self._get_glass_style(0.50, 16))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(18, 14, 18, 14)
        vl.setSpacing(12)

        self.battery_hdr = QLabel("ENERGY INTELLIGENCE • AUTOMOTIVE GAUGES & LIQUID STORAGE")
        self.battery_hdr.setStyleSheet("font-size: 11px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        vl.addWidget(self.battery_hdr)

        row = QHBoxLayout()
        row.setSpacing(14)

        # Automotive Arc Gauge 1: Battery SOC
        self.arc_battery = AutomotiveArcGauge(
            title="BATTERY",
            min_val=0.0,
            max_val=100.0,
            initial_val=84.0,
            unit="%",
            arc_color_start="#10B981",
            arc_color_end="#06B6D4",
            sub_title="est of 100%",
            sub_metrics=[("38 Ah", "Charging"), ("48.2 V", "Nominal"), ("2854 Wh", "Daily Harvest")],
        )
        row.addWidget(self.arc_battery, 2)

        # Automotive Arc Gauge 2: PV System Voltage
        self.arc_voltage = AutomotiveArcGauge(
            title="PV VOLTAGE",
            min_val=0.0,
            max_val=60.0,
            initial_val=24.6,
            unit="v",
            arc_color_start="#84CC16",
            arc_color_end="#10B981",
            sub_title="34.2A Output",
            sub_metrics=[("842 W", "Power Yield"), ("34.2 A", "Current Draw"), ("50.0 Hz", "Grid Sync")],
        )
        row.addWidget(self.arc_voltage, 2)

        # Liquid Glowing Battery Vessel
        self.animated_battery = AnimatedBattery()
        row.addWidget(self.animated_battery, 1)

        vl.addLayout(row)
        return card

    def _create_motor_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(self._get_glass_style(0.50, 16))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(18, 14, 18, 14)
        vl.setSpacing(12)

        self.motor_hdr = QLabel("SLEW DRIVE ACTUATOR • KINEMATICS & LOAD DYNAMICS")
        self.motor_hdr.setStyleSheet("font-size: 11px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        vl.addWidget(self.motor_hdr)

        row = QHBoxLayout()
        row.setSpacing(14)

        # Stator/Rotor Animated Motor
        self.animated_motor = AnimatedMotor()
        row.addWidget(self.animated_motor, 1)

        # Kinematic Parameter Summary
        self.motor_summary = QFrame()
        self.motor_summary.setStyleSheet(self._get_glass_style(0.40, 12) + " padding: 14px;")
        sl = QVBoxLayout(self.motor_summary)
        sl.setSpacing(8)

        self.mot_curr_pill = self._create_metric_pill("Motor Actuator Current", "1.85 A", "#06B6D4")
        self.mot_volt_pill = self._create_metric_pill("Motor Operating Voltage", "24.0 V", "#10B981")
        self.mot_load_pill = self._create_metric_pill("Mechanical Torque Load", "44.4 W", "#F59E0B")
        self.mot_state_pill = self._create_metric_pill("Operating State", "IDLE (HOLDING)", "#10B981")

        sl.addWidget(self.mot_curr_pill)
        sl.addWidget(self.mot_volt_pill)
        sl.addWidget(self.mot_load_pill)
        sl.addWidget(self.mot_state_pill)
        row.addWidget(self.motor_summary, 1)

        vl.addLayout(row)
        return card

    def _create_kpi_grid_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(self._get_glass_style(0.50, 16))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(18, 14, 18, 14)
        vl.setSpacing(12)

        self.kpi_hdr = QLabel("AUXILIARY TELEMETRY • ENVIRONMENTAL SAFETY & YIELD EFFICIENCY")
        self.kpi_hdr.setStyleSheet("font-size: 11px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        vl.addWidget(self.kpi_hdr)

        grid = QGridLayout()
        grid.setSpacing(10)

        self.kpi_temp = AutomotiveKpiTile("Ambient Temp", "🌡️", "30.4 °C", "Dew 24.8°C • Heat 33°C", "#FB923C")
        self.kpi_safety = AutomotiveKpiTile("Interlocks", "🛡️", "NOMINAL", "0 Active Alarms • Safe", "#10B981")
        self.kpi_irradiance = AutomotiveKpiTile("Solar Irradiance", "☀️", "845 W/m²", "Global Horizontal GHI", "#F59E0B")
        self.kpi_efficiency = AutomotiveKpiTile("System PR", "📊", "94.2%", "Optimal Performance Ratio", "#10B981")

        grid.addWidget(self.kpi_temp, 0, 0)
        grid.addWidget(self.kpi_safety, 0, 1)
        grid.addWidget(self.kpi_irradiance, 0, 2)
        grid.addWidget(self.kpi_efficiency, 0, 3)

        vl.addLayout(grid)
        return card

    def _create_weather_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(self._get_glass_style(0.50, 16))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(18, 14, 18, 14)
        vl.setSpacing(12)

        self.weather_hdr = QLabel("WEATHER INTELLIGENCE • METEOROLOGICAL STATION TELEMETRY")
        self.weather_hdr.setStyleSheet("font-size: 11px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        vl.addWidget(self.weather_hdr)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.thermometer = ThermometerWidget()
        self.wind_compass = WindCompassWidget()
        self.rainfall = RainfallWidget()
        self.pressure_gauge = PressureGaugeWidget()
        self.humidity_wave = HumidityWaveWidget()
        self.solar_widget = SolarRadiationWidget()

        grid.addWidget(self._wrap_gauge("TEMPERATURE & HEAT FLUX", self.thermometer), 0, 0)
        grid.addWidget(self._wrap_gauge("WIND COMPASS & AIRFLOW", self.wind_compass), 0, 1)
        grid.addWidget(self._wrap_gauge("PRECIPITATION & ACCUMULATION", self.rainfall), 0, 2)
        grid.addWidget(self._wrap_gauge("BAROMETRIC PRESSURE", self.pressure_gauge), 1, 0)
        grid.addWidget(self._wrap_gauge("RELATIVE HUMIDITY VESSEL", self.humidity_wave), 1, 1)
        grid.addWidget(self._wrap_gauge("SOLAR IRRADIANCE & UV", self.solar_widget), 1, 2)

        vl.addLayout(grid)
        return card

    def _create_chart_section(self) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        card.setStyleSheet(self._get_glass_style(0.50, 16))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(18, 14, 18, 14)
        vl.setSpacing(10)

        self.chart_hdr = QLabel("REAL-TIME POWER HARVEST & ACTUATOR DEMAND (WATTS)")
        self.chart_hdr.setStyleSheet("font-size: 11px; font-weight: 800; color: #94A3B8; letter-spacing: 0.6px;")
        vl.addWidget(self.chart_hdr)

        pg.setConfigOption("background", "transparent")
        pg.setConfigOption("foreground", "#94A3B8")
        self.realtime_plot = pg.PlotWidget()
        self.realtime_plot.setFixedHeight(180)
        self.realtime_plot.showGrid(x=True, y=True, alpha=0.25)
        self.realtime_plot.setLabel("left", "Power (W)")
        self.realtime_plot.setLabel("bottom", "Samples")
        self.realtime_plot.addLegend(offset=(10, 10))

        self.pv_curve = self.realtime_plot.plot(pen=pg.mkPen(color="#10B981", width=2.5), name="PV Generation (W)")
        self.motor_curve = self.realtime_plot.plot(pen=pg.mkPen(color="#EF4444", width=2.0), name="Motor Demand (W)")
        self.pv_hist = []
        self.mot_hist = []

        vl.addWidget(self.realtime_plot)
        return card

    def _create_metric_pill(self, label: str, val: str, col: str) -> QFrame:
        f = QFrame()
        f.setStyleSheet("background-color: transparent;")
        hl = QHBoxLayout(f)
        hl.setContentsMargins(0, 0, 0, 0)
        lbl = QLabel(label)
        lbl.setStyleSheet("font-size: 11px; font-weight: 700; color: #94A3B8;")
        v = QLabel(val)
        v.setStyleSheet(f"font-size: 13px; font-weight: 800; color: {col};")
        f.v = v
        hl.addWidget(lbl)
        hl.addStretch()
        hl.addWidget(v)
        return f

    def _wrap_gauge(self, title: str, widget: QWidget) -> QFrame:
        card = QFrame()
        card.setStyleSheet(self._get_glass_style(0.40, 12) + " padding: 10px;")
        vl = QVBoxLayout(card)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(6)
        t = QLabel(title)
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state
        is_light = not theme.is_dark and getattr(sc_state.primary_scenario, "name", "") not in ("NIGHT", "CYCLONE")
        hdr_col = "#334155" if is_light else "#94A3B8"
        t.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {hdr_col}; text-transform: uppercase;")
        vl.addWidget(t)
        vl.addWidget(widget)
        self._gauge_cards.append(card)
        self._gauge_titles.append(t)
        return card
        vl = QVBoxLayout(card)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(6)
        t = QLabel(title)
        theme = theme_manager.current_theme
        hdr_col = "#475569" if not theme.is_dark else "#94A3B8"
        t.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {hdr_col}; text-transform: uppercase;")
        vl.addWidget(t)
        vl.addWidget(widget)
        return card

    # -------------------------------------------------------------
    # Dynamic Layout Customization Engine
    # -------------------------------------------------------------
    @Slot()
    def _apply_custom_layout(self):
        """
        Dynamically clears and reorders all dashboard widgets according to
        the user's customized layout order, sizes, and enabled toggles.
        """
        # 1. Remove all current modules from the content layout
        for mod in self._modules.values():
            self.content_layout.removeWidget(mod)

        # 2. Retrieve persisted layout items sorted by order
        items = list(layout_manager.get_layout())
        items.sort(key=lambda it: it.get("order", 0))

        # 3. Add modules back in user's exact customized order with sizing
        for it in items:
            wid = it["id"]
            if wid in self._modules:
                mod = self._modules[wid]
                enabled = it.get("enabled", True)

                # Sizing behavior
                sz = it.get("size", "Medium")
                if sz == "Medium":
                    mod.setMaximumHeight(360)
                elif sz == "Large":
                    mod.setMaximumHeight(500)
                else:  # Full
                    mod.setMaximumHeight(16777215)

                if enabled:
                    self.content_layout.addWidget(mod)
                    mod.show()
                else:
                    mod.hide()

    # -------------------------------------------------------------
    # Live Telemetry Handlers
    # -------------------------------------------------------------
    @Slot(object)
    def _on_scenario_changed(self, state: ScenarioCompositeState):
        sc_col = state.atmosphere.accent_glow

        self.scenario_badge.setText(f"● SCENARIO: {state.primary_scenario.value.replace('_', ' ')}")
        self.scenario_badge.setStyleSheet(f"font-size: 11px; font-weight: 800; color: {sc_col}; letter-spacing: 0.6px;")
        self.scenario_headline.setText(state.headline)
        self.scenario_subtext.setText(state.subtext)

        if state.is_demo_mode:
            self.scenario_badge.setText(f"🧪 DEMO MODE: {state.primary_scenario.value.replace('_', ' ')}")

        self._apply_theme_glassmorphism()

    @Slot(object)
    def update_tracker_data(self, data: TrackerData):
        # 1. Update Hero Real Solar Panel Tracker
        self.hero_tracker.set_tracker_data(
            current_angle=data.current_angle,
            target_angle=data.target_angle,
            motor_state=data.motor_state,
            pv_power=data.pv_power,
            motor_current=data.motor_current,
            motor_voltage=data.motor_voltage,
        )

        # 2. Update Automotive Arc Gauges
        # Battery SOC Arc Gauge
        self.arc_battery.set_value(
            val=data.battery_soc,
            sub_title=f"est of 100% ({data.battery_voltage:.1f}V)",
            sub_metrics=[
                (f"{data.battery_current:+.1f} A", "Charge Flow"),
                (f"{data.battery_voltage:.1f} V", "Terminal OCV"),
                (f"{data.daily_energy_wh:.0f} Wh", "Daily Harvest"),
            ],
        )

        # PV Voltage Arc Gauge
        self.arc_voltage.set_value(
            val=data.pv_cell_voltage,
            sub_title=f"{data.pv_cell_current:.1f}A Output",
            sub_metrics=[
                (f"{data.pv_power:.0f} W", "Solar Yield"),
                (f"{data.pv_cell_current:.1f} A", "Cell Current"),
                (f"{data.motor_current:.2f} A", "Motor Draw"),
            ],
        )

        # 3. Update Liquid Battery & Motor Kinematics
        self.animated_battery.set_battery_data(
            voltage=data.battery_voltage,
            current=data.battery_current,
            soc=data.battery_soc,
            design_cap=data.design_capacity,
        )
        self.animated_motor.set_motor_data(
            current=data.motor_current,
            voltage=data.motor_voltage,
            state=data.motor_state,
        )

        self.mot_curr_pill.v.setText(f"{data.motor_current:.2f} A")
        self.mot_volt_pill.v.setText(f"{data.motor_voltage:.1f} V")
        self.mot_load_pill.v.setText(f"{data.motor_voltage * data.motor_current:.1f} W")
        self.mot_state_pill.v.setText(data.motor_state.replace("_", " "))

        # 4. Update Automotive KPI Tiles
        self.kpi_angle.set_data(f"{data.current_angle:+.1f}°", f"Tgt {data.target_angle:+.1f}° • Err {data.tracking_error:.2f}°")
        self.kpi_target.set_data(f"{data.target_angle:+.1f}°", "Solar Zenith Alignment")
        self.kpi_soc.set_data(f"{data.battery_soc:.0f}%", f"{data.battery_voltage:.1f}V • {data.battery_current:+.1f}A")
        self.kpi_power.set_data(f"{data.pv_power:.0f} W", f"{data.pv_voltage:.1f}V • {data.pv_current:.1f}A")
        self.kpi_motor.set_data(f"{data.motor_current:.2f} A", f"{data.motor_state.replace('_', ' ')}")

        # 5. Update Real-Time Curve
        self.pv_hist.append(data.pv_power)
        self.mot_hist.append(data.motor_voltage * data.motor_current)
        if len(self.pv_hist) > 60:
            self.pv_hist.pop(0)
            self.mot_hist.pop(0)
        self.pv_curve.setData(self.pv_hist)
        self.motor_curve.setData(self.mot_hist)

        # 6. Update Status Bar
        if abs(data.tracking_error) <= 0.6 and "IDLE" in data.motor_state:
            self.status_bar_section.set_indicator("tracker", "☀️ TRACKER: ALIGNED", "#10B981")
        elif "MOVING" in data.motor_state:
            self.status_bar_section.set_indicator("tracker", f"☀️ SLEW: {data.motor_state}", "#06B6D4")
        else:
            self.status_bar_section.set_indicator("tracker", f"☀️ TRACKING ({data.tracking_error:.1f}°)", "#F59E0B")

        if data.battery_soc > 20.0:
            self.status_bar_section.set_indicator("bms", f"🔋 BMS: {data.battery_soc:.0f}% HEALTHY", "#10B981")
        else:
            self.status_bar_section.set_indicator("bms", f"🔋 BMS: {data.battery_soc:.0f}% LOW", "#EF4444")

    @Slot(object)
    def update_weather_data(self, data: WeatherData):
        self.thermometer.set_temperature(data.temperature)
        self.wind_compass.set_wind(data.wind_speed, data.wind_direction)
        self.rainfall.set_rain(data.rain_rate, data.rain_daily)
        self.pressure_gauge.set_pressure(data.pressure)
        self.humidity_wave.set_humidity(data.humidity)
        self.solar_widget.set_solar(data.solar_radiation or 0.0, data.uv_index or 0.0)

        # Update KPI Tiles
        self.kpi_temp.set_data(f"{data.temperature:.1f} °C", f"Dew {data.dew_point or 0.0:.1f}°C")
        self.kpi_wind.set_data(f"{data.wind_speed:.1f} km/h", "Safe Tracking" if data.wind_speed < 45 else "STOW WARNING")

        # Update Status Bar
        if data.wind_speed < 45.0:
            self.status_bar_section.set_indicator("wind", f"💨 WIND: {data.wind_speed:.1f} km/h SAFE", "#06B6D4")
        else:
            self.status_bar_section.set_indicator("wind", f"💨 WIND: {data.wind_speed:.1f} km/h STOW ACTIVE", "#EF4444")

    def _open_simulator(self):
        dialog = ScenarioSimulatorDialog(self)
        dialog.exec()

    def _open_themes(self):
        dialog = ThemeGalleryDialog(self)
        dialog.exec()

    def _open_customization(self):
        dialog = DashboardEditorDialog(self)
        if dialog.exec():
            self._apply_custom_layout()
