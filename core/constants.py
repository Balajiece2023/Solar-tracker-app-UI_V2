"""Application constants and Design System styling specifications."""

from enum import Enum

# Design System Theme Colors
COLOR_MAIN_BG = "#F5F8FC"
COLOR_CARD_BG = "#FFFFFF"
COLOR_PRIMARY_BLUE = "#2563EB"
COLOR_SECONDARY_BLUE = "#1D4ED8"
COLOR_CYAN = "#06B6D4"
COLOR_NAVY = "#142B4A"
COLOR_SUCCESS = "#16A34A"
COLOR_WARNING = "#F59E0B"
COLOR_CRITICAL = "#DC2626"
COLOR_MAIN_TEXT = "#172B4D"
COLOR_SECONDARY_TEXT = "#718096"
COLOR_BORDER = "#E2E8F0"
COLOR_CARD_BORDER = "#EDF2F7"
COLOR_MUTED_BG = "#EEF2F6"
COLOR_HOVER_BG = "#F8FAFC"
COLOR_ACCENT_LIGHT = "#EBF5FF"
COLOR_DARK_HEADER = "#0F172A"

# Chart Palette
CHART_BG = "#FFFFFF"
CHART_GRID = "#E2E8F0"
CHART_LINE_BLUE = "#2563EB"
CHART_LINE_CYAN = "#06B6D4"
CHART_LINE_GREEN = "#16A34A"
CHART_LINE_AMBER = "#F59E0B"
CHART_LINE_RED = "#DC2626"
CHART_LINE_PURPLE = "#8B5CF6"

class NavigationIndex(int, Enum):
    OVERVIEW = 0
    SOLAR_TRACKER = 1
    WEATHER_STATION = 2
    BATTERY_MONITORING = 3
    ELECTRICAL_PARAMS = 4
    HISTORICAL_ANALYTICS = 5
    COMMUNICATION = 6
    EVENT_ALARM_LOGS = 7
    SETTINGS = 8

NAV_ITEMS = [
    {"index": NavigationIndex.OVERVIEW, "title": "Overview Dashboard", "icon": "dashboard"},
    {"index": NavigationIndex.SOLAR_TRACKER, "title": "Solar Tracker", "icon": "solar_panel"},
    {"index": NavigationIndex.WEATHER_STATION, "title": "Weather Station", "icon": "weather"},
    {"index": NavigationIndex.BATTERY_MONITORING, "title": "Battery Monitoring", "icon": "battery"},
    {"index": NavigationIndex.ELECTRICAL_PARAMS, "title": "Electrical Parameters", "icon": "bolt"},
    {"index": NavigationIndex.HISTORICAL_ANALYTICS, "title": "Historical Analytics", "icon": "analytics"},
    {"index": NavigationIndex.COMMUNICATION, "title": "Admin Console", "icon": "shield"},
    {"index": NavigationIndex.EVENT_ALARM_LOGS, "title": "Event & Alarm Logs", "icon": "alarm"},
    {"index": NavigationIndex.SETTINGS, "title": "Settings", "icon": "settings"},
]

class AlarmSeverity(str, Enum):
    INFO = "INFO"
    WARNING = "WARNING"
    CRITICAL = "CRITICAL"

class TrackerMode(str, Enum):
    AUTO_TRACKING = "AUTO_TRACKING"
    MANUAL = "MANUAL"
    STOW_WIND = "STOW_WIND"
    NIGHT_STOW = "NIGHT_STOW"
    CALIBRATION = "CALIBRATION"
    ERROR = "ERROR"

class ConnectionState(str, Enum):
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    SIMULATING = "SIMULATING"
    ERROR = "ERROR"
