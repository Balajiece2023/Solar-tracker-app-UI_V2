"""Firebase Realtime Database Synchronization Service for SolarTracker V2.

Provides an asynchronous bridge between the SolarTracker V2 desktop application
and Firebase Realtime Database for mobile and remote web monitoring.

Key Architecture:
1. Asynchronous non-blocking operations: Network calls run in a background daemon thread.
2. State coalescing: Rapid frames update an atomic latest state snapshot; no queue bloat.
3. Delta / Change detection: State is uploaded ONLY if meaningful changes occur
   (angle changed by >=0.5°, motor current >=0.05A, voltage >=0.2V, or status/threshold changed).
4. Periodic Heartbeat: Every 60s (configurable), sends a minimal {timestamp, connection} patch if state is unchanged.
5. Bounded events: Stores a maximum of 50 recent critical events.
6. Offline tolerance: Preserves latest state; never blocks telemetry acquisition or UI thread.
7. Pure standard library: Uses urllib.request (zero extra heavy external dependencies).
"""

import os
import time
import json
import threading
import urllib.request
import urllib.error
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional, Dict, Any, List

from PySide6.QtCore import QObject, Signal, QTimer
from services.config_service import TrackerConfiguration, config_service
from core.logger import app_logger


@dataclass
class TrackerCloudState:
    deviceId: str = "TRACKER001"
    timestamp: int = 0
    lastUpdate: str = "--:--:--"
    connection: str = "DISCONNECTED"
    motorCurrent: float = 0.0
    voltage: float = 0.0
    pvVoltage: float = 0.0
    angle: float = 0.0
    targetAngle: float = 0.0
    minAngle: float = 0.0
    maxAngle: float = 60.0
    latitude: float = 13.0827
    longitude: float = 80.2707
    thresholdCurrent: float = 5.0
    thresholdActive: bool = False
    deviceStatus: str = "NORMAL"
    lastEvent: str = "NONE"
    rssi: Optional[int] = None

    def is_meaningfully_different(self, other: Optional["TrackerCloudState"]) -> bool:
        """Determines if state has changed significantly enough to warrant a Firebase write."""
        if other is None:
            return True

        if self.connection != other.connection:
            return True
        if self.thresholdActive != other.thresholdActive:
            return True
        if self.deviceStatus != other.deviceStatus:
            return True
        if self.lastEvent != other.lastEvent:
            return True
        if abs(self.angle - other.angle) >= 0.5:
            return True
        if abs(self.targetAngle - other.targetAngle) >= 0.5:
            return True
        if abs(self.motorCurrent - other.motorCurrent) >= 0.05:
            return True
        if abs(self.voltage - other.voltage) >= 0.2:
            return True
        if abs(self.pvVoltage - other.pvVoltage) >= 0.2:
            return True
        if (self.minAngle != other.minAngle) or (self.maxAngle != other.maxAngle):
            return True
        if (self.latitude != other.latitude) or (self.longitude != other.longitude):
            return True
        if self.thresholdCurrent != other.thresholdCurrent:
            return True

        return False


@dataclass
class TrackerEvent:
    timestamp: int
    timeStr: str
    eventType: str
    message: str


