"""Weather Service coordinating weather fetching and persistence."""

from datetime import datetime
from PySide6.QtCore import QObject, Slot
from weather.weather_manager import weather_manager
from database.repositories.weather_repository import weather_repo
from models.weather_model import WeatherData
from app.config import config
from core.signals import signals
from core.logger import app_logger


class WeatherService(QObject):
    def __init__(self):
        super().__init__()
        self._last_save_time = 0.0
        self._last_auto_transfer_time = 0.0
        signals.weather_data_updated.connect(self._on_weather_updated)

    def start(self):
        weather_manager.start_polling()
        app_logger.info("WeatherService started.")

    def stop(self):
        weather_manager.stop_polling()
        app_logger.info("WeatherService stopped.")

    def refresh_now(self):
        return weather_manager.fetch_current()

    def transfer_now(self, format_type: str = None) -> bool:
        """Manually trigger weather record transfer through Ethernet socket."""
        fmt = format_type or config.weather_ethernet_format
        data = weather_manager.get_latest_data()
        if not data:
            data = weather_manager.fetch_current()

        if data:
            from services.tracker_service import tracker_service
            sent = tracker_service.send_weather_record(data, fmt)
            app_logger.info(f"Manual weather station transfer over Ethernet ({fmt}): {'SUCCESS' if sent else 'FAILED'}")
            return sent
        else:
            signals.weather_ethernet_transferred.emit(False, "No weather station record available to transfer")
            return False

    def transfer_history(self, hours: float = 24.0, max_records: int = 50, format_type: str = "WXDATA") -> int:
        """Manually trigger historical weather records dump through Ethernet socket."""
        from services.tracker_service import tracker_service
        return tracker_service.send_weather_history_dump(hours=hours, max_records=max_records, format_type=format_type)

    @Slot(object)
    def _on_weather_updated(self, data: WeatherData):
        """Persist weather reading to database and auto-transfer over Ethernet if enabled."""
        now = datetime.now().timestamp()
        if now - self._last_save_time >= 30.0:
            weather_repo.add_reading(data)
            self._last_save_time = now

        # Automatic Weather Station Record Transfer over Ethernet
        if config.weather_ethernet_auto_transfer and (now - self._last_auto_transfer_time >= 5.0):
            try:
                from services.tracker_service import tracker_service
                tracker_service.send_weather_record(data, config.weather_ethernet_format)
                self._last_auto_transfer_time = now
            except Exception as e:
                app_logger.debug(f"Auto weather transfer skipped: {e}")

weather_service = WeatherService()
