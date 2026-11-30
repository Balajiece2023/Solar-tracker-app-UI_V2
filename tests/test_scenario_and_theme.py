"""Unit and integration tests for Scenario Engine (18 scenarios) and Themes (5 themes)."""

import os
import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from scenario_engine.scenario_state import ScenarioType, AtmosphereStyle, ScenarioCompositeState
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_priority import resolve_primary_scenario
from ui.themes.theme_definition import ThemeId, THEMES
from ui.themes.theme_manager import theme_manager
from ui.customization.layout_manager import layout_manager
from ui.customization.widget_registry import DASHBOARD_WIDGET_CATALOG


class TestScenarioEngine(unittest.TestCase):
    def test_all_scenarios_defined(self):
        """Verify all 21 scenarios exist in ScenarioType."""
        self.assertEqual(len(ScenarioType), 21)
        expected_scenarios = [
            ScenarioType.NORMAL_SUNNY,
            ScenarioType.HIGH_WIND,
            ScenarioType.EXTREME_WIND,
            ScenarioType.RAINY,
            ScenarioType.HIGH_TEMP,
            ScenarioType.COLD,
            ScenarioType.HIGH_SOLAR,
            ScenarioType.LOW_SOLAR,
            ScenarioType.BATTERY_CHARGING,
            ScenarioType.BATTERY_DISCHARGING,
            ScenarioType.BATTERY_LOW,
            ScenarioType.BATTERY_CRITICAL,
            ScenarioType.TRACKER_MOVING,
            ScenarioType.TARGET_REACHED,
            ScenarioType.MOTOR_OVERCURRENT,
            ScenarioType.NIGHT,
            ScenarioType.COMM_FAILURE,
            ScenarioType.SENSOR_UNAVAILABLE,
            ScenarioType.FLOODING,
            ScenarioType.HEAVY_RAIN,
            ScenarioType.CYCLONE,
        ]
        for sc in expected_scenarios:
            self.assertIn(sc, ScenarioType)

    def test_scenario_priority_resolution(self):
        """Verify priority resolution selects critical alarms over benign states."""
        # Cyclone should beat everything
        active = {ScenarioType.NORMAL_SUNNY, ScenarioType.CYCLONE, ScenarioType.EXTREME_WIND}
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.CYCLONE)

        # Flooding beats battery critical
        active = {ScenarioType.BATTERY_CRITICAL, ScenarioType.FLOODING}
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.FLOODING)

        # Heavy rain beats normal rainy
        active = {ScenarioType.RAINY, ScenarioType.HEAVY_RAIN}
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.HEAVY_RAIN)

        # Critical battery should beat normal sunny
        active = {ScenarioType.NORMAL_SUNNY, ScenarioType.BATTERY_CRITICAL, ScenarioType.BATTERY_DISCHARGING}
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.BATTERY_CRITICAL)

        # Extreme wind should beat tracker moving
        active = {ScenarioType.TRACKER_MOVING, ScenarioType.EXTREME_WIND}
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.EXTREME_WIND)

        # Baseline fallback
        active = set()
        primary = resolve_primary_scenario(active)
        self.assertEqual(primary, ScenarioType.NORMAL_SUNNY)

    def test_scenario_demo_override(self):
        """Verify interactive scenario simulation works for all 18 scenarios."""
        for sc in ScenarioType:
            state = scenario_manager.set_demo_override(sc)
            self.assertTrue(scenario_manager.is_demo_mode)
            self.assertEqual(state.primary_scenario, sc)
            self.assertIsNotNone(state.atmosphere)
            self.assertTrue(len(state.headline) > 0)
            self.assertTrue(len(state.subtext) > 0)

        # Reset demo mode
        reset_state = scenario_manager.clear_demo_override()
        self.assertFalse(scenario_manager.is_demo_mode)
        self.assertIsNotNone(reset_state)


