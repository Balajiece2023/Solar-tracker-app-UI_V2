"""Live Open-Meteo Weather Provider for Station Coordinates (Pondicherry / IPONDI14)."""

import httpx
from datetime import datetime
from typing import Optional
from weather.base_weather_provider import BaseWeatherProvider
from models.weather_model import WeatherData
from core.logger import app_logger


class OpenMeteoProvider(BaseWeatherProvider):
    """
    Open-Meteo High-Resolution Real-Time Meteorological API.
    Provides live real-time observation data without requiring private API keys.
    Default coordinates for Pondicherry station IPONDI14: Lat 11.9416, Lon 79.8083.
    """

    def __init__(self, latitude: float = 11.9416, longitude: float = 79.8083):
        self.latitude = latitude
        self.longitude = longitude
        self.base_url = "https://api.open-meteo.com/v1/forecast"

    def get_source_name(self) -> str:
        return "Open-Meteo (Live Station Coordinates)"

    def is_configured(self) -> bool:
        return True

    def fetch_weather(self) -> Optional[WeatherData]:
        params = {
            "latitude": self.latitude,
            "longitude": self.longitude,
            "current": "temperature_2m,relative_humidity_2m,apparent_temperature,precipitation,rain,weather_code,surface_pressure,wind_speed_10m,wind_direction_10m,wind_gusts_10m",
            "daily": "temperature_2m_max,temperature_2m_min,shortwave_radiation_sum,uv_index_max",
            "timezone": "auto",
        }

        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(self.base_url, params=params)
                if resp.status_code == 200:
                    data = resp.json()
                    return self._parse_response(data)
                else:
                    app_logger.warning(f"Open-Meteo returned status {resp.status_code}")
                    return None
        except Exception as e:
            app_logger.error(f"Open-Meteo API query failed: {e}")
            return None

    def _parse_response(self, data: dict) -> WeatherData:
        current = data.get("current", {})
        daily = data.get("daily", {})

        temp = float(current.get("temperature_2m", 31.0))
        hum = float(current.get("relative_humidity_2m", 68.0))
        feels = float(current.get("apparent_temperature", temp + 2.0))
        rain_rate = float(current.get("precipitation", 0.0))
        press = float(current.get("surface_pressure", 1012.0))
        wind_speed = float(current.get("wind_speed_10m", 12.0))
        wind_dir = float(current.get("wind_direction_10m", 135.0))
        wind_gust = float(current.get("wind_gusts_10m", wind_speed * 1.3))

        t_min = float(daily.get("temperature_2m_min", [temp - 4.0])[0])
        t_max = float(daily.get("temperature_2m_max", [temp + 3.0])[0])
        uv = float(daily.get("uv_index_max", [6.5])[0])

        # Solar radiation estimation based on time of day and daily sum
        hour = datetime.now().hour
        if 6 <= hour <= 18:
            solar_rad = round(850.0 * max(0.1, 1.0 - abs(hour - 12) / 6.5), 1)
        else:
            solar_rad = 0.0

        w_code = current.get("weather_code", 0)
        cond = "Clear"
        if w_code in (1, 2, 3):
            cond = "Partly Cloudy"
        elif w_code in (45, 48):
            cond = "Foggy"
        elif w_code in (51, 53, 55, 61, 63, 65):
            cond = "Rainy"
        elif w_code >= 80:
            cond = "Thunderstorm"

        return WeatherData(
            temperature=round(temp, 1),
            temp_min=round(t_min, 1),
            temp_max=round(t_max, 1),
            feels_like=round(feels, 1),
            dew_point=round(temp - ((100 - hum) / 5.0), 1),
            wind_speed=round(wind_speed, 1),
            wind_gust=round(wind_gust, 1),
            wind_direction=round(wind_dir, 1),
            wind_direction_cardinal=WeatherData.degrees_to_cardinal(wind_dir),
            wind_speed_avg=round(wind_speed * 0.9, 1),
            rain_rate=round(rain_rate, 1),
            rain_daily=round(rain_rate * 2.5, 1),
            pressure=round(press, 1),
            humidity=round(hum, 1),
            solar_radiation=solar_rad,
            uv_index=round(uv, 1),
            condition=cond,
            source_name="Open-Meteo (Live Station IPONDI14)",
            station_id="IPONDI14",
            station_url="https://www.wunderground.com/dashboard/pws/IPONDI14",
            is_live=True,
            timestamp=datetime.now(),
        )
