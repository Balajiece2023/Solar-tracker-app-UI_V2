"""Solar Tracker Configuration Model and Persistence Service.

Manages Min Angle, Max Angle, Threshold Current, Latitude, Longitude,
Email automation settings, Firebase cloud synchronization settings,
and Ethernet connection endpoints in tracker_config.json.
"""

import os
import sys
import json
from dataclasses import dataclass, asdict
from typing import Tuple, Optional


@dataclass
class TrackerConfiguration:
    min_angle: float = 0.0
    max_angle: float = 60.0
    threshold_current: float = 5.0      # in Amperes
    latitude: float = 13.0827           # decimal degrees (-90 to +90)
    longitude: float = 80.2707          # decimal degrees (-180 to +180)

    # Ethernet Hardware Communication Settings
    ethernet_ip: str = "192.168.1.120"
    ethernet_port: int = 5020

    # Email Automation Settings (Daily 7:00 PM CSV dispatch)
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_use_tls: bool = True
    email_sender: str = ""
    email_password: str = ""
    email_recipients: str = ""          # Comma-separated
    email_interval_minutes: int = 60
    email_enabled: bool = False

    # Firebase Cloud Synchronization Settings
    device_id: str = "TRACKER001"
    firebase_database_url: str = ""
    firebase_api_key: str = ""
    firebase_sync_enabled: bool = False
    firebase_heartbeat_seconds: int = 60

    def validate(self) -> Tuple[bool, str]:
        """
        Validates all configuration parameters.
        Returns (True, "") if valid, or (False, error_message).
        """
        # Validate Min Angle & Max Angle
        try:
            min_ang = float(self.min_angle)
            max_ang = float(self.max_angle)
        except (ValueError, TypeError):
            return False, "Angles must be valid numeric values."

        if min_ang < -95.0 or min_ang > 180.0:
            return False, f"Min Angle ({min_ang}°) must be within valid limits (-95° to 180°)."

        if max_ang < -95.0 or max_ang > 180.0:
            return False, f"Max Angle ({max_ang}°) must be within valid limits (-95° to 180°)."

        if min_ang >= max_ang:
            return False, f"Min Angle ({min_ang}°) must be strictly less than Max Angle ({max_ang}°)."

        # Validate Threshold Current
        try:
            th_cur = float(self.threshold_current)
        except (ValueError, TypeError):
            return False, "Threshold Current must be a valid numeric value."

        if th_cur < 0.0:
            return False, f"Threshold Current ({th_cur} A) must be greater than or equal to 0 A."

        # Validate Latitude
        try:
            lat = float(self.latitude)
        except (ValueError, TypeError):
            return False, "Latitude must be a valid numeric value."

        if lat < -90.0 or lat > 90.0:
            return False, f"Latitude ({lat}) must be between -90.0 and +90.0 degrees."

        # Validate Longitude
        try:
            lon = float(self.longitude)
        except (ValueError, TypeError):
            return False, "Longitude must be a valid numeric value."

        if lon < -180.0 or lon > 180.0:
            return False, f"Longitude ({lon}) must be between -180.0 and +180.0 degrees."

        return True, ""


class ConfigurationService:
    """Handles persistent loading and saving of tracker configuration to JSON."""

    def __init__(self, config_filepath: Optional[str] = None):
        if config_filepath:
            self.config_filepath = config_filepath
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.config_filepath = os.path.join(base_dir, "tracker_config.json")

        self.current_config: TrackerConfiguration = self.load_config()

    def load_config(self) -> TrackerConfiguration:
        """Loads configuration from JSON file or creates default if missing."""
        if not os.path.exists(self.config_filepath):
            default_config = TrackerConfiguration()
            self.save_config(default_config)
            return default_config

        try:
            with open(self.config_filepath, "r", encoding="utf-8") as f:
                data = json.load(f)

            # Filter out obsolete keys
            valid_keys = TrackerConfiguration.__annotations__.keys()
            filtered_data = {k: v for k, v in data.items() if k in valid_keys}
            return TrackerConfiguration(**filtered_data)
        except Exception as e:
            print(f"[WARN] Failed loading {self.config_filepath}: {e}. Using defaults.")
            return TrackerConfiguration()

    def save_config(self, config: TrackerConfiguration) -> Tuple[bool, str]:
        """Saves validated TrackerConfiguration to file."""
        is_valid, err_msg = config.validate()
        if not is_valid:
            return False, err_msg

        try:
            os.makedirs(os.path.dirname(os.path.abspath(self.config_filepath)), exist_ok=True)
            with open(self.config_filepath, "w", encoding="utf-8") as f:
                json.dump(asdict(config), f, indent=4)
            self.current_config = config
            return True, ""
        except Exception as e:
            return False, f"File write error: {str(e)}"

    def get_config(self) -> TrackerConfiguration:
        return self.current_config


config_service = ConfigurationService()
