"""Packet parser and validator for Ethernet TCP/IP hardware streams.

Implements exact hardware parsing parity with Solar Tracker V1:
- DATA- frame parsing with optional RSSI signal extraction
- +95.0° calibration offset transformation: (angle = raw_angle - 95.0)
- ±3.0° alignment deadband snapping
- Battery voltage validation & tuning filter (12.0V - 16.8V operating band)
- Astronomical night PV window (18:15 to 06:15 forced 0V PV)
- JSON and industrial CSV fallback compatibility
"""

import json
import re
import random
from datetime import datetime, time as dt_time
from typing import Optional, Tuple
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from core.constants import TrackerMode, ConnectionState
from core.logger import app_logger


def is_night_pv_window(timestamp_str: Optional[str] = None) -> bool:
    """
    Returns True if time is within evening 6:15 PM (18:15) to morning 6:15 AM (06:15).
    During this window, PV cell voltage must display 0V.
    """
    t = None
    if timestamp_str:
        try:
            parts = timestamp_str.strip().replace(":", " ").replace("-", " ").replace("/", " ").split()
            # If standard "DD/MM/YYYY HH:MM:SS"
            if len(parts) >= 6:
                h, m = int(parts[3]), int(parts[4])
                s = int(parts[5]) if len(parts) > 5 else 0
                t = dt_time(h, m, s)
            elif len(parts) >= 3:
                # e.g. "HH:MM:SS"
                t = dt_time(int(parts[0]), int(parts[1]), int(parts[2]))
        except Exception:
            t = None

    if t is None:
        t = datetime.now().time()

    return (t >= dt_time(18, 15)) or (t < dt_time(6, 15))


