"""Verification script testing integrated electric motor, overcurrent smoke effect, and upgraded atmospheric scenarios."""

import sys
import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
# Run on native platform for crisp typography
if "QT_QPA_PLATFORM" in os.environ:
    del os.environ["QT_QPA_PLATFORM"]

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QApplication
from app.bootstrap import bootstrap
from ui.main_window import MainWindow
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from models.tracker_model import TrackerData
from models.weather_model import WeatherData


def run_verification():
    print("=" * 60)
    print("VERIFYING MOTOR INTEGRATION, SMOKE EFFECT & WEATHER SCENARIOS")
    print("=" * 60)

    bootstrap()
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1366, 768)
    window.show()
    app.processEvents()

    hero_tracker = window.overview_page.hero_tracker
    bg_canvas = window.overview_page.background_canvas
    output_dir = PROJECT_ROOT / "screenshots"
    output_dir.mkdir(exist_ok=True)
    artifact_dir = Path(r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b")

    # -------------------------------------------------------------
    # 1. Normal Tracking: Active Motor Slew (ON, 1.85A, Zero Oil Leak)
    # -------------------------------------------------------------
    scenario_manager.set_demo_override(ScenarioType.NORMAL_SUNNY)
    hero_tracker.set_tracker_data(
        current_angle=24.5,
        target_angle=25.0,
        motor_state="MOVING_WEST",
        pv_power=215.0,
        motor_current=1.85,
        motor_voltage=12.4,
    )
    for _ in range(20):
        hero_tracker._on_tick()
        bg_canvas._on_tick()
        app.processEvents()

    pixmap_normal = window.grab()
    pixmap_normal.save(str(output_dir / "tracker_motor_active.png"))
    if artifact_dir.exists():
        pixmap_normal.save(str(artifact_dir / "tracker_motor_active.png"))
    print("  [+] Captured Active Motor Slew -> tracker_motor_active.png")

    # Also capture just the hero tracker canvas closeup
    pixmap_tracker_close = hero_tracker.grab()
    pixmap_tracker_close.save(str(output_dir / "hero_tracker_motor_closeup.png"))
    if artifact_dir.exists():
        pixmap_tracker_close.save(str(artifact_dir / "hero_tracker_motor_closeup.png"))
    print("  [+] Captured Hero Tracker Closeup -> hero_tracker_motor_closeup.png")

    # -------------------------------------------------------------
    # 2. Motor Overcurrent: High Current (3.45A) + Smoke Effect
    # -------------------------------------------------------------
    scenario_manager.set_demo_override(ScenarioType.MOTOR_OVERCURRENT)
    hero_tracker.set_tracker_data(
        current_angle=38.0,
        target_angle=45.0,
        motor_state="MOTOR_OVERCURRENT",
        pv_power=140.0,
        motor_current=3.45,
        motor_voltage=11.2,
    )
    # Advance ticks to spawn and billow smoke particles
    for _ in range(35):
        hero_tracker._on_tick()
        bg_canvas._on_tick()
        app.processEvents()

    print(f"  [i] Smoke particles generated: {len(hero_tracker._smoke_particles)}")
    assert len(hero_tracker._smoke_particles) > 0, "Smoke particles should have spawned during overcurrent!"

    pixmap_smoke = window.grab()
    pixmap_smoke.save(str(output_dir / "tracker_motor_overcurrent_smoke.png"))
    if artifact_dir.exists():
        pixmap_smoke.save(str(artifact_dir / "tracker_motor_overcurrent_smoke.png"))
    print("  [+] Captured Motor Overcurrent & Smoke -> tracker_motor_overcurrent_smoke.png")

    pixmap_smoke_close = hero_tracker.grab()
    pixmap_smoke_close.save(str(output_dir / "hero_tracker_smoke_closeup.png"))
    if artifact_dir.exists():
        pixmap_smoke_close.save(str(artifact_dir / "hero_tracker_smoke_closeup.png"))
    print("  [+] Captured Smoke Effect Closeup -> hero_tracker_smoke_closeup.png")

    # -------------------------------------------------------------
    # 3. Cyclone Scenario: Volumetric Tornado Funnel Cloud & Debris
    # -------------------------------------------------------------
    scenario_manager.set_demo_override(ScenarioType.CYCLONE)
    hero_tracker.set_tracker_data(
        current_angle=0.0,
        target_angle=0.0,
        motor_state="STOW_HOLD",
        pv_power=0.0,
        motor_current=0.08,
        motor_voltage=12.2,
    )
    for _ in range(25):
        hero_tracker._on_tick()
        bg_canvas._on_tick()
        app.processEvents()

    pixmap_cyclone = window.grab()
    pixmap_cyclone.save(str(output_dir / "weather_cyclone_tornado.png"))
    if artifact_dir.exists():
        pixmap_cyclone.save(str(artifact_dir / "weather_cyclone_tornado.png"))
    print("  [+] Captured Cyclone Tornado Funnel -> weather_cyclone_tornado.png")

    # -------------------------------------------------------------
    # 4. Heavy Rain Scenario: Storm Vegetation, Outflow & Downpour
    # -------------------------------------------------------------
    scenario_manager.set_demo_override(ScenarioType.HEAVY_RAIN)
    hero_tracker.set_tracker_data(
        current_angle=0.0,
        target_angle=0.0,
        motor_state="STOW_HOLD",
        pv_power=0.0,
        motor_current=0.06,
        motor_voltage=12.2,
    )
    for _ in range(25):
        hero_tracker._on_tick()
        bg_canvas._on_tick()
        app.processEvents()

    pixmap_heavy_rain = window.grab()
    pixmap_heavy_rain.save(str(output_dir / "weather_heavy_rain_storm.png"))
    if artifact_dir.exists():
        pixmap_heavy_rain.save(str(artifact_dir / "weather_heavy_rain_storm.png"))
    print("  [+] Captured Heavy Rain & Storm Outflow -> weather_heavy_rain_storm.png")

    # -------------------------------------------------------------
    # 5. Flooding Scenario: Submerged Pedestal & Sloshing Flood Waves
    # -------------------------------------------------------------
    scenario_manager.set_demo_override(ScenarioType.FLOODING)
    hero_tracker.set_tracker_data(
        current_angle=0.0,
        target_angle=0.0,
        motor_state="STOW_HOLD",
        pv_power=0.0,
        motor_current=0.05,
        motor_voltage=12.1,
    )
    for _ in range(25):
        hero_tracker._on_tick()
        bg_canvas._on_tick()
        app.processEvents()

    pixmap_flood = window.grab()
    pixmap_flood.save(str(output_dir / "weather_flooding_pedestal.png"))
    if artifact_dir.exists():
        pixmap_flood.save(str(artifact_dir / "weather_flooding_pedestal.png"))
    print("  [+] Captured Flooding Pedestal -> weather_flooding_pedestal.png")

    scenario_manager.set_demo_override(None)
    app.processEvents()
    print("=" * 60)
    print("ALL VERIFICATIONS COMPLETED SUCCESSFULLY!")
    print("=" * 60)


if __name__ == "__main__":
    run_verification()
