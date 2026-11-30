"""Verification script for Weather Station Record Ethernet Transfer UI."""

import sys
import time
from pathlib import Path

root_dir = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(root_dir))

from PySide6.QtWidgets import QApplication, QScrollArea
from ui.main_window import MainWindow
from ui.themes.theme_manager import theme_manager
from ui.themes.theme_definition import ThemeId
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from models.weather_model import WeatherData
from core.signals import signals
from datetime import datetime


def main():
    app = QApplication.instance() or QApplication(sys.argv)

    window = MainWindow()
    window.resize(1380, 880)
    window.show()

    output_dir = Path(r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b")
    output_dir.mkdir(parents=True, exist_ok=True)

    app.processEvents()
    time.sleep(0.5)
    app.processEvents()

    # Create realistic weather data
    sample_wx = WeatherData(
        temperature=31.2,
        temp_min=24.5,
        temp_max=34.8,
        feels_like=35.0,
        dew_point=23.1,
        wind_speed=12.5,
        wind_gust=18.2,
        wind_direction=135.0,
        wind_direction_cardinal="SE",
        rain_rate=0.0,
        rain_daily=2.4,
        pressure=1012.8,
        humidity=68.0,
        solar_radiation=785.0,
        uv_index=6.4,
        condition="Partly Cloudy",
        source_name="Weather Underground",
        station_id="IPONDI14",
        is_live=True,
        timestamp=datetime.now(),
    )

    # 1. Weather Page Verification
    window.navigate_to_page(2)  # Weather Station Page
    theme_manager.set_theme(ThemeId.SOLAR_HORIZON)
    scenario_manager.set_demo_override(ScenarioType.NORMAL_SUNNY)
    signals.weather_data_updated.emit(sample_wx)

    # Simulate Ethernet Weather Transfer event
    frame_text = "WXDATA-TEMP:31.2,WIND:12.5,GUST:18.2,DIR:135,RAIN:0.0,PRESS:1012.8,HUM:68,SOLAR:785.0,UV:6.4,COND:Partly_Cloudy"
    signals.weather_ethernet_transferred.emit(True, frame_text)

    # Scroll weather page to bring Ethernet dock into view
    weather_page = window.weather_page
    scroll_bar = weather_page.findChild(QScrollArea).verticalScrollBar()
    scroll_bar.setValue(scroll_bar.maximum())

    app.processEvents()
    time.sleep(0.6)
    app.processEvents()

    p1 = window.grab()
    p1.save(str(output_dir / "weather_page_ethernet_transfer.png"), "PNG")
    print("Saved weather_page_ethernet_transfer.png")

    # 2. Communication Page Verification
    window.navigate_to_page(6)  # Communication Page
    # Trigger another weather transfer event to populate terminal
    signals.weather_ethernet_transferred.emit(True, frame_text)

    app.processEvents()
    time.sleep(0.6)
    app.processEvents()

    p2 = window.grab()
    p2.save(str(output_dir / "communication_page_weather_transfer.png"), "PNG")
    print("Saved communication_page_weather_transfer.png")

    print("All weather Ethernet UI verification snapshots saved successfully!")


if __name__ == "__main__":
    main()
