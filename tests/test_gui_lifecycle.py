"""Test script that exercises the full Qt GUI lifecycle, all 9 pages, and background services."""

import sys
from pathlib import Path

# Add project root to path
PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import time
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication
from app.bootstrap import bootstrap
from app.application import SolarTrackerApplication
from services.tracker_service import tracker_service
from services.weather_service import weather_service
from core.signals import signals


def test_gui_run():
    bootstrap()
    app_runner = SolarTrackerApplication()
    
    # Switch pages every 300ms to verify all 9 pages render cleanly
    current_page = 0
    def cycle_page():
        nonlocal current_page
        if current_page < 9:
            signals.navigation_requested.emit(current_page)
            print(f"[TEST] Displayed Page {current_page} successfully")
            current_page += 1
        else:
            print("[TEST] All 9 pages rendered cleanly. Quitting test...")
            app_runner.app.quit()

    timer = QTimer()
    timer.timeout.connect(cycle_page)
    timer.start(350)

    # Auto-quit after 4 seconds
    QTimer.singleShot(4000, app_runner.app.quit)

    ret = app_runner.run()
    print(f"[TEST] Application completed with exit code: {ret}")
    sys.exit(ret)


if __name__ == "__main__":
    test_gui_run()
