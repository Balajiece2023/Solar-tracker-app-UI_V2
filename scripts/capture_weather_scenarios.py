"""Script to render and capture all natural weather scenarios matching user reference art."""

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
from scenario_engine.scenario_state import ScenarioType
from scenario_engine.scenario_manager import scenario_manager


def capture_all_weather_scenes():
    bootstrap()
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()

    output_dir = PROJECT_ROOT / "screenshots"
    output_dir.mkdir(exist_ok=True)

    scenarios_to_capture = [
        (ScenarioType.NORMAL_SUNNY, "weather_sunny.png"),
        (ScenarioType.HIGH_WIND, "weather_windy.png"),
        (ScenarioType.RAINY, "weather_rainy.png"),
        (ScenarioType.EXTREME_WIND, "weather_stormy.png"),
        (ScenarioType.COLD, "weather_snowy.png"),
    ]

    for sc_type, filename in scenarios_to_capture:
        print(f"[*] Rendering Scenario: {sc_type.value} -> {filename}")
        scenario_manager.set_demo_override(sc_type)

        # Trigger lightning if storm
        if sc_type == ScenarioType.EXTREME_WIND:
            bg = window.overview_page.background_canvas
            bg._lightning_flash = 1.0
            bg._generate_branching_lightning(window.width(), window.height())

        app.processEvents()

        # Let dynamic particles advance a few ticks for rich visual state
        bg = window.overview_page.background_canvas
        for _ in range(12):
            bg._on_tick()
            app.processEvents()

        pix = window.grab()
        target_path = output_dir / filename
        pix.save(str(target_path))
        print(f"    Saved: {target_path}")

    print("\n[✓] All weather reference scenarios captured successfully!")


if __name__ == "__main__":
    capture_all_weather_scenes()
