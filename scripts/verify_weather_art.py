"""Test and render verification script for new organic weather rendering engine."""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
os.environ["QT_QPA_PLATFORM"] = "offscreen"

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication
from app.bootstrap import bootstrap
from ui.main_window import MainWindow
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType


def run_weather_art_verification():
    print("=" * 60)
    print("VERIFYING ORGANIC ILLUSTRATIVE WEATHER VISUALS")
    print("=" * 60)

    bootstrap()
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()

    scenarios_to_capture = [
        (ScenarioType.NORMAL_SUNNY, "weather_art_sunny.png", "Sunny & Crepuscular Sunbeams"),
        (ScenarioType.HIGH_WIND, "weather_art_windy.png", "Windy & Tumbling Leaves"),
        (ScenarioType.RAINY, "weather_art_rainy.png", "Rainy & Slanted Droplets"),
        (ScenarioType.EXTREME_WIND, "weather_art_stormy.png", "Stormy & Branching Lightning"),
    ]

    output_dir = PROJECT_ROOT / "screenshots"
    output_dir.mkdir(exist_ok=True)
    artifact_dir = Path(r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b")

    for sc_type, filename, label in scenarios_to_capture:
        scenario_manager.set_demo_override(sc_type)
        # Advance multiple animation ticks to let wind and particles move
        for _ in range(15):
            window.overview_page.background_canvas._on_tick()
            app.processEvents()

        # Capture main window
        pixmap = window.grab()
        local_path = output_dir / filename
        pixmap.save(str(local_path))

        # Copy to artifact dir for direct user viewing
        if artifact_dir.exists():
            art_path = artifact_dir / filename
            pixmap.save(str(art_path))

        print(f"  [+] Captured {label} -> {filename}")

    # Re-engage live telemetry
    scenario_manager.set_demo_override(None)
    app.processEvents()

    print("=" * 60)
    print("ALL WEATHER ART RENDERINGS GENERATED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_weather_art_verification()
