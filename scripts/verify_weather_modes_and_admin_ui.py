"""Script to capture visual verification screenshots of Admin Gatekeeper, Locked/Unlocked Tracker, and Weather Dialogs."""

import os
import sys

# Ensure project root is in sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from app.application import SolarTrackerApplication
from services.auth_service import auth_service
from ui.dialogs.weather_mode_config_dialog import WeatherModeConfigDialog
from ui.dialogs.position_modes_config_dialog import PositionModesConfigDialog
from ui.dialogs.flood_alert_dialog import FloodAlertDialog

ARTIFACT_DIR = r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b"


def main():
    solar_app = SolarTrackerApplication()
    app = solar_app.app
    window = solar_app.window

    window.resize(1366, 768)
    window.show()
    app.processEvents()

    # 1. View-Only Tracker Page
    auth_service.logout()
    window.navigate_to_page(1)  # Tracker Page
    app.processEvents()
    p1 = os.path.join(ARTIFACT_DIR, "tracker_page_view_only_locked.png")
    window.grab().save(p1)
    print(f"Saved: {p1}")

    # 2. Admin Gatekeeper Screen (Page 6)
    window.navigate_to_page(6)  # Admin Console
    app.processEvents()
    p2 = os.path.join(ARTIFACT_DIR, "admin_console_gatekeeper_locked.png")
    window.grab().save(p2)
    print(f"Saved: {p2}")

    # 3. Authenticate as Admin
    auth_service.login("Universal123")
    app.processEvents()

    # 4. Unlocked Admin Console (Page 6)
    p3 = os.path.join(ARTIFACT_DIR, "admin_console_unlocked_telemetry.png")
    window.grab().save(p3)
    print(f"Saved: {p3}")

    # 5. Unlocked Tracker Page with General Modes & Position Modes
    window.navigate_to_page(1)
    app.processEvents()
    p4 = os.path.join(ARTIFACT_DIR, "tracker_page_admin_unlocked_controls.png")
    window.grab().save(p4)
    print(f"Saved: {p4}")

    # 6. Weather Mode Configuration Dialog (WIND)
    dlg_wind = WeatherModeConfigDialog("WIND", window)
    dlg_wind.show()
    app.processEvents()
    p5 = os.path.join(ARTIFACT_DIR, "weather_mode_config_dialog_wind.png")
    dlg_wind.grab().save(p5)
    print(f"Saved: {p5}")
    dlg_wind.close()

    # 7. Weather Mode Configuration Dialog (Simultaneous Collisions Tab)
    dlg_col = WeatherModeConfigDialog("RAIN", window)
    dlg_col.tabs.setCurrentIndex(1)  # Collisions Tab
    dlg_col.show()
    app.processEvents()
    p6 = os.path.join(ARTIFACT_DIR, "weather_mode_collision_matrix_tab.png")
    dlg_col.grab().save(p6)
    print(f"Saved: {p6}")
    dlg_col.close()

    # 8. Position Modes Configuration Dialog
    dlg_pos = PositionModesConfigDialog(window)
    dlg_pos.show()
    app.processEvents()
    p7 = os.path.join(ARTIFACT_DIR, "position_modes_config_dialog.png")
    dlg_pos.grab().save(p7)
    print(f"Saved: {p7}")
    dlg_pos.close()

    # 9. Emergency Flood Alert Modal Popup
    dlg_flood = FloodAlertDialog(
        "Physical flood water sensor triggered on pedestal!\nTransmitted Emergency Command: SETANG-95\nTracker elevated to safe stow flat position.",
        window,
    )
    dlg_flood.show()
    app.processEvents()
    p8 = os.path.join(ARTIFACT_DIR, "flood_alert_emergency_popup.png")
    dlg_flood.grab().save(p8)
    print(f"Saved: {p8}")
    dlg_flood.close()

    print("All screenshots successfully captured!")
    sys.exit(0)


if __name__ == "__main__":
    main()
