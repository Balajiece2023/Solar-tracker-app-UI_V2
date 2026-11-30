"""Qt Application coordinator and lifecycle management."""

import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication
from ui.main_window import MainWindow
from services.tracker_service import tracker_service
from services.weather_service import weather_service
from services.alarm_service import alarm_service
from core.logger import app_logger


class SolarTrackerApplication:
    """Manages PySide6 application lifecycle, background workers, and shutdown hooks."""

    def __init__(self):
        # Enable High-DPI scaling
        QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
        self.app = QApplication(sys.argv)
        self.app.setApplicationName("SolarTracker")
        self.app.setOrganizationName("SolarIntelligence")

        self.window = MainWindow()

    def run(self) -> int:
        app_logger.info("Starting SolarTracker services and UI...")

        # 1. Start Tracker Data Acquisition (Simulation or Ethernet)
        tracker_service.start()

        # 2. Start Live Weather Acquisition
        weather_service.start()

        # 3. Present UI
        self.window.show()

        # 4. Connect graceful exit
        self.app.aboutToQuit.connect(self._on_exit)

        return self.app.exec()

    def _on_exit(self):
        app_logger.info("Shutting down SolarTracker application...")
        tracker_service.stop()
        weather_service.stop()
        app_logger.info("Application terminated cleanly.")
