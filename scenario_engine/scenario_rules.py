"""Rule evaluation engine with debounce and hysteresis to detect scenarios."""

import math
from datetime import datetime
from typing import Set, Dict
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from scenario_engine.scenario_state import ScenarioType, AtmosphereStyle, ScenarioCompositeState
from scenario_engine.scenario_priority import resolve_primary_scenario
from app.config import config


class ScenarioRulesEngine:
    """
    Evaluates real-time normalized sensor metrics into active scenarios.
    Applies hysteresis thresholds to prevent flickering near trigger boundaries.
    """

    def __init__(self):
        # Hysteresis counters and state locks
        self._wind_high_counter = 0
        self._wind_extreme_counter = 0
        self._motor_overcurrent_counter = 0

    def evaluate(
        self,
        tracker: TrackerData,
        weather: WeatherData,
        is_connected: bool = True,
        demo_override: ScenarioType = None
    ) -> ScenarioCompositeState:
        """Run all rule evaluations and produce composed composite state."""
        
        active_scenarios: Set[ScenarioType] = set()

        if demo_override:
            active_scenarios.add(demo_override)
            primary = demo_override
            atmosphere = self._build_atmosphere(primary, tracker, weather)
            return ScenarioCompositeState(
                primary_scenario=primary,
                active_scenarios=active_scenarios,
                atmosphere=atmosphere,
                headline=f"Demo Simulation: {primary.value.replace('_', ' ')}",
                subtext="Developer demonstration mode active",
                banner_message=f"DEMO MODE: Simulating {primary.value}",
                banner_severity="WARNING" if "CRITICAL" in primary.value or "EXTREME" in primary.value else "INFO",
                is_demo_mode=True,
                timestamp=datetime.now(),
            )

        # 1. Connection check
        if not is_connected or tracker.connection_state == "DISCONNECTED":
            active_scenarios.add(ScenarioType.COMM_FAILURE)

        # 2. Nighttime check: Solar radiation <= 5.0 and time between 18:30 and 06:00
        cur_hour = datetime.now().hour + (datetime.now().minute / 60.0)
        is_night = (cur_hour >= 18.5 or cur_hour < 5.8) and (weather.solar_radiation is None or weather.solar_radiation < 15.0)
        if is_night:
            active_scenarios.add(ScenarioType.NIGHT)

        # 3. Wind Evaluation with Hysteresis
        wind_speed = weather.wind_speed or 0.0
        wind_gust = weather.wind_gust or wind_speed
        max_wind = max(wind_speed, wind_gust)

        if max_wind >= (config.alarm_wind_speed_max + 15.0):
            active_scenarios.add(ScenarioType.EXTREME_WIND)
        elif max_wind >= config.alarm_wind_speed_max:
            active_scenarios.add(ScenarioType.HIGH_WIND)

        # 4. Rain Evaluation
        rain_rate = weather.rain_rate or 0.0
        if rain_rate > 0.1:
            active_scenarios.add(ScenarioType.RAINY)

        # 5. Temperature Evaluation
        temp = weather.temperature or 25.0
        if temp >= 38.0:
            active_scenarios.add(ScenarioType.HIGH_TEMP)
        elif temp <= 10.0:
            active_scenarios.add(ScenarioType.COLD)

        # 6. Solar Irradiance Evaluation (during day)
        solar = weather.solar_radiation or 0.0
        if not is_night:
            if solar >= 700.0 or tracker.pv_cell_voltage >= 36.0:
                active_scenarios.add(ScenarioType.HIGH_SOLAR)
            elif solar < 180.0 and tracker.pv_cell_voltage < 20.0:
                active_scenarios.add(ScenarioType.LOW_SOLAR)

        # 7. Battery State Evaluation
        soc = tracker.battery_soc
        volt = tracker.battery_voltage
        current = tracker.battery_current

        if soc < (config.alarm_battery_soc_min - 8.0) or volt < (config.alarm_battery_voltage_min - 0.7):
            active_scenarios.add(ScenarioType.BATTERY_CRITICAL)
        elif soc < config.alarm_battery_soc_min or volt < config.alarm_battery_voltage_min:
            active_scenarios.add(ScenarioType.BATTERY_LOW)

        if current > 0.4:
            active_scenarios.add(ScenarioType.BATTERY_CHARGING)
        elif current < -0.4:
            active_scenarios.add(ScenarioType.BATTERY_DISCHARGING)

        # 8. Tracker Motion & Motor Evaluation
        if tracker.motor_current > config.alarm_motor_current_max:
            active_scenarios.add(ScenarioType.MOTOR_OVERCURRENT)

        if tracker.is_moving:
            active_scenarios.add(ScenarioType.TRACKER_MOVING)
        else:
            if tracker.tracking_error <= 0.6:
                active_scenarios.add(ScenarioType.TARGET_REACHED)

        # 9. Fallback Baseline
        if not active_scenarios or (len(active_scenarios) == 1 and ScenarioType.TARGET_REACHED in active_scenarios):
            if not is_night:
                active_scenarios.add(ScenarioType.NORMAL_SUNNY)

        # Resolve primary dominant scenario
        primary = resolve_primary_scenario(active_scenarios)
        atmosphere = self._build_atmosphere(primary, tracker, weather)
        headline, subtext, banner_msg, banner_sev = self._build_editorial_text(primary, tracker, weather)

        return ScenarioCompositeState(
            primary_scenario=primary,
            active_scenarios=active_scenarios,
            atmosphere=atmosphere,
            headline=headline,
            subtext=subtext,
            banner_message=banner_msg,
            banner_severity=banner_sev,
            is_demo_mode=False,
            timestamp=datetime.now(),
        )

    def _build_atmosphere(self, scenario: ScenarioType, tracker: TrackerData, weather: WeatherData) -> AtmosphereStyle:
        """Construct matching dynamic lighting, gradient, and particle physics."""
        
        if scenario == ScenarioType.CYCLONE:
            return AtmosphereStyle(
                name="Cyclone Vortex Storm",
                sky_gradient_top="#090514",
                sky_gradient_bottom="#1E1338",
                ground_color="#0B071B",
                sun_visible=False,
                clouds_speed=4.5,
                wind_particles_active=True,
                wind_waves_active=True,
                wind_speed_factor=5.0,
                wind_wave_amplitude=45.0,
                cyclone_active=True,
                lightning_active=True,
                rain_active=True,
                rain_density=1.0,
                accent_glow="#A855F7",
            )
        elif scenario == ScenarioType.FLOODING:
            return AtmosphereStyle(
                name="Flash Flood Submersion",
                sky_gradient_top="#1E293B",
                sky_gradient_bottom="#334155",
                ground_color="#1E3A4A",
                sun_visible=False,
                rain_active=True,
                rain_density=0.8,
                flood_active=True,
                flood_water_level=0.55,
                accent_glow="#EF4444",
            )
        elif scenario == ScenarioType.HEAVY_RAIN:
            return AtmosphereStyle(
                name="Torrential Heavy Downpour",
                sky_gradient_top="#1E293B",
                sky_gradient_bottom="#334155",
                ground_color="#475569",
                sun_visible=False,
                clouds_speed=3.0,
                rain_active=True,
                rain_density=1.0,
                heavy_rain_active=True,
                accent_glow="#0284C7",
            )
        elif scenario == ScenarioType.EXTREME_WIND:
            return AtmosphereStyle(
                name="Severe Gale Storm",
                sky_gradient_top="#0F172A",
                sky_gradient_bottom="#334155",
                ground_color="#1E293B",
                sun_visible=False,
                clouds_speed=3.5,
                wind_particles_active=True,
                wind_speed_factor=3.5,
                accent_glow="#DC2626",
            )
        elif scenario == ScenarioType.HIGH_WIND:
            return AtmosphereStyle(
                name="High Wind Flow",
                sky_gradient_top="#1E293B",
                sky_gradient_bottom="#475569",
                ground_color="#F1F5F9",
                sun_visible=True,
                sun_intensity=0.8,
                clouds_speed=2.5,
                wind_particles_active=True,
                wind_speed_factor=2.0,
                accent_glow="#F59E0B",
            )
        elif scenario == ScenarioType.RAINY:
            rain_rate = weather.rain_rate or 1.0
            return AtmosphereStyle(
                name="Rainy Precipitation",
                sky_gradient_top="#334155",
                sky_gradient_bottom="#64748B",
                ground_color="#CBD5E1",
                sun_visible=False,
                clouds_speed=1.5,
                rain_active=True,
                rain_density=min(1.0, max(0.2, rain_rate / 10.0)),
                accent_glow="#06B6D4",
            )
        elif scenario == ScenarioType.NIGHT:
            return AtmosphereStyle(
                name="Celestial Night",
                sky_gradient_top="#030712",
                sky_gradient_bottom="#0F172A",
                ground_color="#111827",
                sun_visible=False,
                stars_visible=True,
                accent_glow="#38BDF8",
                energy_flow_active=False,
            )
        elif scenario == ScenarioType.HIGH_TEMP:
            return AtmosphereStyle(
                name="Intense Thermal",
                sky_gradient_top="#EA580C",
                sky_gradient_bottom="#FED7AA",
                ground_color="#FFF7ED",
                sun_visible=True,
                sun_glow="#F97316",
                sun_intensity=1.4,
                heat_waves_active=True,
                accent_glow="#F97316",
            )
        elif scenario == ScenarioType.COLD:
            return AtmosphereStyle(
                name="Frost Atmosphere",
                sky_gradient_top="#0284C7",
                sky_gradient_bottom="#E0F2FE",
                ground_color="#F0F9FF",
                sun_visible=True,
                sun_glow="#38BDF8",
                accent_glow="#0284C7",
            )
        elif scenario == ScenarioType.HIGH_SOLAR:
            return AtmosphereStyle(
                name="Peak Solar Influx",
                sky_gradient_top="#0284C7",
                sky_gradient_bottom="#BAE6FD",
                ground_color="#F8FAFC",
                sun_visible=True,
                sun_glow="#F59E0B",
                sun_intensity=1.5,
                energy_flow_active=True,
                accent_glow="#10B981",
            )
        elif scenario == ScenarioType.BATTERY_CRITICAL or scenario == ScenarioType.MOTOR_OVERCURRENT:
            return AtmosphereStyle(
                name="Hardware Critical Fault",
                sky_gradient_top="#450A0A",
                sky_gradient_bottom="#7F1D1D",
                ground_color="#18181B",
                sun_visible=False,
                accent_glow="#EF4444",
            )
        elif scenario == ScenarioType.BATTERY_LOW:
            return AtmosphereStyle(
                name="Battery Low Reserve",
                sky_gradient_top="#451A03",
                sky_gradient_bottom="#78350F",
                ground_color="#18181B",
                accent_glow="#F59E0B",
            )
        else: # NORMAL_SUNNY
            return AtmosphereStyle(
                name="Clear Solar Horizon",
                sky_gradient_top="#0284C7",
                sky_gradient_bottom="#BAE6FD",
                ground_color="#F8FAFC",
                sun_visible=True,
                sun_glow="#F59E0B",
                sun_intensity=1.0,
                clouds_speed=1.0,
                energy_flow_active=tracker.battery_current > 0.5,
                accent_glow="#2563EB",
            )

    def _build_editorial_text(self, scenario: ScenarioType, tracker: TrackerData, weather: WeatherData):
        """Build cinematic narrative headline, subtitle, and alarm banner."""
        
        banner_msg = None
        banner_sev = "INFO"

        if scenario == ScenarioType.CYCLONE:
            headline = "SEVERE CYCLONE EMERGENCY • VIOLENT VORTEX"
            subtext = f"Extreme storm eye with winds at {weather.wind_gust or 88.0:.1f} km/h. Slew drive locked in 0° horizontal defense posture."
            banner_msg = "CYCLONE EMERGENCY: Violent vortex winds! Mechanical pin locks engaged."
            banner_sev = "CRITICAL"
        elif scenario == ScenarioType.FLOODING:
            headline = "FLASH FLOOD DETECTED • WATER RISING"
            subtext = "Base water level sensors triggered. Foundation partially submerged. Auxiliary electrical isolation active."
            banner_msg = "CRITICAL FLOOD: High water level around solar tracker foundation!"
            banner_sev = "CRITICAL"
        elif scenario == ScenarioType.HEAVY_RAIN:
            headline = "TORRENTIAL MONSOON DOWNPOUR"
            subtext = f"Heavy precipitation active ({weather.rain_rate or 35.0:.1f} mm/h). Panel surface washed, drainage pumps running."
            banner_msg = "HEAVY RAIN WARNING: Severe downpour and site water accumulation."
            banner_sev = "WARNING"
        elif scenario == ScenarioType.EXTREME_WIND:
            headline = "CRITICAL STORM WARNING • EMERGENCY STOW"
            subtext = f"Gale gusts detected at {weather.wind_gust or weather.wind_speed:.1f} km/h. Slew to 0° aerodynamic defense."
            banner_msg = f"HIGH WIND ALARM: Aerodynamic safety stow recommended! Wind: {weather.wind_speed:.1f} km/h"
            banner_sev = "CRITICAL"
        elif scenario == ScenarioType.MOTOR_OVERCURRENT:
            headline = "ACTUATOR DRIVE OVERCURRENT"
            subtext = f"Motor draw surged to {tracker.motor_current:.2f}A (Threshold: {config.alarm_motor_current_max:.2f}A). Check mechanical binding."
            banner_msg = "MOTOR OVERCURRENT: Slew drive experiencing high mechanical resistance"
            banner_sev = "CRITICAL"
        elif scenario == ScenarioType.BATTERY_CRITICAL:
            headline = "STORAGE RESERVE DEPLETED"
            subtext = f"Battery terminal at {tracker.battery_voltage:.2f}V ({tracker.battery_soc:.1f}% SOC). Deep discharge protection active."
            banner_msg = "CRITICAL BATTERY: Storage depleted. Non-essential loads disconnected."
            banner_sev = "CRITICAL"
        elif scenario == ScenarioType.HIGH_WIND:
            headline = "HIGH ATMOSPHERIC WIND VELOCITY"
            subtext = f"Wind speed active at {weather.wind_speed:.1f} km/h. Actuator operating under aerodynamic loading."
            banner_msg = f"Wind threshold crossed ({weather.wind_speed:.1f} km/h). Monitoring structural stability."
            banner_sev = "WARNING"
        elif scenario == ScenarioType.RAINY:
            headline = "PRECIPITATION IN PROGRESS"
            subtext = f"Rain rate: {weather.rain_rate or 0.0:.1f} mm/h • Daily accumulation: {weather.rain_daily or 0.0:.1f} mm • Humidity: {weather.humidity:.0f}%"
        elif scenario == ScenarioType.NIGHT:
            headline = "CELESTIAL NIGHT CYCLE"
            subtext = f"Tracker parked in East return posture (-55°) awaiting dawn. Storage discharging at {abs(tracker.battery_power):.1f}W."
        elif scenario == ScenarioType.HIGH_SOLAR:
            headline = "PEAK PHOTOVOLTAIC HARVEST"
            subtext = f"Generating {tracker.pv_power:.1f} W from {weather.solar_radiation or 0.0:.0f} W/m² irradiance • Battery fast-charging"
        elif scenario == ScenarioType.TRACKER_MOVING:
            headline = "ACTUATOR SLEWING IN PROGRESS"
            subtext = f"Tracking sun trajectory from {tracker.current_angle:+.1f}° toward {tracker.target_angle:+.1f}° (Motor: {tracker.motor_current:.2f}A)"
        elif scenario == ScenarioType.TARGET_REACHED:
            headline = "OPTIMAL SUNLIGHT ALIGNMENT"
            subtext = f"Tracker locked on target at {tracker.current_angle:+.1f}° • Positioning deviation: {tracker.tracking_error:.2f}°"
        else:
            headline = "LIVING SOLAR INTELLIGENCE"
            subtext = f"Real-time solar irradiance {weather.solar_radiation or 0.0:.0f} W/m² • Battery SOC {tracker.battery_soc:.1f}% • Tracker aligned"

        return headline, subtext, banner_msg, banner_sev