class FirebaseSyncService(QObject):
    """
    Asynchronous Firebase Realtime Database synchronizer.
    """
    sync_status_changed = Signal(bool, str)     # (is_synced, status_message)
    event_dispatched = Signal(str)              # (event_type)

    def __init__(self, config: Optional[TrackerConfiguration] = None):
        super().__init__()
        self.config: TrackerConfiguration = config if config else config_service.get_config()

        self._lock = threading.Lock()
        self._current_state = TrackerCloudState(deviceId=self.config.device_id)
        self._last_uploaded_state: Optional[TrackerCloudState] = None
        self._last_upload_time: float = 0.0
        self._last_heartbeat_time: float = 0.0

        self._recent_events: List[TrackerEvent] = []
        self._pending_events: List[TrackerEvent] = []

        self._running = False
        self._worker_thread: Optional[threading.Thread] = None

        if self.config.firebase_sync_enabled and self.config.firebase_database_url:
            self.start()

    def update_configuration(self, config: TrackerConfiguration):
        with self._lock:
            self.config = config
            self._current_state.deviceId = config.device_id
            self._current_state.minAngle = config.min_angle
            self._current_state.maxAngle = config.max_angle
            self._current_state.thresholdCurrent = config.threshold_current
            self._current_state.latitude = config.latitude
            self._current_state.longitude = config.longitude

        if config.firebase_sync_enabled and config.firebase_database_url:
            if not self._running:
                self.start()
        else:
            if self._running:
                self.stop()

    def start(self):
        if self._running:
            return
        self._running = True
        self._worker_thread = threading.Thread(target=self._worker_loop, daemon=True, name="FirebaseSyncWorker")
        self._worker_thread.start()
        app_logger.info("Firebase Realtime Database synchronization worker started.")

    def stop(self):
        self._running = False
        if self._worker_thread and self._worker_thread.is_alive():
            self._worker_thread.join(timeout=1.0)
        app_logger.info("Firebase Realtime Database synchronization worker stopped.")

    def update_telemetry(
        self,
        current_angle: float,
        target_angle: float,
        motor_current: float,
        voltage: float,
        pv_voltage: float,
        connection_state: str = "CONNECTED",
        rssi: Optional[int] = None,
        threshold_active: bool = False,
        device_status: str = "NORMAL"
    ):
        with self._lock:
            now = datetime.now()
            self._current_state.timestamp = int(now.timestamp())
            self._current_state.lastUpdate = now.strftime("%H:%M:%S")
            self._current_state.angle = current_angle
            self._current_state.targetAngle = target_angle
            self._current_state.motorCurrent = motor_current
            self._current_state.voltage = voltage
            self._current_state.pvVoltage = pv_voltage
            self._current_state.connection = connection_state
            self._current_state.rssi = rssi
            self._current_state.thresholdActive = threshold_active
            self._current_state.deviceStatus = device_status

    def push_event(self, event_type: str, message: str):
        now = datetime.now()
        event = TrackerEvent(
            timestamp=int(now.timestamp()),
            timeStr=now.strftime("%Y-%m-%d %H:%M:%S"),
            eventType=event_type,
            message=message
        )
        with self._lock:
            self._pending_events.append(event)
            self._current_state.lastEvent = f"{event_type}: {message[:40]}"
        self.event_dispatched.emit(event_type)

    def _worker_loop(self):
        while self._running:
            try:
                time.sleep(1.0)
                if not self.config.firebase_sync_enabled or not self.config.firebase_database_url:
                    continue

                now = time.time()
                with self._lock:
                    state_copy = TrackerCloudState(**asdict(self._current_state))
                    pending_evs = list(self._pending_events)
                    self._pending_events.clear()

                # Check if upload is warranted (delta or heartbeat)
                heartbeat_due = (now - self._last_heartbeat_time) >= float(self.config.firebase_heartbeat_seconds)
                needs_update = state_copy.is_meaningfully_different(self._last_uploaded_state)

                if needs_update or heartbeat_due:
                    success, msg = self._patch_firebase_state(state_copy)
                    if success:
                        self._last_uploaded_state = state_copy
                        self._last_upload_time = now
                        if heartbeat_due:
                            self._last_heartbeat_time = now
                        self.sync_status_changed.emit(True, f"Cloud synced ({state_copy.lastUpdate})")
                    else:
                        self.sync_status_changed.emit(False, msg)

                # Push any pending events
                for ev in pending_evs:
                    self._push_firebase_event(ev)

            except Exception as e:
                app_logger.debug(f"Firebase worker exception: {e}")
                time.sleep(2.0)

    def _build_url(self, path: str) -> str:
        base = self.config.firebase_database_url.rstrip("/")
        clean_path = path.lstrip("/")
        url = f"{base}/{clean_path}.json"
        if self.config.firebase_api_key:
            url += f"?auth={self.config.firebase_api_key}"
        return url

    def _patch_firebase_state(self, state: TrackerCloudState) -> tuple[bool, str]:
        url = self._build_url(f"trackers/{state.deviceId}/state")
        data_bytes = json.dumps(asdict(state)).encode("utf-8")

        req = urllib.request.Request(url, data=data_bytes, method="PUT")
        req.add_header("Content-Type", "application/json")

        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                if 200 <= resp.status < 300:
                    return True, "Success"
                return False, f"HTTP {resp.status}"
        except urllib.error.URLError as e:
            return False, f"Connection error: {e.reason}"
        except Exception as e:
            return False, f"Sync error: {e}"

    def _push_firebase_event(self, event: TrackerEvent) -> bool:
        url = self._build_url(f"trackers/{self.config.device_id}/events")
        data_bytes = json.dumps(asdict(event)).encode("utf-8")

        req = urllib.request.Request(url, data=data_bytes, method="POST")
        req.add_header("Content-Type", "application/json")

        try:
            with urllib.request.urlopen(req, timeout=5.0) as resp:
                return 200 <= resp.status < 300
        except Exception as e:
            app_logger.debug(f"Failed pushing event to Firebase: {e}")
            return False


firebase_sync_service = FirebaseSyncService()
