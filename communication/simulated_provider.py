"""Realistic high-fidelity Solar Tracker Simulation Engine.

Simulates real-world solar tracking mechanics, PV generation curves,
motor dynamics, battery charging/discharging states, and hardware DATA- frames
with exact V1 hardware protocol compatibility:
- Raw angle calibration offset (+95°)
- Real-time convergence of measured position to setpoint
- 12V-16.8V battery voltage band and cell charging current
- Active motor draw (~850mA) vs idle motor draw (~210mA)
- Full support for V1 commands: SETANG-, LP-, CFG-, SETRTC
"""

import math
import random
import re
import time
import json
from datetime import datetime
from typing import Optional
from communication.base_provider import BaseTrackerProvider
from communication.tcp_receiver import TcpPacketParser, is_night_pv_window
from models.tracker_model import TrackerData
from core.constants import TrackerMode, ConnectionState
from core.signals import signals
from core.logger import app_logger


class SimulatedProvider(BaseTrackerProvider):
    """
    Simulates real-world solar tracking mechanics, PV generation curves,
    motor dynamics, battery charging/discharging states, and hardware DATA- frames.
    """

    def __init__(self, update_interval_ms: int = 1000, speed_factor: float = 1.0):
        self.update_interval_ms = update_interval_ms
        self.speed_factor = speed_factor
        self._is_running = False
        self._connection_state = ConnectionState.DISCONNECTED

        # Raw hardware parameters (0° = 95, -45° = 50)
        self.sim_current_angle: int = 50
        self.sim_target_angle: int = 50
        self.sim_soc: int = 85
        self.sim_vcell: int = 14250        # 14.25V in mV
        self.sim_current_ma: int = -350    # Battery current in mA
        self.sim_design_cap: int = 1500
        self.sim_rem_cap: int = 1275
        self.sim_pv_voltage: int = 21500   # 21.5V PV open circuit in mV
        self.sim_motor_current: int = 210  # Idle motor current in mA
        self.sim_loop: int = 0
        self.sim_track: int = 1

        self.sim_min_angle: float = 35.0   # -60° + 95°
        self.sim_max_angle: float = 155.0  # +60° + 95°
        self.sim_latitude: float = 13.0827
        self.sim_longitude: float = 80.2707

        self._packet_count: int = 0
        self._counter: int = 0
        self._last_tick_time: float = time.time()
        self._last_data: Optional[TrackerData] = None
        self._last_raw_frame: str = ""

    def connect(self) -> bool:
        self._is_running = True
        self._connection_state = ConnectionState.SIMULATING
        self._last_tick_time = time.time()
        app_logger.info("Simulated Tracker Provider initialized and running.")
        return True

    def disconnect(self) -> None:
        self._is_running = False
        self._connection_state = ConnectionState.DISCONNECTED
        app_logger.info("Simulated Tracker Provider stopped.")

    def is_connected(self) -> bool:
        return self._is_running

    def get_connection_state(self) -> ConnectionState:
        return self._connection_state

    def get_latest_data(self) -> Optional[TrackerData]:
        return self._last_data

    @property
    def last_raw_frame(self) -> str:
        return self._last_raw_frame

    def set_speed_factor(self, factor: float):
        self.speed_factor = max(0.1, min(factor, 50.0))

    def send_weather_record(self, data, format_type: str = "WXDATA") -> bool:
        """Simulate transferring weather station record over Ethernet."""
        if not data:
            return False
        fmt = (format_type or "WXDATA").upper()
        if fmt == "JSON":
            payload = json.dumps({
                "type": "WEATHER_RECORD",
                "timestamp": getattr(data, "timestamp", datetime.now()).isoformat(),
                "temperature": getattr(data, "temperature", 0.0),
                "wind_speed": getattr(data, "wind_speed", 0.0),
                "wind_direction": getattr(data, "wind_direction", 0.0),
                "rain_rate": getattr(data, "rain_rate", 0.0),
                "pressure": getattr(data, "pressure", 0.0),
                "humidity": getattr(data, "humidity", 0.0),
                "solar_radiation": getattr(data, "solar_radiation", 0.0) or 0.0,
                "uv_index": getattr(data, "uv_index", 0.0) or 0.0,
            })
        elif fmt == "CSV":
            payload = f"WX-{data.temperature:.1f},{data.wind_speed:.1f},{data.wind_direction:.1f},{data.rain_rate:.1f},{data.pressure:.1f},{data.humidity:.1f},{getattr(data, 'solar_radiation', 0.0) or 0.0:.1f},{getattr(data, 'uv_index', 0.0) or 0.0:.1f}"
        else:
            payload = f"WXDATA-TEMP:{data.temperature:.1f},WIND:{data.wind_speed:.1f},GUST:{getattr(data, 'wind_gust', 0.0) or 0.0:.1f},DIR:{int(data.wind_direction)},RAIN:{data.rain_rate:.1f},PRESS:{data.pressure:.1f},HUM:{int(data.humidity)},SOLAR:{getattr(data, 'solar_radiation', 0.0) or 0.0:.1f},UV:{getattr(data, 'uv_index', 0.0) or 0.0:.1f}"

        app_logger.info(f"Simulated Ethernet transfer of weather record: {payload}")
        self._packet_count += 1
        return True

    def send_command(self, command: str, value: float = 0.0) -> bool:
        """Handle control commands (e.g. set target angle, change mode, CFG)."""
        app_logger.info(f"Simulation received command: {command} with value: {value}")
        cmd_clean = command.strip()
        comment = ""

        if cmd_clean == "set_target_angle":
            calibrated = int(round(value + 95.0))
            self.sim_target_angle = max(35, min(calibrated, 155))
            comment = f"Set target angle to {value:+.1f}° (raw {calibrated})"
            signals.comm_frame_logged.emit("TX", f"SETANG-{calibrated}", comment)
            return True

        elif cmd_clean.startswith("SETANG-"):
            try:
                ang_val = int(cmd_clean.split("SETANG-")[1].strip())
                self.sim_target_angle = max(35, min(ang_val, 155))
                comment = f"Set target angle to {ang_val - 95.0:+.1f}° (raw {ang_val})"
                signals.comm_frame_logged.emit("TX", cmd_clean, comment)
                return True
            except Exception:
                return False

        elif "LP-" in cmd_clean:
            m = re.search(r"LP-(\d+),(?:TR-)?(\d+)", cmd_clean)
            if m:
                self.sim_loop = int(m.group(1))
                self.sim_track = int(m.group(2))
                comment = f"Operating mode (Loop={self.sim_loop}, Track={self.sim_track})"
                signals.comm_frame_logged.emit("TX", cmd_clean, comment)
                return True

        elif cmd_clean.startswith("CFG-"):
            parts = cmd_clean.split("CFG-")[1].split(",")
            if len(parts) >= 4:
                self.sim_min_angle = float(parts[0])
                self.sim_max_angle = float(parts[1])
                self.sim_latitude = float(parts[2])
                self.sim_longitude = float(parts[3])
                signals.comm_frame_logged.emit("TX", cmd_clean, "Hardware parameters updated")
                return True

        elif cmd_clean.startswith("SETRTC"):
            signals.comm_frame_logged.emit("TX", cmd_clean, "RTC Clock Synchronized")
            return True

        elif cmd_clean in ("stow", "standby"):
            self.sim_target_angle = 95  # 0°
            self.sim_loop = 0
            self.sim_track = 0
            signals.comm_frame_logged.emit("TX", "LP-0,TR-0", "Stow to 0.0° zenith standby")
            return True

        elif cmd_clean == "auto":
            self.sim_loop = 0
            self.sim_track = 1
            signals.comm_frame_logged.emit("TX", "LP-0,TR-1", "Engage Autonomous Sun Tracking")
            return True

        signals.comm_frame_logged.emit("TX", f"{command}-{value}" if value else command, "Generic command dispatch")
        return False

    def tick(self) -> TrackerData:
        """Calculate next simulation physics step and generate DATA- frame."""
        self._counter += 1

        # Smooth mechanical slew towards target angle
        step = max(1, int(round(1.0 * self.speed_factor)))
        if self.sim_current_angle < self.sim_target_angle:
            self.sim_current_angle = min(self.sim_target_angle, self.sim_current_angle + step)
        elif self.sim_current_angle > self.sim_target_angle:
            self.sim_current_angle = max(self.sim_target_angle, self.sim_current_angle - step)

        now_str = datetime.now().strftime("%d/%m/%Y %H:%M:%S")

        # Night PV window check
        if is_night_pv_window(now_str):
            sim_pv = 0
        else:
            sim_pv = max(0, self.sim_pv_voltage + (self._counter % 5 - 2) * 35)

        # Active moving motor current vs idle current
        if self.sim_current_angle != self.sim_target_angle:
            sim_motor = 850 + (self._counter % 3) * 35  # ~850-920 mA while moving
        else:
            sim_motor = 210 + (self._counter % 3) * 10  # ~210-230 mA idle

        # Gentle battery voltage jitter within healthy operating band (14.1V - 14.35V)
        sim_vcell = self.sim_vcell + (self._counter % 7 - 3) * 15

        # Format exact hardware frame
        raw_frame = (
            f"DATA-{now_str},"
            f"{self.sim_current_angle},"
            f"{self.sim_target_angle},"
            f"{self.sim_soc},"
            f"{sim_vcell},"
            f"{self.sim_current_ma},"
            f"{self.sim_design_cap},"
            f"{self.sim_rem_cap},"
            f"{sim_motor},"
            f"{sim_pv}"
        )
        self._last_raw_frame = raw_frame

        # Parse with standard parser for 100% protocol fidelity
        tracker, _ = TcpPacketParser.parse_frame(raw_frame.encode("utf-8"))
        if not tracker:
            # Fallback if parse fails
            tracker = TrackerData(
                current_angle=float(self.sim_current_angle - 95.0),
                target_angle=float(self.sim_target_angle - 95.0),
                battery_voltage=round(sim_vcell / 1000.0, 2),
                battery_current=round(self.sim_current_ma / 1000.0, 2),
                pv_cell_voltage=round(sim_pv / 1000.0, 2),
                motor_current=round(sim_motor / 1000.0, 3),
                design_capacity=float(self.sim_design_cap),
                battery_soc=float(self.sim_soc),
            )

        self._packet_count += 1
        tracker.is_simulated = True
        tracker.source_name = "Simulation Engine"
        tracker.connection_state = ConnectionState.SIMULATING
        tracker.packet_count = self._packet_count
        self._last_data = tracker

        comment = f"Sim Angle: {tracker.current_angle:+.1f}°, Bat: {tracker.battery_voltage:.2f}V, Motor: {tracker.motor_current:.2f}A, SOC: {tracker.battery_soc:.0f}%"
        signals.comm_frame_logged.emit("RX", raw_frame, comment)
        return tracker
