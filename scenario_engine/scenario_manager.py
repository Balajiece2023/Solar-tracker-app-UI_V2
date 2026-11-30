"""Scenario Manager centralizing real-time scenario state transitions and signals."""

from datetime import datetime
from typing import Optional
from PySide6.QtCore import QObject, Signal, Slot
from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from scenario_engine.scenario_state import ScenarioType, ScenarioCompositeState
from scenario_engine.scenario_rules import ScenarioRulesEngine
from core.signals import signals
from core.logger import app_logger


class ScenarioManager(QObject):
    """
    Central Coordinator for the Living Solar Environment.
    Evaluates real-time sensor streams and emits composite scenario states
    to drive background gradients, particle animations, and UI widgets.
    """

    scenario_changed = Signal(object)  # Emits ScenarioCompositeState

    def __init__(self):
        super().__init__()
        self.rules_engine = ScenarioRulesEngine()
        self._current_state = ScenarioCompositeState()
        self._latest_tracker: Optional[TrackerData] = None
        self._latest_weather: Optional[WeatherData] = None
        self._is_connected = True
        self._demo_override: Optional[ScenarioType] = None

        # Connect data bus
        signals.tracker_data_updated.connect(self._on_tracker_updated)
        signals.weather_data_updated.connect(self._on_weather_updated)
        signals.tracker_connection_changed.connect(self._on_connection_changed)

    @property
    def current_state(self) -> ScenarioCompositeState:
        return self._current_state

    @Slot(object)
    def _on_tracker_updated(self, data: TrackerData):
        self._latest_tracker = data
        self._evaluate()

    @Slot(object)
    def _on_weather_updated(self, data: WeatherData):
        self._latest_weather = data
        self._evaluate()

    @Slot(str, str)
    def _on_connection_changed(self, state: str, detail: str):
        self._is_connected = (state in ("CONNECTED", "SIMULATING"))
        if state == "CONNECTED":
            self._demo_override = None
        self._evaluate()

    @property
    def is_demo_mode(self) -> bool:
        return self._demo_override is not None

    def set_demo_override(self, scenario: Optional[ScenarioType]):
        """Developer & demonstration override tool."""
        self._demo_override = scenario
        if scenario:
            app_logger.info(f"ScenarioEngine: Demo simulation override engaged -> {scenario.value}")
        else:
            app_logger.info("ScenarioEngine: Demo override disengaged, returning to live telemetry.")
        self._evaluate()
        return self._current_state

    def clear_demo_override(self):
        """Clear developer demo override and return to live evaluation."""
        return self.set_demo_override(None)

    def _evaluate(self):
        # Create baseline defaults if data has not yet arrived
        tracker = self._latest_tracker or TrackerData()
        weather = self._latest_weather or WeatherData()

        new_state = self.rules_engine.evaluate(
            tracker=tracker,
            weather=weather,
            is_connected=self._is_connected,
            demo_override=self._demo_override
        )

        # Emit if state transitioned or timestamp progressed
        self._current_state = new_state
        self.scenario_changed.emit(new_state)


# Global singleton
scenario_manager = ScenarioManager()
