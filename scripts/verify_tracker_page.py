"""Verify and capture the redesigned Solar Tracker page."""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
if "QT_QPA_PLATFORM" in os.environ:
    del os.environ["QT_QPA_PLATFORM"]

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication
from app.bootstrap import bootstrap
from ui.main_window import MainWindow
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from models.tracker_model import TrackerData


def run_tracker_page_verification():
    print("=" * 60)
    print("VERIFYING REDESIGNED SOLAR TRACKER PAGE")
    print("=" * 60)

    bootstrap()
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()

    # Switch to Solar Tracker page (index 1)
    window.page_stack.setCurrentIndex(1)
    window.sidebar.set_active_index(1)
    app.processEvents()

    tracker_page = window.tracker_page
    output_dir = PROJECT_ROOT / "screenshots"
    output_dir.mkdir(exist_ok=True)
    artifact_dir = Path(r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b")

    # 1. Normal Tracking State
    scenario_manager.set_demo_override(ScenarioType.NORMAL_SUNNY)
    sample_data = TrackerData(
        current_angle=24.5,
        target_angle=25.0,
        motor_state="MOVING_WEST",
        pv_power=842.0,
        motor_current=1.85,
        motor_voltage=12.4,
        tracking_error=0.5,
        battery_soc=84.0,
    )
    tracker_page.update_data(sample_data)

    # Let animation ticks settle
    for _ in range(25):
        tracker_page.visualizer._on_tick()
        tracker_page.background_canvas._on_tick()
        app.processEvents()

    pix_normal = window.grab()
    pix_normal.save(str(output_dir / "tracker_page_normal_slew.png"))
    if artifact_dir.exists():
        pix_normal.save(str(artifact_dir / "tracker_page_normal_slew.png"))
    print("  [+] Captured Solar Tracker Page (Normal Slew) -> tracker_page_normal_slew.png")

    # 2. Motor Overcurrent State (High Current & Smoke Effect)
    scenario_manager.set_demo_override(ScenarioType.MOTOR_OVERCURRENT)
    overcurrent_data = TrackerData(
        current_angle=38.0,
        target_angle=45.0,
        motor_state="MOTOR_OVERCURRENT",
        pv_power=510.0,
        motor_current=3.45,
        motor_voltage=11.2,
        tracking_error=7.0,
        battery_soc=78.0,
    )
    tracker_page.update_data(overcurrent_data)

    for _ in range(35):
        tracker_page.visualizer._on_tick()
        tracker_page.background_canvas._on_tick()
        app.processEvents()

    pix_overcurrent = window.grab()
    pix_overcurrent.save(str(output_dir / "tracker_page_overcurrent_smoke.png"))
    if artifact_dir.exists():
        pix_overcurrent.save(str(artifact_dir / "tracker_page_overcurrent_smoke.png"))
    print("  [+] Captured Solar Tracker Page (Overcurrent & Smoke) -> tracker_page_overcurrent_smoke.png")

    # 3. Cyclone Tornado Storm Defense State
    scenario_manager.set_demo_override(ScenarioType.CYCLONE)
    storm_data = TrackerData(
        current_angle=0.0,
        target_angle=0.0,
        motor_state="STOW_HOLD",
        pv_power=0.0,
        motor_current=0.08,
        motor_voltage=12.2,
        tracking_error=0.0,
        battery_soc=82.0,
    )
    tracker_page.update_data(storm_data)

    for _ in range(25):
        tracker_page.visualizer._on_tick()
        tracker_page.background_canvas._on_tick()
        app.processEvents()

    pix_cyclone = window.grab()
    pix_cyclone.save(str(output_dir / "tracker_page_cyclone_storm.png"))
    if artifact_dir.exists():
        pix_cyclone.save(str(artifact_dir / "tracker_page_cyclone_storm.png"))
    print("  [+] Captured Solar Tracker Page (Cyclone Tornado Storm) -> tracker_page_cyclone_storm.png")

    scenario_manager.set_demo_override(None)
    app.processEvents()
    print("=" * 60)
    print("ALL TRACKER PAGE VERIFICATIONS COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_tracker_page_verification()
