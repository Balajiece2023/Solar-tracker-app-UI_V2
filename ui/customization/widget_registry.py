"""Registry defining all customizable dashboard widgets."""

from dataclasses import dataclass
from typing import Dict, List


@dataclass
class WidgetMetadata:
    id: str
    name: str
    category: str
    description: str
    default_enabled: bool = True
    default_order: int = 0
    default_size: str = "Medium"  # Small, Medium, Large, Full


DASHBOARD_WIDGET_CATALOG: Dict[str, WidgetMetadata] = {
    "hero_tracker": WidgetMetadata(
        id="hero_tracker",
        name="Solar Tracker Hero Canvas",
        category="Hero & Kinematics",
        description="Cinematic central solar tracker visualization reacting to real-time atmospheric scenarios.",
        default_enabled=True,
        default_order=0,
        default_size="Full",
    ),
    "battery_storage": WidgetMetadata(
        id="battery_storage",
        name="Battery Schematic & PV Voltage",
        category="Energy Intelligence",
        description="Unified battery cell schematic synced directly with incoming DATA frame values plus PV voltage gauge.",
        default_enabled=True,
        default_order=1,
        default_size="Medium",
    ),
    "motor_kinematics": WidgetMetadata(
        id="motor_kinematics",
        name="Drive Motor Schematic",
        category="Energy Intelligence",
        description="Electrical & mechanical drive motor schematic showing current draw, voltage, and shaft state.",
        default_enabled=True,
        default_order=2,
        default_size="Medium",
    ),
    "weather_overview": WidgetMetadata(
        id="weather_overview",
        name="Meteorological Multi-Sensor",
        category="Weather Intelligence",
        description="Thermometer, Wind compass rose, Rain droplets, Barometer, and Solar Radiation.",
        default_enabled=True,
        default_order=3,
        default_size="Full",
    ),
    "kpi_grid": WidgetMetadata(
        id="kpi_grid",
        name="8 Solar Tracker KPI Metrics",
        category="Industrial Telemetry",
        description="Current Angle, Target Angle, Battery Voltage, Battery Current, PV Voltage, Motor Current, Design Cap, Battery SOC.",
        default_enabled=True,
        default_order=4,
        default_size="Full",
    ),
    "historical_trends": WidgetMetadata(
        id="historical_trends",
        name="Real-Time Performance Trends",
        category="Historical Performance",
        description="Dual-axis PyQtGraph power and voltage curves.",
        default_enabled=True,
        default_order=5,
        default_size="Full",
    ),
    "system_health": WidgetMetadata(
        id="system_health",
        name="Hardware Link & Sensor Health",
        category="Diagnostics & Alarms",
        description="Ethernet TCP/IP connection, WeatherCloud station link, and active safety alarm states.",
        default_enabled=True,
        default_order=6,
        default_size="Full",
    ),
}
