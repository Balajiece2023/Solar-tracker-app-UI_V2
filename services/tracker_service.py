"""Tracker Service managing acquisition from simulated or physical hardware providers."""

from datetime import datetime
from typing import Optional
from PySide6.QtCore import QObject, QTimer, Slot
from communication.base_provider import BaseTrackerProvider
from communication.simulated_provider import SimulatedProvider
from communication.ethernet_client import EthernetClient
from database.repositories.tracker_repository import tracker_repo
from models.tracker_model import TrackerData
from core.constants import ConnectionState
from app.config import config
from core.signals import signals
from core.logger import app_logger
from services.logging_service import logging_service
from services.firebase_sync_service import firebase_sync_service


class TrackerService(QObject):
    """
    Central business service for Solar Tracker operations.
    Seamlessly switches between Simulated Provider and Ethernet TCP/IP Hardware Provider.
    """

    def __init__(self):
        super().__init__()
        self.provider: BaseTrackerProvider = None
        self.timer = QTimer(self)
        self.timer.timeout.connect(self._on_tick)

        self._is_simulated = config.simulation_mode
        self._interval_ms = config.simulation_interval_ms
        self._last_save_time = 0.0

        # Initialize provider
        self.setup_provider(self._is_simulated)

        # Connect signals
        signals.tracker_command_sent.connect(self.send_command)
        signals.simulation_mode_toggled.connect(self.set_simulation_mode)
        signals.simulation_speed_changed.connect(self.set_simulation_speed)
        signals.weather_transfer_requested.connect(self.on_weather_transfer_requested)
        signals.weather_history_transfer_requested.connect(self.on_weather_history_transfer_requested)
        signals.tracker_data_updated.connect(self._process_data_logging)

    @Slot(object)
    def _process_data_logging(self, data: TrackerData):
        """Processes dual CSV logging and Firebase cloud sync for each arriving packet."""
        if not data:
            return

        # Dual CSV Logging & Threshold Processing
        logging_service.process_telemetry(
            current_amps=data.motor_current,
            voltage_volts=data.battery_voltage,
            angle_deg=data.current_angle,
            raw_frame=data.raw_frame_str
        )
        logging_service.log_rx_frame(
            raw_frame=data.raw_frame_str,
            cmd_type="DATA",
            current_angle=data.current_angle,
            target_angle=data.target_angle,
            motor_current_ma=data.motor_current_ma,
            battery_current_ma=data.battery_current_ma,
            voltage_mv=data.battery_voltage_mv,
            rssi=data.rssi,
            status="OK"
        )

        # Firebase Cloud Realtime Sync
        firebase_sync_service.update_telemetry(
            current_angle=data.current_angle,
            target_angle=data.target_angle,
            motor_current=data.motor_current,
            voltage=data.battery_voltage,
            pv_voltage=data.pv_cell_voltage,
            connection_state="SIMULATING" if data.is_simulated else "CONNECTED",
            rssi=data.rssi,
            threshold_active=logging_service.is_active,
            device_status="THRESHOLD_ACTIVE" if logging_service.is_active else "NORMAL"
        )

        # Throttled database persist (every 2 seconds)
        now = datetime.now().timestamp()
        if now - self._last_save_time >= 2.0:
            tracker_repo.add_reading(data)
            self._last_save_time = now

    def setup_provider(self, simulated: bool):
        """Instantiate either SimulatedProvider or EthernetClient."""
        if self.provider:
            self.provider.disconnect()

        self._is_simulated = simulated
        config.simulation_mode = simulated

        if simulated:
            self.provider = SimulatedProvider(
                update_interval_ms=self._interval_ms,
                speed_factor=config.simulation_speed
            )
            self.provider.connect()
            signals.tracker_connection_changed.emit("SIMULATING", "Realistic Simulation Engine Active")
            signals.comm_frame_logged.emit("SYS", "Simulation Provider Active", "Realistic physics active")
            app_logger.info("TrackerService switched to Simulation Engine.")
        else:
            from scenario_engine.scenario_manager import scenario_manager
            scenario_manager.clear_demo_override()
            self.provider = EthernetClient(
                ip=config.tracker_hardware_ip,
                port=config.tracker_hardware_port,
                timeout_sec=config.tcp_connect_timeout_sec,
                reconnect_sec=config.tcp_reconnect_interval_sec,
            )
            self.provider.connect()
            signals.tracker_connection_changed.emit("CONNECTING", f"Ethernet TCP/IP ({config.tracker_hardware_ip}:{config.tracker_hardware_port})")
            signals.comm_frame_logged.emit("SYS", f"Initiating TCP connection to {config.tracker_hardware_ip}:{config.tracker_hardware_port}", "Waiting for hardware connection")
            app_logger.info("TrackerService switched to Ethernet TCP/IP Hardware.")

    @property
    def is_simulated(self) -> bool:
        return self._is_simulated

    def start(self):
        """Start acquisition timer."""
        self.timer.start(self._interval_ms)
        app_logger.info(f"Tracker acquisition loop started at {self._interval_ms}ms intervals.")

    def stop(self):
        """Stop acquisition timer and provider."""
        self.timer.stop()
        if self.provider:
            self.provider.disconnect()
        app_logger.info("TrackerService stopped.")

    @Slot(bool)
    def set_simulation_mode(self, enabled: bool):
        if enabled != self._is_simulated:
            self.setup_provider(enabled)

    @Slot(float)
    def set_simulation_speed(self, speed: float):
        if isinstance(self.provider, SimulatedProvider):
            self.provider.set_speed_factor(speed)
            app_logger.info(f"Simulation speed set to {speed}x")

    @Slot(str, float)
    def send_command(self, cmd: str, val: float = 0.0):
        if self.provider:
            sent = self.provider.send_command(cmd, val)
            logging_service.log_tx_command(tx_command=f"{cmd} {val}".strip(), cmd_type="CMD", status="SENT" if sent else "FAILED")

    @Slot(str)
    def on_weather_transfer_requested(self, format_type: str = "WXDATA"):
        """Handles on-demand weather record transfer request."""
        from weather.weather_manager import weather_manager
        data = weather_manager.get_latest_data()
        if data:
            self.send_weather_record(data, format_type)
        else:
            signals.weather_ethernet_transferred.emit(False, "No weather data available to transfer")

    @Slot(float)
    def on_weather_history_transfer_requested(self, hours: float = 24.0):
        """Handles on-demand historical weather dump request."""
        self.send_weather_history_dump(hours=hours)

    def send_weather_record(self, data, format_type: str = "WXDATA") -> bool:
        """Transfers weather station record through active provider."""
        if self.provider and hasattr(self.provider, "send_weather_record"):
            sent = self.provider.send_weather_record(data, format_type)
            if sent:
                logging_service.log_tx_command(tx_command=f"WX_TRANSFER {format_type}", cmd_type="WX", status="SENT")
            return sent
        return False

    def send_weather_history_dump(self, hours: float = 24.0, max_records: int = 50, format_type: str = "WXDATA") -> int:
        """Transfers historical weather station records dump."""
        if self.provider and hasattr(self.provider, "send_weather_history_dump"):
            count = self.provider.send_weather_history_dump(hours=hours, max_records=max_records, format_type=format_type)
            logging_service.log_tx_command(tx_command=f"WX_HISTORY_DUMP {hours}h", cmd_type="WX", status=f"SENT_{count}")
            return count
        return 0

    def _on_tick(self):
        """Periodic telemetry acquisition step."""
        if not self.provider:
            return

        if isinstance(self.provider, SimulatedProvider):
            data = self.provider.tick()
            if data:
                signals.tracker_data_updated.emit(data)
        else:
            # EthernetClient: Real packets are dispatched directly in _worker_loop().
            # Periodic tick monitors socket connection health without spamming stale packets.
            state = self.provider.get_connection_state()
            if state == ConnectionState.CONNECTED:
                signals.tracker_connection_changed.emit("CONNECTED", f"Live Hardware ({config.tracker_hardware_ip}:{config.tracker_hardware_port})")
            elif state == ConnectionState.CONNECTING:
                signals.tracker_connection_changed.emit("CONNECTING", f"Reconnecting to {config.tracker_hardware_ip}...")
            else:
                signals.tracker_connection_changed.emit("ERROR", "Hardware Disconnected")

tracker_service = TrackerService()
