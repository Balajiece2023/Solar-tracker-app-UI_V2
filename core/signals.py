"""Qt SignalBus singleton for decoupled cross-component communication."""

from PySide6.QtCore import QObject, Signal


class SignalBus(QObject):
    """Central event bus connecting services, workers, and UI widgets."""

    # Data updates
    tracker_data_updated = Signal(object)      # TrackerData
    weather_data_updated = Signal(object)      # WeatherData
    
    # Status updates
    tracker_connection_changed = Signal(str, str) # status, details
    weather_connection_changed = Signal(str, str) # status, details
    
    # Alarms and Events
    alarm_triggered = Signal(object)           # AlarmEvent
    alarm_acknowledged = Signal(str)           # alarm_id
    alarm_cleared = Signal(str)                # alarm_id
    event_logged = Signal(str, str, str)       # level, category, message
    
    # UI Control
    navigation_requested = Signal(int)         # NavigationIndex
    sidebar_toggled = Signal(bool)             # is_expanded
    
    # Weather Ethernet Transfer
    weather_ethernet_transferred = Signal(bool, str) # success, frame_str
    weather_transfer_requested = Signal(str)         # format_type
    weather_history_transfer_requested = Signal(float) # hours

    # Settings & Control
    settings_updated = Signal(dict)
    tracker_command_sent = Signal(str, float)  # command, value (e.g. set_target_angle, 45.0)
    simulation_mode_toggled = Signal(bool)
    simulation_speed_changed = Signal(float)

    # Live Communication Frame Logging (Direction: TX/RX/SYS/ERR, Payload, Comment)
    comm_frame_logged = Signal(str, str, str)


# Global instance
signals = SignalBus()