class TestThemes(unittest.TestCase):
    def test_all_5_themes_defined(self):
        """Verify all 5 user themes exist and have complete color tokens."""
        self.assertEqual(len(THEMES), 5)
        expected_themes = [
            ThemeId.SOLAR_HORIZON,
            ThemeId.CINEMATIC_NATURE,
            ThemeId.DARK_COMMAND,
            ThemeId.MINIMAL_ANALYTICS,
            ThemeId.AURORA_ENERGY,
        ]
        for tid in expected_themes:
            self.assertIn(tid, THEMES)
            theme = THEMES[tid]
            self.assertTrue(theme.bg_main.startswith("#"))
            self.assertTrue(theme.card_bg.startswith("#"))
            self.assertTrue(theme.primary_accent.startswith("#"))
            qss = theme.generate_qss()
            self.assertIn("QMainWindow", qss)
            self.assertIn("QFrame#cardFrame", qss)
            self.assertIn("QPushButton", qss)

    def test_theme_manager_switching(self):
        """Verify theme manager sets and persists current theme."""
        original_theme = theme_manager.current_theme.id
        try:
            for tid in ThemeId:
                theme_manager.set_theme(tid)
                self.assertEqual(theme_manager.current_theme.id, tid)
        finally:
            theme_manager.set_theme(original_theme)


class TestDashboardLayout(unittest.TestCase):
    def test_widget_catalog(self):
        """Verify standard widgets exist in the catalog."""
        self.assertIn("hero_tracker", DASHBOARD_WIDGET_CATALOG)
        self.assertIn("battery_storage", DASHBOARD_WIDGET_CATALOG)
        self.assertIn("motor_kinematics", DASHBOARD_WIDGET_CATALOG)
        self.assertIn("weather_overview", DASHBOARD_WIDGET_CATALOG)
        self.assertIn("kpi_grid", DASHBOARD_WIDGET_CATALOG)

    def test_layout_manager_persistence(self):
        """Verify custom layout can be loaded, modified, saved, and reset."""
        layout = layout_manager.get_layout()
        self.assertIsInstance(layout, list)
        self.assertTrue(len(layout) > 0)

        # Toggle first widget
        orig_enabled = layout[0].get("enabled", True)
        layout[0]["enabled"] = not orig_enabled
        layout_manager.save_layout(layout)

        reloaded = layout_manager.get_layout()
        self.assertEqual(reloaded[0]["enabled"], not orig_enabled)

        # Reset to defaults
        layout_manager.reset_to_default()
        reset_layout = layout_manager.get_layout()
        self.assertTrue(len(reset_layout) > 0)


class TestAutomotiveComponents(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from PySide6.QtWidgets import QApplication
        import sys
        if not QApplication.instance():
            cls.app = QApplication(sys.argv)
        else:
            cls.app = QApplication.instance()

    def test_real_solar_panel_tracker(self):
        from ui.components.real_solar_panel_tracker import RealSolarPanelTracker
        tracker = RealSolarPanelTracker()
        tracker.set_tracker_data(current_angle=25.5, target_angle=25.0, motor_state="SLEW_WEST", pv_power=850.0)
        self.assertEqual(tracker._current_angle, 25.5)
        self.assertEqual(tracker._target_angle, 25.0)
        self.assertEqual(tracker._pv_power, 850.0)

    def test_automotive_arc_gauge(self):
        from ui.components.automotive_arc_gauge import AutomotiveArcGauge
        gauge = AutomotiveArcGauge(title="BATTERY", min_val=0, max_val=100, initial_val=75.0, unit="%")
        gauge.set_value(88.0, sub_title="est of 100%")
        self.assertEqual(gauge.current_val, 88.0)
        self.assertEqual(gauge.sub_title_text, "est of 100%")

    def test_overview_page_reordering(self):
        from ui.pages.overview_page import OverviewPage
        page = OverviewPage()
        self.assertIn("hero_tracker", page._modules)
        self.assertIn("battery_storage", page._modules)
        self.assertIn("kpi_grid", page._modules)

        # Reorder layout and verify
        items = list(layout_manager.get_layout())
        if len(items) > 1:
            items[0], items[1] = items[1], items[0]
            items[0]["order"] = 0
            items[1]["order"] = 1
            layout_manager.save_layout(items)
            self.assertEqual(page.content_layout.itemAt(1).widget(), page._modules[items[0]["id"]])


if __name__ == "__main__":
    unittest.main()
