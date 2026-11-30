"""Main Window tying together Sidebar, Header, Alarm Banner, and the 9 pages."""

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QIcon, QAction
from PySide6.QtWidgets import (
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QStackedWidget,
    QStatusBar,
)
from ui.components.sidebar import Sidebar
from ui.components.header import Header
from ui.components.alarm_banner import AlarmBanner
from ui.pages.overview_page import OverviewPage
from ui.pages.tracker_page import TrackerPage
from ui.pages.weather_page import WeatherPage
from ui.pages.battery_page import BatteryPage
from ui.pages.electrical_page import ElectricalPage
from ui.pages.analytics_page import AnalyticsPage
from ui.pages.admin_console_page import AdminConsolePage
from ui.pages.alarms_page import AlarmsPage
from ui.pages.settings_page import SettingsPage
from services.weather_mode_service import weather_mode_service
from ui.dialogs.flood_alert_dialog import FloodAlertDialog
from ui.styles.theme import QSS_STYLE
from ui.themes.theme_manager import theme_manager
from core.signals import signals
from core.constants import NavigationIndex


class MainWindow(QMainWindow):
    """
    SolarTracker – Solar Intelligence & Weather Monitoring Desktop Application.
    Premium Industrial IoT Dashboard.
    """

    def __init__(self):
        super().__init__()
        self.setWindowTitle("SolarTracker – Solar Intelligence & Weather Monitoring")
        self.resize(1340, 840)
        self.setMinimumSize(1100, 700)

        # Set Window Icon
        import os
        from pathlib import Path
        icon_path = Path(__file__).resolve().parent.parent / "assets" / "icons" / "app_icon.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        # Apply Global Design System Stylesheet from active Theme
        self.setStyleSheet(theme_manager.current_theme.generate_qss())
        theme_manager.theme_changed.connect(lambda t: self.setStyleSheet(t.generate_qss()))

        central_widget = QWidget(self)
        self.setCentralWidget(central_widget)

        # Root layout: Horizontal [Sidebar | Right Content Area]
        root_layout = QHBoxLayout(central_widget)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # 1. Collapsible Sidebar
        self.sidebar = Sidebar(self)
        root_layout.addWidget(self.sidebar)

        # 2. Right Content Area: Vertical [Alarm Banner -> Header -> QStackedWidget]
        content_area = QWidget()
        content_layout = QVBoxLayout(content_area)
        content_layout.setContentsMargins(0, 0, 0, 0)
        content_layout.setSpacing(0)

        # Top Alarm Banner (pops down on critical/warning alarms)
        self.alarm_banner = AlarmBanner(content_area)
        content_layout.addWidget(self.alarm_banner)

        # Header Bar
        self.header = Header(content_area)
        content_layout.addWidget(self.header)

        # 9 Application Pages stacked
        self.page_stack = QStackedWidget(content_area)
        self.overview_page = OverviewPage()
        self.tracker_page = TrackerPage()
        self.weather_page = WeatherPage()
        self.battery_page = BatteryPage()
        self.electrical_page = ElectricalPage()
        self.analytics_page = AnalyticsPage()
        self.admin_console_page = AdminConsolePage()
        self.alarms_page = AlarmsPage()
        self.settings_page = SettingsPage()

        self.page_stack.addWidget(self.overview_page)       # Index 0
        self.page_stack.addWidget(self.tracker_page)        # Index 1
        self.page_stack.addWidget(self.weather_page)        # Index 2
        self.page_stack.addWidget(self.battery_page)        # Index 3
        self.page_stack.addWidget(self.electrical_page)     # Index 4
        self.page_stack.addWidget(self.analytics_page)      # Index 5
        self.page_stack.addWidget(self.admin_console_page)  # Index 6
        self.page_stack.addWidget(self.alarms_page)         # Index 7
        self.page_stack.addWidget(self.settings_page)       # Index 8

        content_layout.addWidget(self.page_stack, 1)
        root_layout.addWidget(content_area, 1)

        # Connect navigation
        signals.navigation_requested.connect(self.navigate_to_page)

        # Connect emergency flood detection modal popup
        weather_mode_service.flood_detected.connect(self._on_flood_detected)

    @Slot(str)
    def _on_flood_detected(self, msg: str):
        dialog = FloodAlertDialog(msg, self)
        dialog.exec()

    @Slot(int)
    def navigate_to_page(self, index: int):
        if 0 <= index < self.page_stack.count():
            self.page_stack.setCurrentIndex(index)
            self.header.set_title_from_index(index)
            self.sidebar.set_active_index(index)
            # If navigating to Analytics, refresh data
            if index == int(NavigationIndex.HISTORICAL_ANALYTICS):
                self.analytics_page.load_data()
            elif index == int(NavigationIndex.EVENT_ALARM_LOGS):
                self.alarms_page.load_alarms()
                self.alarms_page.load_events()
