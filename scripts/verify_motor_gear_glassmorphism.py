"""Script to verify Solar Tracker Motor + Gear System + Panel and Dynamic Glassmorphism."""

import sys
import os
import time
from pathlib import Path

# Ensure root dir is in sys.path
root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from PySide6.QtGui import QPixmap

from ui.main_window import MainWindow
from ui.themes.theme_manager import theme_manager
from ui.themes.theme_definition import ThemeId
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from models.tracker_model import TrackerData
from core.signals import signals


def main():
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1380, 880)
    window.show()

    output_dir = Path(r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b")
    output_dir.mkdir(parents=True, exist_ok=True)

    # Allow layout and paint events to settle
    app.processEvents()
    time.sleep(0.5)
    app.processEvents()

    # 1. Capture Overview Page in SOLAR HORIZON (Light Theme, Crystal Frosted Glass)
    theme_manager.set_theme(ThemeId.SOLAR_HORIZON)
    scenario_manager.set_demo_override(ScenarioType.NORMAL_SUNNY)
    window.navigate_to_page(0)  # Overview Page
    app.processEvents()
    time.sleep(0.6)
    app.processEvents()

    p1 = window.grab()
    p1.save(str(output_dir / "overview_light_crystal_glass.png"), "PNG")
    print("Saved overview_light_crystal_glass.png")

    # 2. Capture Tracker Page in SOLAR HORIZON (Light Theme)
    window.navigate_to_page(1)  # Tracker Page
    # Feed realistic tracking data
    dummy_data = TrackerData(
        current_angle=-28.5,
        target_angle=-28.0,
        motor_state="MOVING_WEST",
        pv_power=620.0,
        motor_current=1.85,
        motor_voltage=12.4,
        battery_voltage=13.6,
        battery_soc=82.0,
    )
    signals.tracker_data_updated.emit(dummy_data)
    app.processEvents()
    time.sleep(0.6)
    app.processEvents()

    p2 = window.grab()
    p2.save(str(output_dir / "tracker_light_motor_gear.png"), "PNG")
    print("Saved tracker_light_motor_gear.png")

    # 3. Capture Overview Page in DARK COMMAND (Dark Theme, Frosted Smoked Obsidian Glass)
    theme_manager.set_theme(ThemeId.DARK_COMMAND)
    window.navigate_to_page(0)  # Overview Page
    app.processEvents()
    time.sleep(0.6)
    app.processEvents()

    p3 = window.grab()
    p3.save(str(output_dir / "overview_dark_command_glass.png"), "PNG")
    print("Saved overview_dark_command_glass.png")

    # 4. Capture Tracker Page in MOTOR OVERCURRENT with Rising Smoke Puffs
    window.navigate_to_page(1)  # Tracker Page
    scenario_manager.set_demo_override(ScenarioType.MOTOR_OVERCURRENT)
    overcurrent_data = TrackerData(
        current_angle=35.0,
        target_angle=35.0,
        motor_state="OVERCURRENT_FAULT",
        pv_power=410.0,
        motor_current=3.45,  # > 2.5A
        motor_voltage=11.2,
        battery_voltage=12.8,
        battery_soc=75.0,
    )
    signals.tracker_data_updated.emit(overcurrent_data)

    # Let smoke particles tick for 30 cycles
    for _ in range(30):
        app.processEvents()
        time.sleep(0.04)

    p4 = window.grab()
    p4.save(str(output_dir / "tracker_motor_overcurrent_smoke_fixed.png"), "PNG")
    print("Saved tracker_motor_overcurrent_smoke_fixed.png")

    # 5. Capture Close-up of the RealSolarPanelTracker Canvas (Motor + Gear System + Panel)
    visualizer = window.tracker_page.visualizer
    p5 = visualizer.grab()
    p5.save(str(output_dir / "tracker_canvas_closeup_sketch_matched.png"), "PNG")
    print("Saved tracker_canvas_closeup_sketch_matched.png")

    window.close()
    print("All verification snapshots successfully generated!")


if __name__ == "__main__":
    main()
