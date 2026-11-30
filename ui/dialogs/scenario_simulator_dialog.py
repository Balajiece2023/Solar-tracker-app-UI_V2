"""Scenario Simulator Dialog allowing instant testing and demonstration of all 18 scenarios."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QPushButton,
    QLabel,
    QFrame,
)
from scenario_engine.scenario_state import ScenarioType
from scenario_engine.scenario_manager import scenario_manager
from ui.themes.theme_manager import theme_manager


class ScenarioSimulatorDialog(QDialog):
    """
    Developer & Demonstration Scenario Simulator.
    Injects synthetic environmental states into the Scenario Engine
    to verify dynamic visual transitions, gradients, and safety alerts.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Scenario Simulator • Interactive Environment Testing")
        self.setFixedSize(760, 560)

        theme = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {theme.bg_main}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Header
        hdr = QVBoxLayout()
        title = QLabel("🧪 Scenario Engine Simulator & Live Stress Tester")
        title.setStyleSheet(f"font-size: 19px; font-weight: 800; color: {theme.text_primary};")
        sub = QLabel("Select an environmental scenario below to test real-time atmospheric, particle, and alarm reactions.")
        sub.setStyleSheet(f"font-size: 12px; color: {theme.text_secondary};")
        hdr.addWidget(title)
        hdr.addWidget(sub)
        layout.addLayout(hdr)

        # Grid of Scenario Buttons
        grid = QGridLayout()
        grid.setSpacing(10)

        scenarios = [
            ("☀️ Normal Sunny", ScenarioType.NORMAL_SUNNY, "#0284C7"),
            ("💨 High Wind Flow", ScenarioType.HIGH_WIND, "#F59E0B"),
            ("🌪️ Extreme Storm Gale", ScenarioType.EXTREME_WIND, "#DC2626"),
            ("🌀 Cyclone Gale Vortex", ScenarioType.CYCLONE, "#7C3AED"),
            ("🌊 Flood Inundation", ScenarioType.FLOODING, "#0EA5E9"),
            ("⛈️ Heavy Torrential Rain", ScenarioType.HEAVY_RAIN, "#0284C7"),
            ("🌧️ Rainy Precipitation", ScenarioType.RAINY, "#06B6D4"),
            ("🔥 Heat Wave High-Temp", ScenarioType.HIGH_TEMP, "#EA580C"),
            ("❄️ Cold Frost Environment", ScenarioType.COLD, "#0284C7"),
            ("⚡ High Solar Radiance", ScenarioType.HIGH_SOLAR, "#10B981"),
            ("☁️ Overcast Low Solar", ScenarioType.LOW_SOLAR, "#64748B"),
            ("🌙 Celestial Night Sky", ScenarioType.NIGHT, "#1E1B4B"),
            ("🔋 Battery Fast Charging", ScenarioType.BATTERY_CHARGING, "#10B981"),
            ("🔄 Battery Discharging", ScenarioType.BATTERY_DISCHARGING, "#0284C7"),
            ("⚠️ Battery Low Warning", ScenarioType.BATTERY_LOW, "#D97706"),
            ("🚨 Battery Critical Depletion", ScenarioType.BATTERY_CRITICAL, "#DC2626"),
            ("⚙️ Motor Overcurrent Fault", ScenarioType.MOTOR_OVERCURRENT, "#B91C1C"),
            ("▶️ Tracker Slewing Motion", ScenarioType.TRACKER_MOVING, "#06B6D4"),
            ("🎯 Target Angle Locked", ScenarioType.TARGET_REACHED, "#10B981"),
            ("🔌 Network Comm Failure", ScenarioType.COMM_FAILURE, "#7F1D1D"),
            ("📡 Sensor Offline Error", ScenarioType.SENSOR_UNAVAILABLE, "#64748B"),
        ]

        row, col = 0, 0
        for label, sc_type, color in scenarios:
            btn = QPushButton(label)
            btn.setFixedHeight(38)
            btn.setStyleSheet(f"""
                QPushButton {{
                    background-color: {color}20;
                    color: {color};
                    border: 1px solid {color}60;
                    border-radius: 8px;
                    font-weight: 700;
                    font-size: 12px;
                    text-align: left;
                    padding-left: 12px;
                }}
                QPushButton:hover {{
                    background-color: {color};
                    color: #FFFFFF;
                }}
            """)
            btn.clicked.connect(lambda checked, s=sc_type: self._apply_scenario(s))
            grid.addWidget(btn, row, col)
            col += 1
            if col >= 3:
                col = 0
                row += 1

        layout.addLayout(grid)

        # Reset button
        footer = QHBoxLayout()
        reset_btn = QPushButton("🔄 Return to Live Hardware / Real Telemetry")
        reset_btn.setFixedHeight(36)
        reset_btn.setStyleSheet("background-color: #10B981; color: white; font-weight: 700;")
        reset_btn.clicked.connect(self._reset_live)
        footer.addWidget(reset_btn)

        footer.addStretch()
        close_btn = QPushButton("Done")
        close_btn.setFixedSize(90, 36)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

    def _apply_scenario(self, scenario: ScenarioType):
        scenario_manager.set_demo_override(scenario)

    def _reset_live(self):
        scenario_manager.set_demo_override(None)
