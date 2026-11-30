"""Weather Mode & Dynamic Threshold Automation Service.

Monitors physical hardware frames (e.g. flood probe float == 1.0) and meteorological telemetry
(wind speed, precipitation rate & accumulation, temperature). Automatically transmits configured
Ethernet TCP commands, updates environmental dashboard scenarios, and resolves multi-threshold
co-occurrence collisions according to user-defined priority matrices.
"""

import os
import json
import time
from typing import Dict, Any, Optional, Tuple, List
from datetime import datetime
from PySide6.QtCore import QObject, Signal, Slot, QTimer
from core.logger import app_logger
from core.signals import signals
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from models.tracker_model import TrackerData
from models.weather_model import WeatherData


CONFIG_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tracker_config.json")


class WeatherModeService(QObject):
    """
    Central service for Weather Modes (WIND, RAIN, FLOOD, SNOW),
    collision resolution, flood probe detection, and position commands.
    """
    # Signals
    mode_triggered = Signal(str, str, str)  # mode_name, tx_cmd, environment
    flood_detected = Signal(str)            # message for modal popup
    collision_resolved = Signal(str, str)   # pair_name (e.g. "WIND+RAIN"), tx_cmd
    config_updated = Signal()

    DEFAULT_CONFIG = {
        "position_modes": {
            "east_tx": "SETANG-50",
            "west_tx": "SETANG-140",
            "flat_tx": "SETANG-95",
        },
        "weather_modes": {
            "WIND": {
                "name": "WIND",
                "param_label": "Wind Speed (km/h)",
                "operator": ">",
                "enabled": True,
                "priority": 2,
                "thresholds": [
                    {
                        "level": 1,
                        "label": "Level 1: Moderate Wind",
                        "threshold": 35.0,
                        "tx_cmd": "SETANG-65",
                        "environment": "HIGH_WIND",
                    },
                    {
                        "level": 2,
                        "label": "Level 2: High Wind",
                        "threshold": 55.0,
                        "tx_cmd": "SETANG-80",
                        "environment": "EXTREME_WIND",
                    },
                    {
                        "level": 3,
                        "label": "Level 3: Gale / Storm Force",
                        "threshold": 75.0,
                        "tx_cmd": "SETANG-95",
                        "environment": "CYCLONE",
                    },
                ],
                "threshold": 35.0,
                "tx_cmd": "SETANG-65",
                "environment": "HIGH_WIND",
            },
            "RAIN": {
                "name": "RAIN",
                "param_label": "Precipitation & Accumulation",
                "operator": ">",
                "enabled": True,
                "priority": 3,
                "thresholds": [
                    {
                        "level": 1,
                        "label": "Level 1: Light Rain (Wash)",
                        "threshold_rate": 5.0,
                        "threshold_daily": 10.0,
                        "tx_cmd": "SETANG-110",
                        "environment": "RAINY",
                    },
                    {
                        "level": 2,
                        "label": "Level 2: Heavy Rain (Drain Runoff)",
                        "threshold_rate": 20.0,
                        "threshold_daily": 30.0,
                        "tx_cmd": "SETANG-125",
                        "environment": "HEAVY_RAIN",
                    },
                    {
                        "level": 3,
                        "label": "Level 3: Torrential Storm (Steep Shed)",
                        "threshold_rate": 45.0,
                        "threshold_daily": 60.0,
                        "tx_cmd": "SETANG-140",
                        "environment": "HEAVY_RAIN",
                    },
                ],
                "threshold_rate": 5.0,
                "threshold_daily": 10.0,
                "tx_cmd": "SETANG-110",
                "environment": "RAINY",
            },
            "FLOOD": {
                "name": "FLOOD",
                "param_label": "Hardware Flood Water Probe (float == 1.0)",
                "operator": "==",
                "threshold": 1.0,
                "tx_cmd": "SETANG-95",
                "environment": "FLOODING",
                "priority": 1,
                "enabled": True,
            },
            "SNOW": {
                "name": "SNOW",
                "param_label": "Temperature (°C)",
                "operator": "<=",
                "enabled": True,
                "priority": 4,
                "thresholds": [
                    {
                        "level": 1,
                        "label": "Level 1: Cold Frost Warning",
                        "threshold": 3.0,
                        "tx_cmd": "SETANG-115",
                        "environment": "COLD",
                    },
                    {
                        "level": 2,
                        "label": "Level 2: Freezing / Snow Risk",
                        "threshold": 0.0,
                        "tx_cmd": "SETANG-135",
                        "environment": "COLD",
                    },
                    {
                        "level": 3,
                        "label": "Level 3: Deep Freeze / Blizzard",
                        "threshold": -5.0,
                        "tx_cmd": "SETANG-150",
                        "environment": "COLD",
                    },
                ],
                "threshold": 3.0,
                "tx_cmd": "SETANG-115",
                "environment": "COLD",
            },
        },
        "collision_pairs": {
            "WIND+RAIN": "SETANG-95",
            "WIND+FLOOD": "SETANG-95",
            "RAIN+FLOOD": "SETANG-95",
            "WIND+SNOW": "SETANG-95",
            "RAIN+SNOW": "SETANG-125",
        },
    }

    def __init__(self):
        super().__init__()
        self._config = self._load_config()
        self._last_trigger_times: Dict[str, float] = {}
        self._cooldown_seconds = 15.0  # Prevent rapid command spamming
        self._active_modes: set = set()
        self._latest_tracker_data: Optional[TrackerData] = None
        self._latest_weather_data: Optional[WeatherData] = None

        # Wire up listeners
        signals.tracker_data_updated.connect(self._on_tracker_data)
        signals.weather_data_updated.connect(self._on_weather_data)

    def _load_config(self) -> Dict[str, Any]:
        """Loads configuration from JSON file or initializes defaults."""
        data = dict(self.DEFAULT_CONFIG)
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    file_data = json.load(f)
                    if "weather_modes" in file_data:
                        data["weather_modes"] = file_data["weather_modes"]
                    if "collision_pairs" in file_data:
                        data["collision_pairs"] = file_data["collision_pairs"]
                    if "position_modes" in file_data:
                        data["position_modes"] = file_data["position_modes"]
            except Exception as e:
                app_logger.error(f"Error loading weather mode config from {CONFIG_PATH}: {e}")
        return data

    def save_config(self) -> bool:
        """Persists current mode configuration to tracker_config.json."""
        try:
            full_data = {}
            if os.path.exists(CONFIG_PATH):
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    full_data = json.load(f)
            full_data["weather_modes"] = self._config.get("weather_modes", self.DEFAULT_CONFIG["weather_modes"])
            full_data["collision_pairs"] = self._config.get("collision_pairs", self.DEFAULT_CONFIG["collision_pairs"])
            full_data["position_modes"] = self._config.get("position_modes", self.DEFAULT_CONFIG["position_modes"])
            with open(CONFIG_PATH, "w", encoding="utf-8") as f:
                json.dump(full_data, f, indent=4)
            app_logger.info("WeatherModeService configuration successfully saved to disk.")
            self.config_updated.emit()
            return True
        except Exception as e:
            app_logger.error(f"Failed to persist weather mode config: {e}")
            return False

    # -------------------------------------------------------------------------
    # Getters & Setters
    # -------------------------------------------------------------------------
    def get_mode_config(self, mode: str) -> Dict[str, Any]:
        return self._config.get("weather_modes", {}).get(mode.upper(), self.DEFAULT_CONFIG["weather_modes"].get(mode.upper(), {}))

    def update_mode_config(self, mode: str, new_cfg: Dict[str, Any]) -> bool:
        mode_upper = mode.upper()
        if "weather_modes" not in self._config:
            self._config["weather_modes"] = {}
        self._config["weather_modes"][mode_upper] = new_cfg
        return self.save_config()

    def get_collision_pair_tx(self, pair_key: str) -> str:
        pairs = self._config.get("collision_pairs", {})
        # check both orderings, e.g. "WIND+RAIN" or "RAIN+WIND"
        if pair_key in pairs:
            return pairs[pair_key]
        parts = pair_key.split("+")
        if len(parts) == 2:
            rev = f"{parts[1]}+{parts[0]}"
            if rev in pairs:
                return pairs[rev]
        return "SETANG-95"

    def set_collision_pair_tx(self, pair_key: str, tx_cmd: str) -> bool:
        if "collision_pairs" not in self._config:
            self._config["collision_pairs"] = {}
        self._config["collision_pairs"][pair_key] = tx_cmd.strip()
        return self.save_config()

    def get_all_collision_pairs(self) -> Dict[str, str]:
        return dict(self._config.get("collision_pairs", self.DEFAULT_CONFIG["collision_pairs"]))

    def get_position_modes(self) -> Dict[str, str]:
        return dict(self._config.get("position_modes", self.DEFAULT_CONFIG["position_modes"]))

    def update_position_modes(self, east_tx: str, west_tx: str, flat_tx: str) -> bool:
        self._config["position_modes"] = {
            "east_tx": east_tx.strip(),
            "west_tx": west_tx.strip(),
            "flat_tx": flat_tx.strip(),
        }
        return self.save_config()

    def activate_scenario(self, env_str: str):
        """Activates visual environment scenario by code name."""
        if not env_str:
            return
        sc_enum = None
        clean_code = env_str.strip().upper()
        try:
            sc_enum = ScenarioType[clean_code]
        except (KeyError, ValueError):
            try:
                sc_enum = ScenarioType(clean_code)
            except Exception:
                pass
        if sc_enum:
            scenario_manager.set_demo_override(sc_enum)

    # -------------------------------------------------------------------------
    # Command Dispatcher
    # -------------------------------------------------------------------------
    def send_tx_command(self, tx_cmd: str) -> bool:
        """Dispatches a raw or high-level command through the communication channel."""
        cmd_str = tx_cmd.strip()
        if not cmd_str:
            return False
        app_logger.info(f"[WeatherModeService] Dispatching TX Command: {cmd_str}")
        signals.tracker_command_sent.emit(cmd_str, 0.0)
        return True

    def trigger_mode_manually(self, mode: str) -> bool:
        """
        Triggered when user clicks 'Start' in the configuration dialog.
        Immediately dispatches the configured TX command and activates scenario.
        """
        cfg = self.get_mode_config(mode)
        if not cfg:
            return False
        tx_cmd = cfg.get("tx_cmd", "SETANG-95")
        env = cfg.get("environment", "NORMAL_SUNNY")

        # 1. Send TX Command over Ethernet TCP
        self.send_tx_command(tx_cmd)

        # 2. Activate Environment Scenario
        if env:
            self.activate_scenario(env)

        # 3. Emit mode triggered signal
        self.mode_triggered.emit(mode.upper(), tx_cmd, env)
        app_logger.info(f"Manual execution for mode {mode}: TX='{tx_cmd}', Env='{env}'")
        return True

    # -------------------------------------------------------------------------
    # Telemetry Monitoring & Automated Threshold Evaluation
    # -------------------------------------------------------------------------
    @Slot(object)
    def _on_tracker_data(self, data: TrackerData):
        self._latest_tracker_data = data
        flood_cfg = self.get_mode_config("FLOOD")

        # Check Hardware Flood Probe in 11th float field (aux_float == 1.0)
        if flood_cfg.get("enabled", True) and data.is_flood_detected:
            now = time.time()
            last_flood_time = self._last_trigger_times.get("FLOOD", 0.0)
            if now - last_flood_time > self._cooldown_seconds:
                self._last_trigger_times["FLOOD"] = now
                self._handle_flood_trigger(flood_cfg)

    def _handle_flood_trigger(self, flood_cfg: Dict[str, Any]):
        tx_cmd = flood_cfg.get("tx_cmd", "SETANG-95")
        env = flood_cfg.get("environment", "FLOODING")

        app_logger.warning("🚨 Physical Flood Probe Active on Pedestal! aux_float == 1.0")

        # 1. Send configured Flood TX Command
        self.send_tx_command(tx_cmd)

        # 2. Activate Flood Scenario
        self.activate_scenario(env or "FLOODING")

        # 3. Emit Flood Detected signal for Modal Popup Notification
        msg = f"Physical flood water sensor triggered on pedestal!\nTransmitted Emergency Command: {tx_cmd}\nTracker elevated to safe stow flat position."
        self.flood_detected.emit(msg)
        self.mode_triggered.emit("FLOOD", tx_cmd, env)

    @Slot(object)
    def _on_weather_data(self, data: WeatherData):
        self._latest_weather_data = data
        self._evaluate_weather_thresholds(data)

    def _evaluate_weather_thresholds(self, data: WeatherData):
        """Evaluates live meteorological readings and checks for collisions."""
        active_triggers: List[Tuple[str, Dict[str, Any]]] = []

        # 1. Check WIND
        wind_cfg = self.get_mode_config("WIND")
        if wind_cfg.get("enabled", True):
            thresh = float(wind_cfg.get("threshold", 45.0))
            if data.wind_speed >= thresh:
                active_triggers.append(("WIND", wind_cfg))

        # 2. Check RAIN (Rate or Daily Accumulation)
        rain_cfg = self.get_mode_config("RAIN")
        if rain_cfg.get("enabled", True):
            thresh_rate = float(rain_cfg.get("threshold_rate", 15.0))
            thresh_daily = float(rain_cfg.get("threshold_daily", 30.0))
            if data.rain_rate >= thresh_rate or getattr(data, "rain_daily", 0.0) >= thresh_daily:
                active_triggers.append(("RAIN", rain_cfg))

        # 3. Check SNOW (Temperature <= threshold)
        snow_cfg = self.get_mode_config("SNOW")
        if snow_cfg.get("enabled", True):
            thresh_temp = float(snow_cfg.get("threshold", 2.0))
            if data.temperature <= thresh_temp:
                active_triggers.append(("SNOW", snow_cfg))

        # 4. Check FLOOD from tracker
        if self._latest_tracker_data and self._latest_tracker_data.is_flood_detected:
            flood_cfg = self.get_mode_config("FLOOD")
            if flood_cfg.get("enabled", True):
                active_triggers.append(("FLOOD", flood_cfg))

        if not active_triggers:
            return

        now = time.time()

        # CASE A: Multiple Thresholds Active Simultaneously (Collision / Co-occurrence)
        if len(active_triggers) >= 2:
            mode_names = [t[0] for t in active_triggers]
            pair_key = f"{mode_names[0]}+{mode_names[1]}"
            last_pair_time = self._last_trigger_times.get(pair_key, 0.0)

            if now - last_pair_time > self._cooldown_seconds:
                self._last_trigger_times[pair_key] = now
                tx_cmd = self.get_collision_pair_tx(pair_key)
                app_logger.warning(f"Multiple thresholds met simultaneously ({pair_key})! Dispatched saved collision TX: {tx_cmd}")

                # Dispatch saved pair TX
                self.send_tx_command(tx_cmd)

                # Prioritize environment of highest priority mode
                sorted_triggers = sorted(active_triggers, key=lambda t: t[1].get("priority", 99))
                top_env = sorted_triggers[0][1].get("environment", "HIGH_WIND")
                self.activate_scenario(top_env)

                self.collision_resolved.emit(pair_key, tx_cmd)
                self.mode_triggered.emit(pair_key, tx_cmd, top_env)

        # CASE B: Single Threshold Active
        elif len(active_triggers) == 1:
            name, cfg = active_triggers[0]
            last_time = self._last_trigger_times.get(name, 0.0)
            if now - last_time > self._cooldown_seconds:
                self._last_trigger_times[name] = now
                tx_cmd = cfg.get("tx_cmd", "SETANG-95")
                env = cfg.get("environment", "")
                app_logger.info(f"Threshold exceeded for mode {name}! Dispatched TX: {tx_cmd}")

                self.send_tx_command(tx_cmd)
                if env:
                    self.activate_scenario(env)
                self.mode_triggered.emit(name, tx_cmd, env)


weather_mode_service = WeatherModeService()
