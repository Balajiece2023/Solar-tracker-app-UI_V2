"""Base abstract class for Weather Data Providers."""

from abc import ABC, abstractmethod
from typing import Optional
from models.weather_model import WeatherData


class BaseWeatherProvider(ABC):
    """Abstract interface for fetching and standardizing live weather telemetry."""

    @abstractmethod
    def fetch_weather(self) -> Optional[WeatherData]:
        """Synchronously or asynchronously fetch and return normalized weather data."""
        pass

    @abstractmethod
    def get_source_name(self) -> str:
        """Name of the weather service provider."""
        pass

    @abstractmethod
    def is_configured(self) -> bool:
        """Return whether provider has valid credentials / parameters."""
        pass
