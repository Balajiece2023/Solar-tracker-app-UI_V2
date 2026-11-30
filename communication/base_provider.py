"""Base abstract provider interface for Solar Tracker data acquisition."""

from abc import ABC, abstractmethod
from typing import Optional
from models.tracker_model import TrackerData
from core.constants import ConnectionState


class BaseTrackerProvider(ABC):
    """Abstract interface implemented by SimulatedProvider and EthernetClient."""

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection or initialize provider."""
        pass

    @abstractmethod
    def disconnect(self) -> None:
        """Gracefully close connection or stop provider."""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Check whether data feed is active."""
        pass

    @abstractmethod
    def get_latest_data(self) -> Optional[TrackerData]:
        """Retrieve most recent validated telemetry."""
        pass

    @abstractmethod
    def send_command(self, command: str, value: float = 0.0) -> bool:
        """Send command (e.g. set_target_angle, stow, manual_jog) to hardware."""
        pass

    @abstractmethod
    def send_weather_record(self, data, format_type: str = "WXDATA") -> bool:
        """Transfer weather station record through Ethernet socket."""
        pass

    @abstractmethod
    def get_connection_state(self) -> ConnectionState:
        """Get current communication state enum."""
        pass
