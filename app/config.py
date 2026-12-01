"""Application configuration management using Pydantic and python-dotenv."""

import os
from pathlib import Path
from pydantic import BaseModel, Field
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
ENV_PATH = BASE_DIR / ".env"

if ENV_PATH.exists():
    load_dotenv(ENV_PATH)
elif (BASE_DIR / ".env.example").exists():
    load_dotenv(BASE_DIR / ".env.example")


class AppConfig(BaseModel):
    # App
    app_name: str = "SolarTracker"
    app_env: str = "development"
    debug: bool = True
    log_level: str = "INFO"

    # Simulation
    simulation_mode: bool = True
    simulation_interval_ms: int = 1000
    simulation_speed: float = 1.0

    # Hardware Ethernet
    tracker_hardware_ip: str = "192.168.1.120"
    tracker_hardware_port: int = 5020
    tcp_connect_timeout_sec: float = 5.0
    tcp_reconnect_interval_sec: float = 5.0

    # Weather
    weathercloud_device_id: str = "d2278086041"
    weathercloud_wid: str = "cd3edf9b0a10b324"
    weathercloud_api_key: str = "dffa904f7b1bd52f285cef745e682314"
    wunderground_station_id: str = "IPONDI14"
    wunderground_api_key: str = ""
    weather_refresh_interval_sec: int = 60
    latitude: float = 11.9416
    longitude: float = 79.8083
    weather_ethernet_auto_transfer: bool = False
    weather_ethernet_format: str = "WXDATA"

    # Database
    database_url: str = f"sqlite:///{BASE_DIR / 'solartracker.db'}"
    data_retention_days: int = 30

    # Alarm Thresholds
    alarm_battery_voltage_min: float = 11.5
    alarm_battery_soc_min: float = 20.0
    alarm_motor_current_max: float = 4.5
    alarm_wind_speed_max: float = 45.0
    alarm_comm_timeout_sec: float = 10.0

    @classmethod
    def from_env(cls) -> "AppConfig":
        return cls(
            app_name=os.getenv("APP_NAME", "SolarTracker"),
            app_env=os.getenv("APP_ENV", "development"),
            debug=os.getenv("DEBUG", "True").lower() in ("true", "1", "yes"),
            log_level=os.getenv("LOG_LEVEL", "INFO"),
            simulation_mode=os.getenv("SIMULATION_MODE", "True").lower() in ("true", "1", "yes"),
            simulation_interval_ms=int(os.getenv("SIMULATION_INTERVAL_MS", "1000")),
            simulation_speed=float(os.getenv("SIMULATION_SPEED", "1.0")),
            tracker_hardware_ip=os.getenv("TRACKER_HARDWARE_IP", "192.168.1.120"),
            tracker_hardware_port=int(os.getenv("TRACKER_HARDWARE_PORT", "5020")),
            tcp_connect_timeout_sec=float(os.getenv("TCP_CONNECT_TIMEOUT_SEC", "5.0")),
            tcp_reconnect_interval_sec=float(os.getenv("TCP_RECONNECT_INTERVAL_SEC", "5.0")),
            weathercloud_device_id=os.getenv("WEATHERCLOUD_DEVICE_ID", "d2278086041"),
            weathercloud_wid=os.getenv("WEATHERCLOUD_WID", "cd3edf9b0a10b324"),
            weathercloud_api_key=os.getenv("WEATHERCLOUD_API_KEY", "dffa904f7b1bd52f285cef745e682314"),
            wunderground_station_id=os.getenv("WUNDERGROUND_STATION_ID", "IPONDI14"),
            wunderground_api_key=os.getenv("WUNDERGROUND_API_KEY", ""),
            weather_refresh_interval_sec=int(os.getenv("WEATHER_REFRESH_INTERVAL_SEC", "60")),
            latitude=float(os.getenv("LATITUDE", "11.9416")),
            longitude=float(os.getenv("LONGITUDE", "79.8083")),
            weather_ethernet_auto_transfer=os.getenv("WEATHER_ETHERNET_AUTO_TRANSFER", "False").lower() in ("true", "1", "yes"),
            weather_ethernet_format=os.getenv("WEATHER_ETHERNET_FORMAT", "WXDATA"),
            database_url=os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'solartracker.db'}"),
            data_retention_days=int(os.getenv("DATA_RETENTION_DAYS", "30")),
            alarm_battery_voltage_min=float(os.getenv("ALARM_BATTERY_VOLTAGE_MIN", "11.5")),
            alarm_battery_soc_min=float(os.getenv("ALARM_BATTERY_SOC_MIN", "20.0")),
            alarm_motor_current_max=float(os.getenv("ALARM_MOTOR_CURRENT_MAX", "4.5")),
            alarm_wind_speed_max=float(os.getenv("ALARM_WIND_SPEED_MAX", "45.0")),
            alarm_comm_timeout_sec=float(os.getenv("ALARM_COMM_TIMEOUT_SEC", "10.0")),
        )


config = AppConfig.from_env()
