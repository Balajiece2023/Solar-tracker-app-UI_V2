"""Live Weather Station data model."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field


class WeatherData(BaseModel):
    # Temperature
    temperature: float = Field(31.2, description="Current ambient temperature in Celsius")
    temp_min: float = Field(24.5, description="Daily minimum temperature")
    temp_max: float = Field(34.8, description="Daily maximum temperature")
    feels_like: Optional[float] = Field(35.0, description="Apparent feels-like temperature")
    dew_point: Optional[float] = Field(23.1, description="Dew point temperature in Celsius")
    wind_chill: Optional[float] = Field(None, description="Wind chill in Celsius")

    # Wind
    wind_speed: float = Field(12.5, description="Current wind speed in km/h")
    wind_gust: float = Field(18.2, description="Peak wind gust in km/h")
    wind_direction: float = Field(135.0, description="Wind azimuth direction in degrees (0-360)")
    wind_direction_cardinal: str = Field("SE", description="Cardinal direction (N, NE, E, SE, etc.)")
    wind_speed_avg: float = Field(10.8, description="10-minute average wind speed in km/h")

    # Rain
    rain_rate: float = Field(0.0, description="Current rainfall rate in mm/h")
    rain_daily: float = Field(2.4, description="Accumulated rainfall today in mm")
    rain_monthly: Optional[float] = Field(48.5, description="Accumulated rainfall this month in mm")

    # Atmospheric Pressure
    pressure: float = Field(1012.8, description="Barometric pressure in hPa (mbar)")
    pressure_trend: str = Field("STEADY", description="RISING, FALLING, STEADY")

    # Humidity
    humidity: float = Field(68.0, description="Relative humidity in percentage (0-100)")
    humidity_trend: str = Field("STEADY", description="RISING, FALLING, STEADY")

    # Solar & Radiation
    solar_radiation: float = Field(785.0, description="Global horizontal solar irradiance in W/m²")
    uv_index: float = Field(6.4, description="Ultraviolet index")
    cloud_cover: Optional[float] = Field(25.0, description="Cloud cover percentage (0-100)")

    # Condition & Provider Metadata
    condition: str = Field("Partly Cloudy", description="Weather condition description")
    source_name: str = Field("Weather Underground", description="Data source name")
    station_id: str = Field("IPONDI14", description="Station or device ID")
    station_url: str = Field("", description="Link to online dashboard")
    is_live: bool = Field(True, description="True if fetched from live API")
    is_stale: bool = Field(False, description="True if data is older than threshold")
    timestamp: datetime = Field(default_factory=datetime.now)

    @staticmethod
    def degrees_to_cardinal(deg: float) -> str:
        """Convert wind azimuth degree to 16-point cardinal compass text."""
        dirs = ["N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
                "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW"]
        idx = int((deg + 11.25) / 22.5) % 16
        return dirs[idx]
