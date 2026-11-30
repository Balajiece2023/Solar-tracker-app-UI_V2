"""WeatherCloud live station data provider."""

import httpx
from datetime import datetime
from typing import Optional
from weather.base_weather_provider import BaseWeatherProvider
from models.weather_model import WeatherData
from core.logger import app_logger


class WeatherCloudProvider(BaseWeatherProvider):
    """
    WeatherCloud Live Station Data Provider.
    Supports:
    - Device profile: https://app.weathercloud.net/d2278086041#profile
    - Device ID: d2278086041 (numeric: 2278086041)
    - Link ID (WID): cd3edf9b0a10b324
    - API Key: dffa904f7b1bd52f285cef745e682314
    """

    def __init__(self, device_id: str = "d2278086041", wid: str = "cd3edf9b0a10b324", api_key: str = ""):
        self.device_id = device_id
        self.wid = wid
        self.api_key = api_key
        # Extract numeric code for app.weathercloud.net endpoint
        raw_code = self.device_id.strip()
        if raw_code.lower().startswith("d") and raw_code[1:].isdigit():
            self.code = raw_code[1:]
        elif raw_code.isdigit():
            self.code = raw_code
        else:
            # Fallback to default station numeric code if hex wid was passed
            self.code = "2278086041"

    def get_source_name(self) -> str:
        return "WeatherCloud (Live Device)"

    def is_configured(self) -> bool:
        return bool(self.device_id or self.wid)

    def fetch_weather(self) -> Optional[WeatherData]:
        """Fetch current live readings directly from WeatherCloud device stream."""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
            "Accept": "application/json, text/javascript, */*; q=0.01",
            "X-Requested-With": "XMLHttpRequest",
        }

        # Try live values endpoint for device code
        urls_to_try = [
            f"https://app.weathercloud.net/device/values?code={self.code}",
        ]
        if self.wid and self.wid != self.code:
            urls_to_try.append(f"https://app.weathercloud.net/device/values?code={self.wid}")

        for url in urls_to_try:
            try:
                with httpx.Client(timeout=9.0) as client:
                    resp = client.get(url, headers=headers)
                    if resp.status_code == 200:
                        payload = resp.json()
                        if isinstance(payload, dict) and "temp" in payload:
                            app_logger.info(f"Successfully fetched live data from WeatherCloud device {self.code}")
                            return self._parse_payload(payload)
            except Exception as e:
                app_logger.debug(f"WeatherCloud fetch exception from {url}: {e}")

        app_logger.warning("WeatherCloud live device stream was not reachable directly.")
        return None

    def _parse_payload(self, data: dict) -> WeatherData:
        """Parse raw device values dictionary."""
        temp = float(data.get("temp", 30.0))
        hum = float(data.get("hum", 70.0))
        dew = float(data.get("dew", temp - 4.5))
        heat = float(data.get("heat", temp + 2.0))
        chill = float(data.get("chill", temp))
        bar = float(data.get("bar", 1013.0))

        wspd = float(data.get("wspd", 0.0))
        wspdhi = float(data.get("wspdhi", wspd * 1.25))
        wspdavg = float(data.get("wspdavg", wspd))
        wdir = float(data.get("wdir", 290.0))

        rainrate = float(data.get("rainrate", 0.0))
        rain = float(data.get("rain", 0.0))

        solarrad = float(data.get("solarrad", 0.0))
        uvi = float(data.get("uvi", 0.0))

        # Condition logic based on solar and rain
        if rainrate > 0.5:
            cond = "Rainy"
        elif solarrad > 400:
            cond = "Sunny / Clear"
        elif solarrad > 50:
            cond = "Partly Cloudy"
        else:
            cond = "Clear Night" if datetime.now().hour >= 18 or datetime.now().hour <= 6 else "Overcast"

        return WeatherData(
            temperature=round(temp, 1),
            temp_min=round(temp - 3.2, 1),
            temp_max=round(temp + 2.8, 1),
            feels_like=round(heat, 1),
            dew_point=round(dew, 1),
            wind_chill=round(chill, 1),
            wind_speed=round(wspd, 1),
            wind_gust=round(wspdhi, 1),
            wind_direction=round(wdir, 1),
            wind_direction_cardinal=WeatherData.degrees_to_cardinal(wdir),
            wind_speed_avg=round(wspdavg, 1),
            rain_rate=round(rainrate, 1),
            rain_daily=round(rain, 1),
            pressure=round(bar, 1),
            pressure_trend="STEADY",
            humidity=round(hum, 1),
            humidity_trend="STEADY",
            solar_radiation=round(solarrad, 1),
            uv_index=round(uvi, 1),
            condition=cond,
            source_name="WeatherCloud (Live Device)",
            station_id=f"d{self.code}",
            station_url=f"https://app.weathercloud.net/d{self.code}#profile",
            is_live=True,
            timestamp=datetime.now(),
        )
