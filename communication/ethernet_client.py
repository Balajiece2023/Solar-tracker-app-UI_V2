"""Ethernet TCP/IP Client for live Solar Tracker hardware communication.

Handles:
- Asynchronous TCP socket connection running in a background worker thread
- Auto-reconnect with exponential backoff / configurable retry timer
- Reception and buffering of DATA- hardware frames and RSSI telemetry
- Transmission of exact hardware TX commands:
  * SETANG-(angle + 95)
  * LP-loop,TR-track
  * CFG-(min+95),(max+95),latitude,longitude
  * SETRTC YY,MM,DD,HH,MM,SS
"""

import socket
import threading
import time
import json
from datetime import datetime
from typing import Optional, Callable
from communication.base_provider import BaseTrackerProvider
from communication.tcp_receiver import TcpPacketParser
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from core.constants import ConnectionState
from core.signals import signals
from core.logger import app_logger


class EthernetClient(BaseTrackerProvider):
    """
    Asynchronous TCP Socket Client running in a dedicated thread.
    Connects to physical solar tracker hardware via Ethernet TCP/IP,
    handles frame buffering, heartbeat, data extraction, and auto-reconnection.
    """

    def __init__(self, ip: str = "192.168.1.120", port: int = 5020, timeout_sec: float = 5.0, reconnect_sec: float = 5.0):
        self.ip = ip
        self.port = port
        self.timeout_sec = timeout_sec
        self.reconnect_sec = reconnect_sec

        self._socket: Optional[socket.socket] = None
        self._thread: Optional[threading.Thread] = None
        self._running: bool = False
        self._connection_state: ConnectionState = ConnectionState.DISCONNECTED
        self._last_data: Optional[TrackerData] = None
        self._last_weather_data: Optional[WeatherData] = None
        self._last_raw_frame: str = ""
        self._lock = threading.Lock()

        self._packet_count: int = 0
        self._packet_error_count: int = 0
        self._last_rx_time: float = 0.0

        # Optional callbacks
        self.on_frame_received: Optional[Callable[[str], None]] = None
        self.on_frame_sent: Optional[Callable[[str], None]] = None
        self.on_weather_received: Optional[Callable[[WeatherData], None]] = None

    def connect(self) -> bool:
        if self._running:
            return True
        self._running = True
        self._thread = threading.Thread(target=self._worker_loop, daemon=True, name="EthernetWorker")
        self._thread.start()
        app_logger.info(f"Ethernet hardware client worker initiated for {self.ip}:{self.port}")
        return True

    def disconnect(self) -> None:
        self._running = False
        self._close_socket()
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        self._connection_state = ConnectionState.DISCONNECTED
        app_logger.info("Ethernet hardware client disconnected.")

    def is_connected(self) -> bool:
        return self._connection_state == ConnectionState.CONNECTED

    def get_connection_state(self) -> ConnectionState:
        return self._connection_state

    def get_latest_data(self) -> Optional[TrackerData]:
        with self._lock:
            return self._last_data

    @property
    def last_raw_frame(self) -> str:
        with self._lock:
            return self._last_raw_frame

    def send_raw(self, frame_str: str, comment: str = "") -> bool:
        """Transmit raw payload over TCP socket."""
        payload_clean = frame_str.strip()
        if not comment:
            comment = self.describe_command(payload_clean)

        if not self.is_connected() or not self._socket:
            app_logger.warning(f"Cannot send frame: socket not connected ({payload_clean})")
            signals.comm_frame_logged.emit("ERR", f"TX Failed: {payload_clean}", "Socket not connected to tracker")
            return False

        try:
            payload = payload_clean + "\r\n"
            self._socket.sendall(payload.encode("utf-8"))
            app_logger.info(f"Transmitted TCP hardware frame: {payload_clean}")
            signals.comm_frame_logged.emit("TX", payload_clean, comment)
            if self.on_frame_sent:
                self.on_frame_sent(payload_clean)
            return True
        except Exception as e:
            app_logger.error(f"Failed to transmit TCP frame: {e}")
            signals.comm_frame_logged.emit("ERR", f"TX Error: {payload_clean}", str(e))
            return False

    @staticmethod
    def describe_command(cmd: str) -> str:
        """Generate human-readable comment for hardware TX command frames."""
        c = cmd.strip()
        if c.startswith("SETANG-"):
            try:
                raw_val = float(c.split("-")[1])
                calib_val = raw_val - 95.0
                return f"Set target angle to {calib_val:+.1f}° (raw offset: {int(raw_val)})"
            except Exception:
                return "Set target angle"
        elif c.startswith("LP-"):
            mode_parts = []
            if "TR-1" in c:
                mode_parts.append("Auto-Tracking Active")
            elif "TR-0" in c:
                mode_parts.append("Tracking Standby")
            if "LP-1" in c:
                mode_parts.append("Continuous Slew Loop")
            elif "LP-0" in c:
                mode_parts.append("Single Position Slew")
            return " • ".join(mode_parts) if mode_parts else "Operating Mode Command"
        elif c.startswith("CFG-"):
            return "Configure Hardware Limits (Min/Max Angle) & GPS Coordinates"
        elif c.startswith("SETRTC"):
            return "Hardware RTC Clock Synchronization (YY,MM,DD,HH,MM,SS)"
        elif c.startswith("WXDATA-") or c.startswith("WX-"):
            return "Push Weather Station Live Record over TCP"
        elif c.startswith("WX_HISTORY_START"):
            return "Historical Weather Station Dump Start"
        elif c.startswith("WX_HISTORY_END"):
            return "Historical Weather Station Dump Completed"
        return "Dispatched Hardware Command"

    def send_command(self, command: str, value: float = 0.0) -> bool:
        """
        Translates human-readable or generic commands into exact V1 hardware frames.
        """
        cmd_clean = command.strip().lower()

        if cmd_clean in ("set_target_angle", "setang", "angle"):
            # Target angle calibrated with +95° offset
            hw_angle = int(round(value + 95.0))
            return self.send_raw(f"SETANG-{hw_angle}")

        elif cmd_clean in ("auto", "auto_track", "track"):
            return self.send_raw("LP-0,1")

        elif cmd_clean in ("test", "loop", "loop_mode"):
            return self.send_raw("LP-1,0")

        elif cmd_clean in ("stow", "standby", "idle"):
            return self.send_raw("LP-0,0")

        elif cmd_clean.startswith("setang-") or cmd_clean.startswith("lp-") or cmd_clean.startswith("cfg-") or cmd_clean.startswith("setrtc"):
            # Raw hardware command passed directly
            return self.send_raw(command.strip())

        # Fallback to structured command or raw string
        return self.send_raw(f"{command}-{value}" if value else command)

    def send_set_angle(self, angle: float) -> bool:
        """Convenience method for target angle command with +95° calibration."""
        hw_angle = int(round(angle + 95.0))
        return self.send_raw(f"SETANG-{hw_angle}")

    def send_mode(self, loop: int, track: int) -> bool:
        """Convenience method for LP-<loop>,TR-<track> command."""
        return self.send_raw(f"LP-{loop},TR-{track}")

    def send_config(self, min_angle: float, max_angle: float, latitude: float, longitude: float) -> bool:
        """Convenience method for CFG-(min+95),(max+95),lat,lon command."""
        raw_min = int(round(min_angle + 95.0))
        raw_max = int(round(max_angle + 95.0))
        return self.send_raw(f"CFG-{raw_min},{raw_max},{latitude:.4f},{longitude:.4f}")

    def send_rtc_sync(self, dt: Optional[datetime] = None) -> bool:
        """Convenience method for SETRTC command synchronization."""
        if dt is None:
            dt = datetime.now()
        rtc_str = dt.strftime("%y,%m,%d,%H,%M,%S")
        return self.send_raw(f"SETRTC {rtc_str}")

    @staticmethod
    def format_weather_frame(data: WeatherData, format_type: str = "WXDATA") -> str:
        """
        Formats a WeatherData record into the target Ethernet protocol payload.
        Supported formats:
        - WXDATA: Key-value hardware frame (V1 parity style)
        - JSON: Standard IoT JSON packet
        - CSV: Compact embedded microcontroller CSV
        """
        fmt = (format_type or "WXDATA").upper()
        if fmt == "JSON":
            return json.dumps({
                "type": "WEATHER_RECORD",
                "timestamp": getattr(data, "timestamp", datetime.now()).isoformat(),
                "temperature": getattr(data, "temperature", 0.0),
                "temp_min": getattr(data, "temp_min", 0.0),
                "temp_max": getattr(data, "temp_max", 0.0),
                "feels_like": getattr(data, "feels_like", 0.0),
                "dew_point": getattr(data, "dew_point", 0.0),
                "wind_speed": getattr(data, "wind_speed", 0.0),
                "wind_gust": getattr(data, "wind_gust", 0.0) or 0.0,
                "wind_direction": getattr(data, "wind_direction", 0.0),
                "wind_direction_cardinal": getattr(data, "wind_direction_cardinal", "N"),
                "rain_rate": getattr(data, "rain_rate", 0.0),
                "rain_daily": getattr(data, "rain_daily", 0.0),
                "pressure": getattr(data, "pressure", 1013.25),
                "humidity": getattr(data, "humidity", 50.0),
                "solar_radiation": getattr(data, "solar_radiation", 0.0) or 0.0,
                "uv_index": getattr(data, "uv_index", 0.0) or 0.0,
                "condition": getattr(data, "condition", "Clear"),
                "source_name": getattr(data, "source_name", "WeatherStation"),
                "station_id": getattr(data, "station_id", "IPONDI14"),
            })
        elif fmt == "CSV":
            return f"WX-{data.temperature:.1f},{data.wind_speed:.1f},{data.wind_direction:.1f},{data.rain_rate:.1f},{data.pressure:.1f},{data.humidity:.1f},{getattr(data, 'solar_radiation', 0.0) or 0.0:.1f},{getattr(data, 'uv_index', 0.0) or 0.0:.1f}"
        else: # Default WXDATA
            gust = getattr(data, "wind_gust", 0.0) or (data.wind_speed * 1.3)
            solar = getattr(data, "solar_radiation", 0.0) or 0.0
            uv = getattr(data, "uv_index", 0.0) or 0.0
            cond = getattr(data, "condition", "Clear").replace(" ", "_")
            return f"WXDATA-TEMP:{data.temperature:.1f},WIND:{data.wind_speed:.1f},GUST:{gust:.1f},DIR:{int(data.wind_direction)},RAIN:{data.rain_rate:.1f},PRESS:{data.pressure:.1f},HUM:{int(data.humidity)},SOLAR:{solar:.1f},UV:{uv:.1f},COND:{cond}"

    def send_weather_record(self, data: WeatherData, format_type: str = "WXDATA") -> bool:
        """
        Transfers a weather station record through the Ethernet TCP/IP socket.
        """
        if not data:
            app_logger.warning("send_weather_record called with empty data.")
            signals.weather_ethernet_transferred.emit(False, "Empty weather data")
            return False

        try:
            payload = self.format_weather_frame(data, format_type)
            sent = self.send_raw(payload)
            if sent:
                app_logger.info(f"Weather record successfully transferred over Ethernet ({format_type}): {payload[:80]}")
                signals.weather_ethernet_transferred.emit(True, payload)
            else:
                signals.weather_ethernet_transferred.emit(False, f"Socket not connected (target: {self.ip}:{self.port})")
            return sent
        except Exception as e:
            app_logger.error(f"Failed to transfer weather record over Ethernet: {e}")
            signals.weather_ethernet_transferred.emit(False, str(e))
            return False

    def send_weather_history_dump(self, hours: float = 24.0, max_records: int = 50, format_type: str = "WXDATA") -> int:
        """
        Transfers historical weather station records dump through the Ethernet socket.
        """
        if not self.is_connected():
            app_logger.warning("Cannot dump weather history: Ethernet socket not connected.")
            signals.weather_ethernet_transferred.emit(False, "Socket not connected")
            return 0

        try:
            from database.repositories.weather_repository import weather_repo
            df = weather_repo.get_history(hours=hours, max_points=max_records)
            if df.empty:
                app_logger.info("No historical weather records to transfer over Ethernet.")
                return 0

            count = 0
            # Header frame
            self.send_raw(f"WX_HISTORY_START-COUNT:{len(df)},HOURS:{hours}")
            time.sleep(0.02)

            for _, row in df.iterrows():
                row_wx = WeatherData(
                    temperature=float(row.get("temperature", 25.0)),
                    wind_speed=float(row.get("wind_speed", 0.0)),
                    wind_gust=float(row.get("wind_gust", 0.0)),
                    wind_direction=float(row.get("wind_direction", 0.0)),
                    rain_rate=0.0,
                    rain_daily=float(row.get("rain_daily", 0.0)),
                    pressure=float(row.get("pressure", 1013.25)),
                    humidity=float(row.get("humidity", 50.0)),
                    solar_radiation=float(row.get("solar_radiation", 0.0)),
                    uv_index=float(row.get("uv_index", 0.0)),
                    timestamp=row["timestamp"] if isinstance(row["timestamp"], datetime) else datetime.now(),
                )
                payload = self.format_weather_frame(row_wx, format_type)
                if self.send_raw(payload):
                    count += 1
                time.sleep(0.01)

            self.send_raw("WX_HISTORY_END-STATUS:COMPLETE")
            app_logger.info(f"Successfully transferred {count} historical weather records over Ethernet.")
            signals.weather_ethernet_transferred.emit(True, f"Transferred {count} historical weather records")
            return count
        except Exception as e:
            app_logger.error(f"Error during weather history dump over Ethernet: {e}")
            signals.weather_ethernet_transferred.emit(False, str(e))
            return 0

    def update_endpoints(self, ip: str, port: int):
        """Update connection parameters on the fly."""
        reconnect = self._running
        if reconnect:
            self.disconnect()
        self.ip = ip
        self.port = port
        if reconnect:
            self.connect()

    def _close_socket(self):
        if self._socket:
            try:
                self._socket.shutdown(socket.SHUT_RDWR)
                self._socket.close()
            except Exception:
                pass
            finally:
                self._socket = None

    def _worker_loop(self):
        """Dedicated background network thread."""
        buffer = b""

        while self._running:
            if self._connection_state != ConnectionState.CONNECTED:
                self._connection_state = ConnectionState.CONNECTING
                signals.tracker_connection_changed.emit("CONNECTING", f"Connecting to {self.ip}:{self.port}...")
                try:
                    app_logger.debug(f"Attempting TCP connect to {self.ip}:{self.port}...")
                    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    s.settimeout(self.timeout_sec)
                    s.connect((self.ip, self.port))
                    self._socket = s
                    self._connection_state = ConnectionState.CONNECTED
                    app_logger.info(f"Successfully connected to Tracker Hardware at {self.ip}:{self.port}")
                    signals.tracker_connection_changed.emit("CONNECTED", f"Live Hardware ({self.ip}:{self.port})")
                    signals.comm_frame_logged.emit("SYS", f"Connected to {self.ip}:{self.port}", "TCP Socket Established")
                except Exception as e:
                    self._connection_state = ConnectionState.ERROR
                    self._close_socket()
                    app_logger.debug(f"TCP connection failed ({e}). Retrying in {self.reconnect_sec}s...")
                    signals.tracker_connection_changed.emit("ERROR", f"Connection failed: {e}")
                    signals.comm_frame_logged.emit("ERR", f"Connection failed ({self.ip}:{self.port})", f"Retrying in {self.reconnect_sec:.0f}s: {e}")
                    time.sleep(self.reconnect_sec)
                    continue

            # Read stream
            try:
                t0 = time.time()
                chunk = self._socket.recv(4096)
                if not chunk:
                    app_logger.warning("TCP socket remote closed connection.")
                    self._connection_state = ConnectionState.DISCONNECTED
                    self._close_socket()
                    signals.tracker_connection_changed.emit("DISCONNECTED", "Hardware remote closed socket")
                    signals.comm_frame_logged.emit("ERR", f"Disconnected from {self.ip}:{self.port}", "Remote socket closed")
                    time.sleep(self.reconnect_sec)
                    continue

                buffer += chunk
                while b"\n" in buffer:
                    line, buffer = buffer.split(b"\n", 1)
                    line = line.strip()
                    if not line:
                        continue

                    raw_text = line.decode("utf-8", errors="replace")

                    # Check if incoming line is an Ethernet Weather Station frame
                    is_weather_frame = (
                        b"WXDATA-" in line or b"WX-" in line or
                        b"WEATHER-" in line or b"WEATHER_RECORD" in line or
                        (b"temperature" in line and b"humidity" in line)
                    )
                    if is_weather_frame:
                        wx, wx_err = TcpPacketParser.parse_weather_frame(line)
                        if wx:
                            self._packet_count += 1
                            with self._lock:
                                self._last_weather_data = wx
                                self._last_rx_time = time.time()
                            app_logger.info(f"Received Ethernet weather record: {raw_text[:80]}")
                            comment = f"Weather: {wx.temperature:.1f}°C, Wind: {wx.wind_speed:.1f} km/h, Rain: {wx.rain_rate:.1f}mm, Press: {wx.pressure:.1f}hPa"
                            signals.comm_frame_logged.emit("RX", raw_text, comment)
                            signals.weather_data_updated.emit(wx)
                            if self.on_weather_received:
                                self.on_weather_received(wx)
                            if self.on_frame_received:
                                self.on_frame_received(f"[WX-RX] {raw_text}")
                            continue

                    tracker, err = TcpPacketParser.parse_frame(line)
                    t_latency = (time.time() - t0) * 1000.0

                    if tracker:
                        self._packet_count += 1
                        tracker.packet_count = self._packet_count
                        tracker.packet_error_count = self._packet_error_count
                        tracker.comm_latency_ms = round(t_latency, 1)
                        with self._lock:
                            self._last_data = tracker
                            self._last_raw_frame = raw_text
                            self._last_rx_time = time.time()

                        comment = (
                            f"Angle: {tracker.current_angle:+.1f}°, Tgt: {tracker.target_angle:+.1f}°, "
                            f"Bat: {tracker.battery_voltage:.2f}V ({tracker.battery_current_ma:+d}mA), "
                            f"Motor: {tracker.motor_current:.2f}A, SOC: {tracker.battery_soc:.0f}%"
                        )
                        signals.comm_frame_logged.emit("RX", raw_text, comment)
                        signals.tracker_data_updated.emit(tracker)

                        if self.on_frame_received:
                            self.on_frame_received(raw_text)
                    else:
                        self._packet_error_count += 1
                        signals.comm_frame_logged.emit("ERR", raw_text, f"Packet parse error: {err}")
                        app_logger.debug(f"Packet parse error: {err}")

            except socket.timeout:
                continue
            except Exception as e:
                if not self._running:
                    break
                app_logger.warning(f"TCP socket read error: {e}")
                self._connection_state = ConnectionState.ERROR
                self._close_socket()
                signals.tracker_connection_changed.emit("ERROR", str(e))
                signals.comm_frame_logged.emit("ERR", f"Read Error on {self.ip}:{self.port}", str(e))
                time.sleep(self.reconnect_sec)
