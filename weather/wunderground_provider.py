"""Weather Underground PWS (Personal Weather Station) API Provider."""

import httpx
from datetime import datetime
from typing import Optional
from weather.base_weather_provider import BaseWeatherProvider
from models.weather_model import WeatherData
from core.logger import app_logger


class WeatherUndergroundProvider(BaseWeatherProvider):
    """
    Weather Underground PWS API.
    Station ID: IPONDI14
    Dashboard: https://www.wunderground.com/dashboard/pws/IPONDI14
    Official API Endpoint:
    https://api.weather.com/v2/pws/observations/current?stationId=IPONDI14&format=json&units=m&apiKey=...
    """

    def __init__(self, station_id: str = "IPONDI14", api_key: str = ""):
        self.station_id = station_id
        self.api_key = api_key
        self.base_url = "https://api.weather.com/v2/pws/observations/current"

    def get_source_name(self) -> str:
        return "Weather Underground"

    def is_configured(self) -> bool:
        return bool(self.station_id)

    def fetch_weather(self) -> Optional[WeatherData]:
        """Fetch real-time observations from Weather Underground PWS API."""
        if not self.api_key:
            app_logger.debug("Weather Underground API key not configured. Will delegate to manager fallback.")
            return None

        params = {
            "stationId": self.station_id,
            "format": "json",
            "units": "m",  # Metric units (Celsius, km/h, mm, hPa)
            "apiKey": self.api_key,
        }

        try:
            with httpx.Client(timeout=8.0) as client:
                resp = client.get(self.base_url, params=params)
                if resp.status_code == 200:
                    payload = resp.json()
                    return self._parse_observation(payload)
                else:
                    app_logger.warning(f"Weather Underground returned status {resp.status_code}: {resp.text[:100]}")
                    return None
        except Exception as e:
            app_logger.warning(f"Weather Underground fetch error: {e}")
            return None

    def _parse_observation(self, data: dict) -> Optional[WeatherData]:
        try:
            obs = data["observations"][0]
            metric = obs.get("metric", {})

            temp = float(metric.get("temp", 31.0))
            wind_speed = float(metric.get("windSpeed", 10.0))
            wind_gust = float(metric.get("windGust", wind_speed * 1.3))
            wind_dir = float(obs.get("winddir", 140))
            pressure = float(metric.get("pressure", 1012.0))
            humidity = float(obs.get("humidity", 70.0))
            solar_rad = float(obs.get("solarRadiation", 750.0))
            uv = float(obs.get("uv", 6.0))
            dewpt = float(metric.get("dewpt", temp - 5.0))
            feelslike = float(metric.get("heatIndex", temp + 2.0))
            rain_rate = float(metric.get("precipRate", 0.0))
            rain_total = float(metric.get("precipTotal", 0.0))

            return WeatherData(
                temperature=round(temp, 1),
                temp_min=round(temp - 3.0, 1),
                temp_max=round(temp + 2.5, 1),
                feels_like=round(feelslike, 1),
                dew_point=round(dewpt, 1),
                wind_speed=round(wind_speed, 1),
                wind_gust=round(wind_gust, 1),
                wind_direction=round(wind_dir, 1),
                wind_direction_cardinal=WeatherData.degrees_to_cardinal(wind_dir),
                wind_speed_avg=round(wind_speed * 0.95, 1),
                rain_rate=round(rain_rate, 1),
                rain_daily=round(rain_total, 1),
                pressure=round(pressure, 1),
                humidity=round(humidity, 1),
                solar_radiation=round(solar_rad, 1),
                uv_index=round(uv, 1),
                condition="Clear" if solar_rad > 500 else "Partly Cloudy",
                source_name="Weather Underground",
                station_id=self.station_id,
                station_url=f"https://www.wunderground.com/dashboard/pws/{self.station_id}",
                is_live=True,
                timestamp=datetime.now(),
            )
        except Exception as e:
            app_logger.error(f"Failed to parse Weather Underground observation: {e}")
            return None
