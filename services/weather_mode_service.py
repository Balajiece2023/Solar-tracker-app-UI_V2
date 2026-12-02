"""Weather Mode & Dynamic Threshold Automation Service.

Monitors physical hardware frames (e.g. flood probe float == 1.0) and meteorological telemetry
(wind speed, precipitation rate & accumulation, temperature). Automatically transmits configured
Ethernet TCP SETANG-<raw> commands when any threshold hits, updates environmental dashboard
scenarios, resolves multi-threshold co-occurrence collisions, and restores Track Mode (LP-0,1)
after weather conditions remain continuously normal for a configurable verification duration (in minutes).
"""

import os
import json
import time
from typing import Dict, Any, Optional, Tuple, List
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
    degree-to-SETANG hardware command translation, collision resolution,
    flood probe detection, position commands, and automatic Track Mode recovery.
    """
    CALIBRATION_OFFSET = 95.0

    # Signals
    mode_triggered = Signal(str, str, str)        # mode_name, tx_cmd, environment
    tier_triggered = Signal(str, int, str, str)   # mode_name, level, tx_cmd, environment
    flood_detected = Signal(str)                  # message for modal popup
    collision_resolved = Signal(str, str)         # pair_name (e.g. "WIND+RAIN"), tx_cmd
    track_mode_restored = Signal(str)             # status message when LP-0,1 Track Mode resumes
    recovery_status_changed = Signal(dict)        # live recovery countdown state
    config_updated = Signal()

    DEFAULT_CONFIG = {
        "recovery_verify_minutes": 5.0,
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

    @classmethod
    def degree_to_setang(cls, deg: float) -> str:
        """Converts calibrated degree (-60° to +60°) into hardware command SETANG-<raw>."""
        clamped = max(-60.0, min(60.0, float(deg)))
        raw = int(round(clamped + cls.CALIBRATION_OFFSET))
        return f"SETANG-{raw}"

    @classmethod
    def setang_to_degree(cls, tx_cmd: str, default_deg: float = 0.0) -> float:
        """Extracts calibrated degree (-60° to +60°) from a SETANG-<raw> string."""
        cmd = str(tx_cmd or "").strip().upper()
        if cmd.startswith("SETANG-"):
            try:
                raw = float(cmd.split("SETANG-")[1].strip())
                return round(max(-60.0, min(60.0, raw - cls.CALIBRATION_OFFSET)), 1)
            except Exception:
                pass
        return float(default_deg)

    def __init__(self):
        super().__init__()
        self._config = self._load_config()
        self._last_trigger_times: Dict[str, float] = {}
        self._current_tiers: Dict[str, int] = {}
        self._cooldown_seconds = 15.0
        self._active_modes: set = set()
        self._in_weather_defense: bool = False
        self._normal_since_ts: Optional[float] = None
        self._latest_tracker_data: Optional[TrackerData] = None
        self._latest_weather_data: Optional[WeatherData] = None

        # Wire up listeners
        signals.tracker_data_updated.connect(self._on_tracker_data)
        signals.weather_data_updated.connect(self._on_weather_data)

        # Periodic 1s recovery verification timer
        self._recovery_timer = QTimer(self)
        self._recovery_timer.timeout.connect(self._check_recovery_countdown)
        self._recovery_timer.start(1000)

    def _load_config(self) -> Dict[str, Any]:
        """Loads configuration from JSON file or initializes defaults."""
        data = json.loads(json.dumps(self.DEFAULT_CONFIG))
        if os.path.exists(CONFIG_PATH):
            try:
                with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                    file_data = json.load(f)
                    if "recovery_verify_minutes" in file_data:
                        data["recovery_verify_minutes"] = float(file_data["recovery_verify_minutes"])
                    if "weather_modes" in file_data:
                        for k, v in file_data["weather_modes"].items():
                            if k in data["weather_modes"]:
                                data["weather_modes"][k].update(v)
                                if ("thresholds" not in v or len(v.get("thresholds", [])) < 3) and "thresholds" in self.DEFAULT_CONFIG["weather_modes"].get(k, {}):
                                    data["weather_modes"][k]["thresholds"] = json.loads(json.dumps(
                                        self.DEFAULT_CONFIG["weather_modes"][k]["thresholds"]
                                    ))
                            else:
                                data["weather_modes"][k] = v
                    if "collision_pairs" in file_data:
                        data["collision_pairs"].update(file_data["collision_pairs"])
                    if "position_modes" in file_data:
                        data["position_modes"].update(file_data["position_modes"])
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
            full_data["recovery_verify_minutes"] = float(self._config.get("recovery_verify_minutes", 5.0))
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
    def get_recovery_verify_minutes(self) -> float:
        return float(self._config.get("recovery_verify_minutes", 5.0))

    def set_recovery_verify_minutes(self, minutes: float) -> bool:
        self._config["recovery_verify_minutes"] = max(0.0, float(minutes))
        return self.save_config()

    def get_recovery_status(self) -> Dict[str, Any]:
        req_sec = self.get_recovery_verify_minutes() * 60.0
        elapsed = (time.time() - self._normal_since_ts) if self._normal_since_ts is not None else 0.0
        rem = max(0.0, req_sec - elapsed) if self._normal_since_ts is not None else req_sec
        return {
            "in_defense": self._in_weather_defense,
            "verifying": self._in_weather_defense and (self._normal_since_ts is not None),
            "elapsed_sec": elapsed,
            "required_sec": req_sec,
            "remaining_sec": rem,
            "active_modes": sorted(self._active_modes),
        }

    def get_mode_config(self, mode: str) -> Dict[str, Any]:
        return self._config.get("weather_modes", {}).get(mode.upper(), self.DEFAULT_CONFIG["weather_modes"].get(mode.upper(), {}))

    def update_mode_config(self, mode: str, new_cfg: Dict[str, Any]) -> bool:
        mode_upper = mode.upper()
        if "weather_modes" not in self._config:
            self._config["weather_modes"] = {}
        self._config["weather_modes"][mode_upper] = new_cfg
        # Reset trigger cooldown for this mode so updated thresholds take effect immediately
        self._last_trigger_times.pop(mode_upper, None)
        self._current_tiers.pop(mode_upper, None)
        saved = self.save_config()
        # Re-evaluate immediately against live telemetry if available
        if self._latest_weather_data:
            self._evaluate_all_thresholds()
        elif self._latest_tracker_data:
            self._on_tracker_data(self._latest_tracker_data)
        return saved

    def get_collision_pair_tx(self, pair_key: str) -> str:
        pairs = self._config.get("collision_pairs", {})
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
        """Dispatches a hardware TX command (e.g. SETANG-95, LP-0,1) over TCP/Provider."""
        cmd_str = tx_cmd.strip()
        if not cmd_str:
            return False
        # Ensure TrackerService is initialized so its signal listener receives commands
        try:
            import services.tracker_service  # noqa: F401
        except Exception:
            pass
        app_logger.info(f"[WeatherModeService] Dispatching TX Command: {cmd_str}")
        signals.tracker_command_sent.emit(cmd_str, 0.0)
        return True

    def send_angle_command(self, angle_deg: float) -> str:
        """Converts calibrated degree (-60..+60) to SETANG-<raw> and dispatches it."""
        cmd = self.degree_to_setang(angle_deg)
        self.send_tx_command(cmd)
        return cmd

    def trigger_mode_manually(self, mode: str) -> bool:
        """Immediately dispatches the configured mode TX command and activates its scenario."""
        cfg = self.get_mode_config(mode)
        if not cfg:
            return False
        tx_cmd = cfg.get("tx_cmd", "SETANG-95")
        env = cfg.get("environment", "NORMAL_SUNNY")

        self.send_tx_command(tx_cmd)
        if env:
            self.activate_scenario(env)

        self.mode_triggered.emit(mode.upper(), tx_cmd, env)
        app_logger.info(f"Manual execution for mode {mode}: TX='{tx_cmd}', Env='{env}'")
        return True

    # -------------------------------------------------------------------------
    # Telemetry Monitoring, Tier Evaluation & Normal Recovery Verification
    # -------------------------------------------------------------------------
    @Slot(object)
    def _on_tracker_data(self, data: TrackerData):
        self._latest_tracker_data = data
        flood_cfg = self.get_mode_config("FLOOD")

        # Check Hardware Flood Probe in 11th float field (aux_float == 1.0)
        if flood_cfg.get("enabled", True) and data.is_flood_detected:
            self._in_weather_defense = True
            self._normal_since_ts = None
            now = time.time()
            last_flood_time = self._last_trigger_times.get("FLOOD", 0.0)
            if now - last_flood_time > self._cooldown_seconds:
                self._last_trigger_times["FLOOD"] = now
                self._handle_flood_trigger(flood_cfg)
        elif self._in_weather_defense:
            # Re-evaluate combined state when flood clears
            self._evaluate_all_thresholds()

    def _handle_flood_trigger(self, flood_cfg: Dict[str, Any]):
        tx_cmd = flood_cfg.get("tx_cmd", "SETANG-95")
        env = flood_cfg.get("environment", "FLOODING")

        app_logger.warning("🚨 Physical Flood Probe Active on Pedestal! aux_float == 1.0")
        self._in_weather_defense = True
        self._normal_since_ts = None
        self._active_modes.add("FLOOD")

        # 1. Send configured Flood TX Command
        self.send_tx_command(tx_cmd)

        # 2. Activate Flood Scenario
        self.activate_scenario(env or "FLOODING")

        # 3. Emit Flood Detected signal for Modal Popup Notification
        deg = self.setang_to_degree(tx_cmd, 0.0)
        msg = (
            f"Physical flood water sensor triggered on pedestal!\n"
            f"Moved tracker to safety angle: {deg:+.1f}° ({tx_cmd})\n"
            f"Tracker held in protective posture."
        )
        self.flood_detected.emit(msg)
        self.mode_triggered.emit("FLOOD", tx_cmd, env)

    @Slot(object)
    def _on_weather_data(self, data: WeatherData):
        self._latest_weather_data = data
        self._evaluate_weather_thresholds(data)

    def _find_active_tier_wind(self, cfg: Dict[str, Any], wind_speed: float) -> Optional[Dict[str, Any]]:
        """Evaluates WIND against 3 threshold tiers (Level 3 -> Level 2 -> Level 1)."""
        thresholds = cfg.get("thresholds", [])
        if thresholds:
            sorted_t = sorted(thresholds, key=lambda x: x.get("level", 0), reverse=True)
            for t in sorted_t:
                val = float(t.get("threshold", 999.0))
                if wind_speed >= val:
                    return t
            return None
        single_th = float(cfg.get("threshold", 45.0))
        if wind_speed >= single_th:
            return {
                "level": 1,
                "label": "Wind Threshold",
                "threshold": single_th,
                "tx_cmd": cfg.get("tx_cmd", "SETANG-95"),
                "environment": cfg.get("environment", "HIGH_WIND"),
            }
        return None

    def _find_active_tier_rain(self, cfg: Dict[str, Any], rain_rate: float, rain_daily: float) -> Optional[Dict[str, Any]]:
        """Evaluates RAIN against 3 threshold tiers (Rate or Daily Accumulation)."""
        thresholds = cfg.get("thresholds", [])
        if thresholds:
            sorted_t = sorted(thresholds, key=lambda x: x.get("level", 0), reverse=True)
            for t in sorted_t:
                r_rate = float(t.get("threshold_rate", 999.0))
                r_daily = float(t.get("threshold_daily", 999.0))
                if rain_rate >= r_rate or rain_daily >= r_daily:
                    return t
            return None
        th_rate = float(cfg.get("threshold_rate", 15.0))
        th_daily = float(cfg.get("threshold_daily", 30.0))
        if rain_rate >= th_rate or rain_daily >= th_daily:
            return {
                "level": 1,
                "label": "Rain Threshold",
                "threshold_rate": th_rate,
                "threshold_daily": th_daily,
                "tx_cmd": cfg.get("tx_cmd", "SETANG-125"),
                "environment": cfg.get("environment", "RAINY"),
            }
        return None

    def _find_active_tier_snow(self, cfg: Dict[str, Any], temp: float) -> Optional[Dict[str, Any]]:
        """Evaluates SNOW against 3 threshold tiers (Temperature <= threshold)."""
        thresholds = cfg.get("thresholds", [])
        if thresholds:
            sorted_t = sorted(thresholds, key=lambda x: x.get("level", 0), reverse=True)
            for t in sorted_t:
                val = float(t.get("threshold", -999.0))
                if temp <= val:
                    return t
            return None
        single_th = float(cfg.get("threshold", 2.0))
        if temp <= single_th:
            return {
                "level": 1,
                "label": "Snow Threshold",
                "threshold": single_th,
                "tx_cmd": cfg.get("tx_cmd", "SETANG-145"),
                "environment": cfg.get("environment", "COLD"),
            }
        return None

    def _collect_active_triggers(self, weather_data: Optional[WeatherData]) -> List[Tuple[str, Dict[str, Any], Dict[str, Any]]]:
        """Collects all currently active threshold breaches across WIND, RAIN, SNOW, FLOOD."""
        active_triggers: List[Tuple[str, Dict[str, Any], Dict[str, Any]]] = []

        if weather_data is not None:
            # 1. Check WIND (3 Tiers)
            wind_cfg = self.get_mode_config("WIND")
            if wind_cfg.get("enabled", True):
                w_tier = self._find_active_tier_wind(wind_cfg, weather_data.wind_speed)
                if w_tier:
                    active_triggers.append(("WIND", w_tier, wind_cfg))
                else:
                    self._current_tiers["WIND"] = 0

            # 2. Check RAIN (3 Tiers: Rate or Daily Accumulation)
            rain_cfg = self.get_mode_config("RAIN")
            if rain_cfg.get("enabled", True):
                r_tier = self._find_active_tier_rain(rain_cfg, weather_data.rain_rate, getattr(weather_data, "rain_daily", 0.0))
                if r_tier:
                    active_triggers.append(("RAIN", r_tier, rain_cfg))
                else:
                    self._current_tiers["RAIN"] = 0

            # 3. Check SNOW (3 Tiers: Temperature <= threshold)
            snow_cfg = self.get_mode_config("SNOW")
            if snow_cfg.get("enabled", True):
                s_tier = self._find_active_tier_snow(snow_cfg, weather_data.temperature)
                if s_tier:
                    active_triggers.append(("SNOW", s_tier, snow_cfg))
                else:
                    self._current_tiers["SNOW"] = 0

        # 4. Check FLOOD from tracker (Single tier: aux_float == 1.0)
        if self._latest_tracker_data and self._latest_tracker_data.is_flood_detected:
            flood_cfg = self.get_mode_config("FLOOD")
            if flood_cfg.get("enabled", True):
                flood_tier = {
                    "level": 1,
                    "label": "Hardware Flood Water Probe",
                    "tx_cmd": flood_cfg.get("tx_cmd", "SETANG-95"),
                    "environment": flood_cfg.get("environment", "FLOODING"),
                }
                active_triggers.append(("FLOOD", flood_tier, flood_cfg))

        return active_triggers

    def _evaluate_all_thresholds(self):
        """Re-evaluates using latest cached telemetry."""
        self._evaluate_weather_thresholds(self._latest_weather_data)

    def _evaluate_weather_thresholds(self, data: Optional[WeatherData]):
        """Evaluates live readings, dispatches TX on threshold hits, and manages normal Track recovery."""
        active_triggers = self._collect_active_triggers(data)
        self._active_modes = {t[0] for t in active_triggers}

        now = time.time()

        if not active_triggers:
            # Sensor values are currently back to normal!
            if self._in_weather_defense:
                if self._normal_since_ts is None:
                    self._normal_since_ts = now
                    req_min = self.get_recovery_verify_minutes()
                    app_logger.info(
                        f"Weather values returned to normal. Starting {req_min:.1f} min verification window before Track Mode (LP-0,1)."
                    )
                self._check_recovery_countdown()
            return

        # Threshold(s) exceeded -> Enter/maintain defense mode & cancel any recovery countdown!
        self._in_weather_defense = True
        if self._normal_since_ts is not None:
            app_logger.info("Weather threshold re-triggered during recovery verification! Resetting countdown.")
            self._normal_since_ts = None
            self.recovery_status_changed.emit(self.get_recovery_status())

        # CASE A: Multiple Thresholds Active Simultaneously (Collision / Co-occurrence)
        if len(active_triggers) >= 2:
            mode_names = [t[0] for t in active_triggers]
            pair_key = f"{mode_names[0]}+{mode_names[1]}"
            last_pair_time = self._last_trigger_times.get(pair_key, 0.0)

            tiers_changed = any(
                t[1].get("level", 1) != self._current_tiers.get(t[0], 0)
                for t in active_triggers
            )

            if tiers_changed or (now - last_pair_time > self._cooldown_seconds):
                self._last_trigger_times[pair_key] = now
                for t in active_triggers:
                    self._current_tiers[t[0]] = t[1].get("level", 1)

                tx_cmd = self.get_collision_pair_tx(pair_key)
                app_logger.warning(f"Multiple thresholds met simultaneously ({pair_key})! Dispatched TX: {tx_cmd}")

                self.send_tx_command(tx_cmd)

                sorted_triggers = sorted(active_triggers, key=lambda t: t[2].get("priority", 99))
                top_env = sorted_triggers[0][1].get("environment", "HIGH_WIND")
                self.activate_scenario(top_env)

                self.collision_resolved.emit(pair_key, tx_cmd)
                self.mode_triggered.emit(pair_key, tx_cmd, top_env)

        # CASE B: Single Threshold Active
        elif len(active_triggers) == 1:
            name, tier, parent_cfg = active_triggers[0]
            level = tier.get("level", 1)
            prev_level = self._current_tiers.get(name, 0)
            last_time = self._last_trigger_times.get(name, 0.0)

            tier_changed = (level != prev_level)
            cooldown_passed = (now - last_time > self._cooldown_seconds)

            if tier_changed or cooldown_passed:
                self._current_tiers[name] = level
                self._last_trigger_times[name] = now
                tx_cmd = tier.get("tx_cmd", parent_cfg.get("tx_cmd", "SETANG-95"))
                env = tier.get("environment", parent_cfg.get("environment", ""))

                app_logger.info(f"Threshold Level {level} hit for mode {name}! Dispatched TX: {tx_cmd}, Env: {env}")
                self.send_tx_command(tx_cmd)
                if env:
                    self.activate_scenario(env)
                self.mode_triggered.emit(name, tx_cmd, env)
                self.tier_triggered.emit(name, level, tx_cmd, env)

    def _check_recovery_countdown(self):
        """Checks if conditions remained continuously normal for recovery_verify_minutes, then starts Track Mode."""
        if not self._in_weather_defense or self._normal_since_ts is None:
            return

        # Re-verify current state is still completely normal before firing
        still_active = self._collect_active_triggers(self._latest_weather_data)
        if still_active:
            self._normal_since_ts = None
            self.recovery_status_changed.emit(self.get_recovery_status())
            return

        req_min = self.get_recovery_verify_minutes()
        req_sec = max(0.0, req_min * 60.0)
        elapsed = time.time() - self._normal_since_ts

        self.recovery_status_changed.emit(self.get_recovery_status())

        if elapsed >= req_sec:
            app_logger.info(
                f"Weather normal verified for {req_min:.1f} minute(s). Restoring Track Mode (LP-0,1)!"
            )
            self._in_weather_defense = False
            self._normal_since_ts = None
            self._active_modes.clear()
            self._current_tiers.clear()
            self._last_trigger_times.clear()

            # Restore dashboard scenario & engage hardware Track Mode (LP-0,1)
            scenario_manager.clear_demo_override()
            self.send_tx_command("LP-0,1")

            msg = f"Weather normal verified ({req_min:.1f} min). Automatically started Track Mode."
            self.track_mode_restored.emit(msg)
            self.recovery_status_changed.emit(self.get_recovery_status())


weather_mode_service = WeatherModeService()
