"""Real-time Alarm and Condition Monitoring Service."""

import uuid
from datetime import datetime
from typing import Dict, Optional
from PySide6.QtCore import QObject, Slot
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from models.alarm_model import AlarmModel
from database.repositories.alarm_repository import alarm_repo
from core.constants import AlarmSeverity
from app.config import config
from core.signals import signals
from core.logger import app_logger


class AlarmService(QObject):
    """
    Evaluates real-time criteria against industrial alarm thresholds.
    Triggers audible/visual notifications and persists alarm history.
    """

    def __init__(self):
        super().__init__()
        self.active_alarms: Dict[str, AlarmModel] = {}
        
        # Connect signals
        signals.tracker_data_updated.connect(self.check_tracker_alarms)
        signals.weather_data_updated.connect(self.check_weather_alarms)
        signals.alarm_acknowledged.connect(self.acknowledge_alarm)

    @Slot(object)
    def check_tracker_alarms(self, data: TrackerData):
        """Evaluate solar tracker electrical and mechanical limits."""
        
        # 1. Low Battery Voltage
        if data.battery_voltage < config.alarm_battery_voltage_min:
            self._trigger_alarm(
                code="ALM_BAT_VOLT_LOW",
                severity=AlarmSeverity.CRITICAL if data.battery_voltage < (config.alarm_battery_voltage_min - 0.5) else AlarmSeverity.WARNING,
                title="Low Battery Voltage",
                description=f"Battery voltage dropped to {data.battery_voltage:.2f}V (Threshold: {config.alarm_battery_voltage_min:.2f}V)",
                value=data.battery_voltage,
                threshold=config.alarm_battery_voltage_min,
                unit="V"
            )
        else:
            self._clear_alarm("ALM_BAT_VOLT_LOW")

        # 2. Low Battery SOC
        if data.battery_soc < config.alarm_battery_soc_min:
            self._trigger_alarm(
                code="ALM_BAT_SOC_LOW",
                severity=AlarmSeverity.WARNING,
                title="Low Battery State of Charge",
                description=f"Battery SOC reached {data.battery_soc:.1f}% (Minimum: {config.alarm_battery_soc_min:.1f}%)",
                value=data.battery_soc,
                threshold=config.alarm_battery_soc_min,
                unit="%"
            )
        else:
            self._clear_alarm("ALM_BAT_SOC_LOW")

        # 3. Motor Overcurrent
        if data.motor_current > config.alarm_motor_current_max:
            self._trigger_alarm(
                code="ALM_MOT_OVERCURRENT",
                severity=AlarmSeverity.CRITICAL,
                title="Motor Overcurrent Detected",
                description=f"Motor draw surged to {data.motor_current:.2f}A (Max limit: {config.alarm_motor_current_max:.2f}A). Potential mechanical binding.",
                value=data.motor_current,
                threshold=config.alarm_motor_current_max,
                unit="A"
            )
        else:
            self._clear_alarm("ALM_MOT_OVERCURRENT")

        # 4. Abnormal Tracker Angle Mismatch (stalled tracking)
        if data.tracking_error > 25.0 and data.mode == "AUTO_TRACKING":
            self._trigger_alarm(
                code="ALM_TRACKER_MISALIGNMENT",
                severity=AlarmSeverity.WARNING,
                title="Tracker Orientation Mismatch",
                description=f"Tracking deviation is {data.tracking_error:.1f}° from target angle {data.target_angle:.1f}°.",
                value=data.tracking_error,
                threshold=25.0,
                unit="°"
            )
        else:
            self._clear_alarm("ALM_TRACKER_MISALIGNMENT")

    @Slot(object)
    def check_weather_alarms(self, data: WeatherData):
        """Evaluate weather environmental constraints."""
        # High Wind Speed -> Triggers automatic stow alert
        if data.wind_speed > config.alarm_wind_speed_max or (data.wind_gust and data.wind_gust > (config.alarm_wind_speed_max + 10.0)):
            self._trigger_alarm(
                code="ALM_WIND_STORM",
                severity=AlarmSeverity.CRITICAL,
                title="High Wind Gale Warning - Panel Stow Required",
                description=f"Wind speed reached {data.wind_speed:.1f} km/h (Gust: {data.wind_gust or 0:.1f} km/h). Safe threshold is {config.alarm_wind_speed_max:.1f} km/h.",
                value=data.wind_speed,
                threshold=config.alarm_wind_speed_max,
                unit="km/h"
            )
        else:
            self._clear_alarm("ALM_WIND_STORM")

    def _trigger_alarm(self, code: str, severity: AlarmSeverity, title: str, description: str, value: float, threshold: float, unit: str):
        if code in self.active_alarms:
            # Update existing
            alarm = self.active_alarms[code]
            alarm.value = value
            return

        alarm = AlarmModel(
            id=str(uuid.uuid4())[:8],
            code=code,
            severity=severity,
            title=title,
            description=description,
            value=value,
            threshold=threshold,
            unit=unit,
            acknowledged=False,
            cleared=False,
            timestamp=datetime.now(),
        )
        self.active_alarms[code] = alarm
        alarm_repo.record_alarm(alarm)
        signals.alarm_triggered.emit(alarm)
        app_logger.warning(f"Alarm triggered [{code}]: {title}")

    def _clear_alarm(self, code: str):
        if code in self.active_alarms:
            alarm = self.active_alarms.pop(code)
            alarm.cleared = True
            alarm.cleared_at = datetime.now()
            alarm_repo.clear_alarm(code)
            signals.alarm_cleared.emit(alarm.id)
            app_logger.info(f"Alarm cleared [{code}]: {alarm.title}")

    @Slot(str)
    def acknowledge_alarm(self, alarm_id: str):
        for code, alarm in self.active_alarms.items():
            if alarm.id == alarm_id:
                alarm.acknowledged = True
                alarm.acknowledged_at = datetime.now()
                alarm_repo.acknowledge_alarm(alarm_id)
                app_logger.info(f"Operator acknowledged alarm {alarm_id}")
                break

alarm_service = AlarmService()
