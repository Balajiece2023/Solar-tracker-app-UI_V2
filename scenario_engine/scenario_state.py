"""Scenario state definitions, composite contexts, and atmospheric styles."""

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Dict, List, Set, Optional


class ScenarioType(str, Enum):
    # Atmospheric & Weather Scenarios
    NORMAL_SUNNY = "NORMAL_SUNNY"           # Scenario A: Clean, calm sunny day
    HIGH_WIND = "HIGH_WIND"                 # Scenario B: Wind crossing threshold
    EXTREME_WIND = "EXTREME_WIND"           # Scenario C: Severe storm, panel stow alert
    RAINY = "RAINY"                         # Scenario D: Precipitation active
    HEAVY_RAIN = "HEAVY_RAIN"               # Scenario T: Torrential downpour & heavy mist
    FLOODING = "FLOODING"                   # Scenario S: Flood waters rising over tracker pedestal
    CYCLONE = "CYCLONE"                     # Scenario U: Extreme cyclone spiral vortex & lightning
    HIGH_TEMP = "HIGH_TEMP"                 # Scenario E: Heat wave shimmer
    COLD = "COLD"                           # Scenario F: Frosty cool atmosphere
    HIGH_SOLAR = "HIGH_SOLAR"               # Scenario G: Intense irradiance & energy flow
    LOW_SOLAR = "LOW_SOLAR"                 # Scenario H: Overcast / low solar energy
    NIGHT = "NIGHT"                         # Scenario P: Celestial night, stars & moon

    # Energy & Battery Scenarios
    BATTERY_CHARGING = "BATTERY_CHARGING"   # Scenario I: Energy flowing in
    BATTERY_DISCHARGING = "BATTERY_DISCHARGING" # Scenario J: Outward power draw
    BATTERY_LOW = "BATTERY_LOW"             # Scenario K: Amber SOC warning
    BATTERY_CRITICAL = "BATTERY_CRITICAL"   # Scenario L: Red voltage/SOC alarm

    # Mechanical & Hardware Scenarios
    TRACKER_MOVING = "TRACKER_MOVING"       # Scenario M: Slewing towards target
    TARGET_REACHED = "TARGET_REACHED"       # Scenario N: Settled within deadband
    MOTOR_OVERCURRENT = "MOTOR_OVERCURRENT" # Scenario O: Actuator binding alert
    COMM_FAILURE = "COMM_FAILURE"           # Scenario Q: Connection lost / stale
    SENSOR_UNAVAILABLE = "SENSOR_UNAVAILABLE" # Scenario R: Sensor disconnected / NaN


@dataclass
class AtmosphereStyle:
    """Atmospheric visual parameters passed to backgrounds and widgets."""
    name: str
    sky_gradient_top: str
    sky_gradient_bottom: str
    ground_color: str
    sun_visible: bool = True
    sun_glow: str = "#F59E0B"
    sun_intensity: float = 1.0
    clouds_visible: bool = True
    clouds_speed: float = 1.0
    rain_active: bool = False
    rain_density: float = 0.0
    wind_particles_active: bool = False
    wind_speed_factor: float = 1.0
    heat_waves_active: bool = False
    stars_visible: bool = False
    accent_glow: str = "#2563EB"
    energy_flow_active: bool = False
    flood_active: bool = False
    flood_water_level: float = 0.0          # 0.0 to 1.0 water depth ratio
    heavy_rain_active: bool = False
    cyclone_active: bool = False
    lightning_active: bool = False
    wind_waves_active: bool = False
    wind_wave_amplitude: float = 0.0


@dataclass
class ScenarioCompositeState:
    """Active scenario state combining primary dominant scenario and all concurrent flags."""
    primary_scenario: ScenarioType = ScenarioType.NORMAL_SUNNY
    active_scenarios: Set[ScenarioType] = field(default_factory=lambda: {ScenarioType.NORMAL_SUNNY})
    atmosphere: AtmosphereStyle = field(default_factory=lambda: AtmosphereStyle(
        name="Normal Sunny",
        sky_gradient_top="#38BDF8",
        sky_gradient_bottom="#BAE6FD",
        ground_color="#F8FAFC",
        sun_visible=True,
        sun_glow="#F59E0B",
        accent_glow="#2563EB",
    ))
    headline: str = "Optimal Solar Harvesting"
    subtext: str = "Atmospheric conditions nominal • High tracking efficiency"
    banner_message: Optional[str] = None
    banner_severity: str = "INFO"
    is_demo_mode: bool = False
    timestamp: datetime = field(default_factory=datetime.now)

    def has_scenario(self, scenario: ScenarioType) -> bool:
        return scenario in self.active_scenarios
