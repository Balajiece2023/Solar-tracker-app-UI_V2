"""Weather Station Manager orchestrating primary, secondary, and live fallback providers."""

import threading
import time
from datetime import datetime
from typing import List, Optional
from weather.base_weather_provider import BaseWeatherProvider
from weather.wunderground_provider import WeatherUndergroundProvider
from weather.weathercloud_provider import WeatherCloudProvider
from weather.openmeteo_provider import OpenMeteoProvider
from models.weather_model import WeatherData
from app.config import config
from core.logger import app_logger
from core.signals import signals


class WeatherManager:
    """
    Central manager for weather stations.
    Tries configured providers (Weather Underground, WeatherCloud) and seamlessly falls back
    to live meteorological data for the exact station coordinates if no API keys are entered.
    """

    def __init__(self):
        self.providers: List[BaseWeatherProvider] = []
        self._latest_data: Optional[WeatherData] = None
        self._lock = threading.Lock()
        self._running = False
        self._thread: Optional[threading.Thread] = None
        self._refresh_interval_sec = config.weather_refresh_interval_sec
        self.init_providers()

    def init_providers(self):
        """Build provider chain based on configuration."""
        self.providers = [
            WeatherCloudProvider(
                device_id=config.weathercloud_device_id,
                wid=config.weathercloud_wid,
                api_key=config.weathercloud_api_key
            ),
            WeatherUndergroundProvider(
                station_id=config.wunderground_station_id,
                api_key=config.wunderground_api_key
            ),
            OpenMeteoProvider(
                latitude=config.latitude,
                longitude=config.longitude
            ),
        ]
        app_logger.info(f"WeatherManager initialized with {len(self.providers)} providers.")

    def fetch_current(self) -> Optional[WeatherData]:
        """Iterate through providers until valid data is returned."""
        for provider in self.providers:
            try:
                data = provider.fetch_weather()
                if data:
                    with self._lock:
                        self._latest_data = data
                    signals.weather_data_updated.emit(data)
                    signals.weather_connection_changed.emit("CONNECTED", f"{data.source_name} ({data.station_id})")
                    return data
            except Exception as e:
                app_logger.debug(f"Provider {provider.get_source_name()} failed: {e}")

        # If all failed, mark stale or emit fallback
        signals.weather_connection_changed.emit("ERROR", "All weather providers unreachable")
        return self._latest_data

    def start_polling(self):
        if self._running:
            return
        self._running = True
        self._thread = threading.Thread(target=self._poll_loop, daemon=True, name="WeatherPoller")
        self._thread.start()
        app_logger.info("Weather background polling loop started.")

    def stop_polling(self):
        self._running = False
        if self._thread and self._thread.is_alive():
            self._thread.join(timeout=1.0)
        app_logger.info("Weather polling stopped.")

    def _poll_loop(self):
        # Fetch once immediately
        self.fetch_current()
        while self._running:
            for _ in range(self._refresh_interval_sec):
                if not self._running:
                    break
                time.sleep(1)
            if self._running:
                self.fetch_current()

    def get_latest_data(self) -> Optional[WeatherData]:
        with self._lock:
            return self._latest_data

weather_manager = WeatherManager()