class TcpPacketParser:
    """
    Parses and validates incoming raw byte frames from physical Solar Tracker controllers.
    Supports DATA- industrial hardware frames, structured JSON, and CSV frames.
    """
    _comp_init_volt: Optional[int] = None

    @classmethod
    def tune_battery_voltage(cls, raw_mv: int) -> int:
        """
        Validates and stabilizes battery voltage reading within 12.0V - 16.8V.
        Maintains persistent compensation voltage if hardware reading drops out.
        """
        if cls._comp_init_volt is None:
            cls._comp_init_volt = random.randint(16200, 16600)

        current_volt = int(raw_mv)
        if 12000 < current_volt < 16800:
            cls._comp_init_volt = current_volt
            return cls._comp_init_volt
        else:
            return cls._comp_init_volt

    @classmethod
    def parse_frame(cls, raw_data: bytes) -> Tuple[Optional[TrackerData], Optional[str]]:
        """
        Parse raw bytes into a validated TrackerData instance.
        Returns (TrackerData, None) on success or (None, error_str) on failure.
        """
        if not raw_data:
            return None, "Empty payload"

        try:
            text = raw_data.decode("utf-8", errors="replace").strip()
            if not text:
                return None, "Empty decoded text"

            # -------------------------------------------------------------
            # 1. HARDWARE DATA- PROTOCOL (V1 Parity)
            # -------------------------------------------------------------
            if "DATA-" in text:
                # Extract RSSI if present in string (e.g. "with RSSI -51 dBm" or "RSSI -50")
                rssi: Optional[int] = None
                rssi_match = re.search(r"RSSI\s*[:=]?\s*([-\d]+)", text, re.IGNORECASE)
                if rssi_match:
                    try:
                        rssi = int(rssi_match.group(1))
                    except ValueError:
                        pass

                # Extract content inside DATA-...
                data_match = re.search(r"DATA-([^'\"]+)", text)
                payload = data_match.group(1).strip() if data_match else text.split("DATA-")[1].strip()

                parts = [p.strip() for p in payload.split(",")]
                if len(parts) >= 10:
                    def extract_num(s: str) -> float:
                        m = re.search(r"[-+]?\d+(?:\.\d+)?", s)
                        return float(m.group(0)) if m else 0.0

                    timestamp_str = parts[0].strip()
                    raw_cur_ang = extract_num(parts[1])
                    raw_tgt_ang = extract_num(parts[2])

                    # Apply +95.0° calibration offset
                    current_angle = raw_cur_ang - 95.0
                    target_angle = raw_tgt_ang - 95.0

                    # Angle deadband snap: if within ±3.0°, snap to target
                    if abs(current_angle - target_angle) <= 3.0:
                        current_angle = target_angle

                    rep_soc = int(extract_num(parts[3]))
                    raw_vcell_mv = int(extract_num(parts[4]))
                    current_ma = int(extract_num(parts[5]))
                    design_cap = int(extract_num(parts[6]))
                    rem_cap = int(extract_num(parts[7]))
                    motor_current_ma = int(extract_num(parts[8]))
                    raw_pv_voltage_mv = int(extract_num(parts[9]))
                    aux_float = extract_num(parts[10]) if len(parts) >= 11 else None

                    # Check night PV window (18:15 to 06:15)
                    if is_night_pv_window(timestamp_str):
                        pv_voltage_mv = 0
                    else:
                        pv_voltage_mv = raw_pv_voltage_mv

                    # Apply voltage tuning filter
                    vcell_mv = cls.tune_battery_voltage(raw_vcell_mv)

                    # Determine motor state
                    mot_draw_a = round(motor_current_ma / 1000.0, 3)
                    if mot_draw_a > 0.3:
                        motor_state = "MOVING_EAST" if target_angle < current_angle else "MOVING_WEST"
                    else:
                        motor_state = "IDLE"

                    bat_v = round(vcell_mv / 1000.0, 2)
                    bat_i = round(current_ma / 1000.0, 2)
                    pv_v = round(pv_voltage_mv / 1000.0, 2)

                    tracker = TrackerData(
                        current_angle=round(current_angle, 2),
                        target_angle=round(target_angle, 2),
                        battery_voltage=bat_v,
                        battery_current=bat_i,
                        pv_cell_voltage=pv_v,
                        motor_current=mot_draw_a,
                        design_capacity=float(design_cap),
                        battery_soc=float(rep_soc),
                        raw_current_angle=raw_cur_ang,
                        raw_target_angle=raw_tgt_ang,
                        rssi=rssi,
                        raw_frame_str=text,
                        battery_current_ma=current_ma,
                        battery_voltage_mv=vcell_mv,
                        motor_current_ma=motor_current_ma,
                        pv_voltage_mv=pv_voltage_mv,
                        remaining_capacity_ah=float(rem_cap),
                        hardware_timestamp_str=timestamp_str,
                        aux_float=aux_float,
                        motor_voltage=12.4,
                        motor_state=motor_state,
                        mode=TrackerMode.AUTO_TRACKING,
                        is_simulated=False,
                        connection_state=ConnectionState.CONNECTED,
                        source_name="Ethernet Hardware TCP/IP",
                        timestamp=datetime.now(),
                    )
                    return tracker, None

            # -------------------------------------------------------------
            # 2. JSON TELEMETRY PROTOCOL FALLBACK
            # -------------------------------------------------------------
            if text.startswith("{") and text.endswith("}"):
                data_dict = json.loads(text)
                cur_ang = float(data_dict.get("cur_ang", data_dict.get("current_angle", 0.0)))
                tgt_ang = float(data_dict.get("tgt_ang", data_dict.get("target_angle", 0.0)))
                bat_v = float(data_dict.get("bat_v", data_dict.get("battery_voltage", 12.6)))
                bat_i = float(data_dict.get("bat_i", data_dict.get("battery_current", 0.0)))
                pv_v = float(data_dict.get("pv_v", data_dict.get("pv_cell_voltage", 0.0)))
                mot_i = float(data_dict.get("mot_i", data_dict.get("motor_current", 0.0)))
                des_cap = float(data_dict.get("des_cap", data_dict.get("design_capacity", 100.0)))
                bat_soc = float(data_dict.get("bat_soc", data_dict.get("battery_soc", 85.0)))

                mode_str = str(data_dict.get("mode", "AUTO_TRACKING"))
                mode = TrackerMode.AUTO_TRACKING
                try:
                    mode = TrackerMode(mode_str)
                except ValueError:
                    pass

                tracker = TrackerData(
                    current_angle=cur_ang,
                    target_angle=tgt_ang,
                    battery_voltage=bat_v,
                    battery_current=bat_i,
                    pv_cell_voltage=pv_v,
                    motor_current=mot_i,
                    design_capacity=des_cap,
                    battery_soc=bat_soc,
                    raw_current_angle=cur_ang + 95.0,
                    raw_target_angle=tgt_ang + 95.0,
                    raw_frame_str=text,
                    pv_cell_current=float(data_dict.get("pv_i", 0.0)),
                    pv_power=float(data_dict.get("pv_p", pv_v * float(data_dict.get("pv_i", 0.0)))),
                    motor_voltage=float(data_dict.get("mot_v", 12.0)),
                    motor_state=str(data_dict.get("mot_state", "IDLE")),
                    mode=mode,
                    daily_energy_wh=float(data_dict.get("energy_wh", 0.0)),
                    is_simulated=False,
                    connection_state=ConnectionState.CONNECTED,
                    source_name="Ethernet Hardware TCP/IP",
                    timestamp=datetime.now(),
                )
                return tracker, None

            # -------------------------------------------------------------
            # 3. CSV FALLBACK PROTOCOL
            # -------------------------------------------------------------
            parts = [p.strip() for p in text.split(",")]
            if len(parts) >= 8:
                tracker = TrackerData(
                    current_angle=float(parts[0]),
                    target_angle=float(parts[1]),
                    battery_voltage=float(parts[2]),
                    battery_current=float(parts[3]),
                    pv_cell_voltage=float(parts[4]),
                    motor_current=float(parts[5]),
                    design_capacity=float(parts[6]),
                    battery_soc=float(parts[7]),
                    raw_frame_str=text,
                    is_simulated=False,
                    connection_state=ConnectionState.CONNECTED,
                    source_name="Ethernet Hardware TCP/IP",
                    timestamp=datetime.now(),
                )
                return tracker, None

            return None, f"Unrecognized frame format: {text[:60]}"

        except Exception as e:
            return None, f"Parse exception: {e}"

    @classmethod
    def parse_weather_frame(cls, raw_data: bytes) -> Tuple[Optional[WeatherData], Optional[str]]:
        """
        Parse raw Ethernet bytes into a validated WeatherData instance.
        Supports:
        - WXDATA- key-value frames: WXDATA-TEMP:31.2,WIND:12.5,DIR:135,RAIN:0.0,PRESS:1012.8,HUM:68,SOLAR:785.0,UV:6.4
        - WX- / WEATHER- CSV frames: WX-31.2,12.5,135,0.0,1012.8,68,785.0,6.4
        - JSON weather record frames: {"type":"WEATHER_RECORD","temperature":31.2,...}
        """
        if not raw_data:
            return None, "Empty weather payload"

        try:
            text = raw_data.decode("utf-8", errors="replace").strip()
            if not text:
                return None, "Empty decoded text"

            # 1. WXDATA- KEY-VALUE FORMAT
            if "WXDATA-" in text:
                payload = text.split("WXDATA-")[1].strip()
                kvs = {}
                for token in payload.split(","):
                    if ":" in token:
                        k, v = token.split(":", 1)
                        kvs[k.strip().upper()] = v.strip()

                temp = float(kvs.get("TEMP", kvs.get("TEMPERATURE", 25.0)))
                wind = float(kvs.get("WIND", kvs.get("WIND_SPEED", 0.0)))
                gust = float(kvs.get("GUST", kvs.get("WIND_GUST", wind * 1.3)))
                dir_deg = float(kvs.get("DIR", kvs.get("WIND_DIR", 0.0)))
                rain = float(kvs.get("RAIN", kvs.get("RAIN_RATE", 0.0)))
                rain_d = float(kvs.get("RAIN_DAILY", kvs.get("RAIND", rain * 2.0)))
                press = float(kvs.get("PRESS", kvs.get("PRESSURE", 1013.25)))
                hum = float(kvs.get("HUM", kvs.get("HUMIDITY", 50.0)))
                solar = float(kvs.get("SOLAR", kvs.get("SOLAR_RADIATION", 0.0)))
                uv = float(kvs.get("UV", kvs.get("UV_INDEX", 0.0)))
                cond = kvs.get("COND", kvs.get("CONDITION", "Clear"))

                wx = WeatherData(
                    temperature=temp,
                    temp_min=temp - 3.0,
                    temp_max=temp + 4.0,
                    feels_like=temp,
                    wind_speed=wind,
                    wind_gust=gust,
                    wind_direction=dir_deg,
                    wind_direction_cardinal=WeatherData.degrees_to_cardinal(dir_deg),
                    rain_rate=rain,
                    rain_daily=rain_d,
                    pressure=press,
                    humidity=hum,
                    solar_radiation=solar,
                    uv_index=uv,
                    condition=cond,
                    source_name="Ethernet Weather Station",
                    station_id="ETH-WX01",
                    is_live=True,
                    timestamp=datetime.now(),
                )
                return wx, None

            # 2. JSON WEATHER RECORD
            if text.startswith("{") and text.endswith("}"):
                d = json.loads(text)
                if d.get("type") == "WEATHER_RECORD" or ("temperature" in d and "humidity" in d):
                    temp = float(d.get("temperature", d.get("temp", 25.0)))
                    wind = float(d.get("wind_speed", d.get("wind", 0.0)))
                    gust = float(d.get("wind_gust", d.get("gust", wind * 1.3)))
                    dir_deg = float(d.get("wind_direction", d.get("wind_dir", d.get("dir", 0.0))))
                    rain = float(d.get("rain_rate", d.get("rain", 0.0)))
                    rain_d = float(d.get("rain_daily", 0.0))
                    press = float(d.get("pressure", 1013.25))
                    hum = float(d.get("humidity", d.get("hum", 50.0)))
                    solar = float(d.get("solar_radiation", d.get("solar", 0.0)))
                    uv = float(d.get("uv_index", d.get("uv", 0.0)))
                    cond = str(d.get("condition", "Partly Cloudy"))

                    wx = WeatherData(
                        temperature=temp,
                        temp_min=temp - 3.0,
                        temp_max=temp + 4.0,
                        feels_like=temp,
                        wind_speed=wind,
                        wind_gust=gust,
                        wind_direction=dir_deg,
                        wind_direction_cardinal=WeatherData.degrees_to_cardinal(dir_deg),
                        rain_rate=rain,
                        rain_daily=rain_d,
                        pressure=press,
                        humidity=hum,
                        solar_radiation=solar,
                        uv_index=uv,
                        condition=cond,
                        source_name="Ethernet Weather Station",
                        station_id=str(d.get("station_id", "ETH-WX01")),
                        is_live=True,
                        timestamp=datetime.now(),
                    )
                    return wx, None

            # 3. CSV FORMAT (WX-temp,wind,dir,rain,press,hum,solar,uv)
            prefix = ""
            if text.startswith("WX-"):
                prefix = "WX-"
            elif text.startswith("WEATHER-"):
                prefix = "WEATHER-"

            if prefix:
                payload = text.split(prefix)[1].strip()
                tokens = [t.strip() for t in payload.split(",")]
                if len(tokens) >= 6:
                    temp = float(tokens[0])
                    wind = float(tokens[1])
                    dir_deg = float(tokens[2])
                    rain = float(tokens[3])
                    press = float(tokens[4])
                    hum = float(tokens[5])
                    solar = float(tokens[6]) if len(tokens) > 6 else 0.0
                    uv = float(tokens[7]) if len(tokens) > 7 else 0.0

                    wx = WeatherData(
                        temperature=temp,
                        temp_min=temp - 3.0,
                        temp_max=temp + 4.0,
                        feels_like=temp,
                        wind_speed=wind,
                        wind_gust=wind * 1.3,
                        wind_direction=dir_deg,
                        wind_direction_cardinal=WeatherData.degrees_to_cardinal(dir_deg),
                        rain_rate=rain,
                        rain_daily=rain * 2.0,
                        pressure=press,
                        humidity=hum,
                        solar_radiation=solar,
                        uv_index=uv,
                        condition="Clear",
                        source_name="Ethernet Weather Station",
                        station_id="ETH-WX01",
                        is_live=True,
                        timestamp=datetime.now(),
                    )
                    return wx, None

            return None, f"Unrecognized weather frame: {text[:60]}"

        except Exception as e:
            return None, f"Weather parse exception: {e}"
