"""Unit tests for Weather Modes, 11th Float Flood Detection, Conflict Resolution, and Admin Security."""

import os
import unittest
from datetime import datetime
from PySide6.QtWidgets import QApplication

# Ensure QApplication singleton exists
app = QApplication.instance()
if app is None:
    app = QApplication([])

from models.tracker_model import TrackerData
from models.weather_model import WeatherData
from communication.tcp_receiver import TcpPacketParser
from services.auth_service import auth_service, UserRole
from services.weather_mode_service import weather_mode_service
from ui.pages.admin_console_page import AdminConsolePage
from ui.pages.tracker_page import TrackerPage
from ui.dialogs.weather_mode_config_dialog import WeatherModeConfigDialog
from core.signals import signals


class TestWeatherModesAndAdminSecurity(unittest.TestCase):

    def setUp(self):
        auth_service.logout()
        weather_mode_service._last_trigger_times.clear()
        weather_mode_service._current_tiers.clear()
        weather_mode_service._in_weather_defense = False
        weather_mode_service._normal_since_ts = None
        weather_mode_service._active_modes.clear()
        weather_mode_service._latest_tracker_data = None
        weather_mode_service._latest_weather_data = None
        self.dispatched_cmds = []
        signals.tracker_command_sent.connect(self._record_cmd)

    def tearDown(self):
        try:
            signals.tracker_command_sent.disconnect(self._record_cmd)
        except Exception:
            pass
        auth_service.logout()

    def _record_cmd(self, cmd: str, val: float):
        self.dispatched_cmds.append(cmd)

    # -------------------------------------------------------------------------
    # 1. Hardware DATA- Frame 11th Float Parsing & Flood Detection
    # -------------------------------------------------------------------------
    def test_tcp_receiver_parses_11th_float_flood_probe(self):
        # 11 fields: float at index 10 is 1.0 (Flood detected)
        raw_frame = b"DATA-04/01/2026 14:30:00,10.0,15.0,85,12600,250,100,85,150,18500,1.0\r\n"
        tracker, err = TcpPacketParser.parse_frame(raw_frame)
        self.assertIsNone(err)
        self.assertIsNotNone(tracker)
        self.assertEqual(tracker.aux_float, 1.0)
        self.assertTrue(tracker.is_flood_detected)

        # Normal frame with 0.0 (No flood)
        raw_frame_normal = b"DATA-04/01/2026 14:30:00,10.0,15.0,85,12600,250,100,85,150,18500,0.0\r\n"
        tracker_normal, _ = TcpPacketParser.parse_frame(raw_frame_normal)
        self.assertEqual(tracker_normal.aux_float, 0.0)
        self.assertFalse(tracker_normal.is_flood_detected)

    # -------------------------------------------------------------------------
    # 2. Automated Flood Trigger & Notification Signal
    # -------------------------------------------------------------------------
    def test_flood_probe_trigger_and_signal(self):
        flood_msgs = []
        mode_triggers = []

        weather_mode_service.flood_detected.connect(lambda msg: flood_msgs.append(msg))
        weather_mode_service.mode_triggered.connect(lambda mode, tx, env: mode_triggers.append((mode, tx, env)))

        # Simulate incoming tracker data with flood probe active
        data = TrackerData(
            current_angle=0.0,
            target_angle=0.0,
            aux_float=1.0,
        )
        self.assertTrue(data.is_flood_detected)

        weather_mode_service._on_tracker_data(data)

        # Verify flood was detected and signal emitted
        self.assertGreaterEqual(len(flood_msgs), 1)
        self.assertIn("Physical flood water sensor", flood_msgs[0])

        # Verify FLOOD mode triggered
        self.assertGreaterEqual(len(mode_triggers), 1)
        self.assertEqual(mode_triggers[0][0], "FLOOD")
        self.assertEqual(mode_triggers[0][1], "SETANG-95")

        # Verify TX command was dispatched to hardware
        self.assertIn("SETANG-95", self.dispatched_cmds)

    # -------------------------------------------------------------------------
    # 3. Meteorological Threshold Evaluation (3 Tiers per Mode)
    # -------------------------------------------------------------------------
    def test_wind_three_threshold_tiers(self):
        mode_triggers = []
        weather_mode_service.mode_triggered.connect(lambda mode, tx, env: mode_triggers.append((mode, tx, env)))

        # Sub-threshold wind (20 km/h) -> No trigger
        wx_low = WeatherData(wind_speed=20.0, temperature=28.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_low)
        self.assertEqual(len(mode_triggers), 0)

        # Level 1 Hit (40 km/h >= 35 km/h) -> Transmits Level 1 TX (SETANG-65)
        wx_l1 = WeatherData(wind_speed=40.0, temperature=28.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l1)
        self.assertGreaterEqual(len(mode_triggers), 1)
        self.assertEqual(mode_triggers[-1][0], "WIND")
        self.assertEqual(mode_triggers[-1][1], "SETANG-65")
        self.assertEqual(mode_triggers[-1][2], "HIGH_WIND")
        self.assertIn("SETANG-65", self.dispatched_cmds)

        # Level 2 Hit (60 km/h >= 55 km/h) -> Transmits Level 2 TX (SETANG-80)
        wx_l2 = WeatherData(wind_speed=60.0, temperature=28.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l2)
        self.assertGreaterEqual(len(mode_triggers), 2)
        self.assertEqual(mode_triggers[-1][0], "WIND")
        self.assertEqual(mode_triggers[-1][1], "SETANG-80")
        self.assertEqual(mode_triggers[-1][2], "EXTREME_WIND")
        self.assertIn("SETANG-80", self.dispatched_cmds)

        # Level 3 Hit (80 km/h >= 75 km/h) -> Transmits Level 3 TX (SETANG-95)
        wx_l3 = WeatherData(wind_speed=80.0, temperature=28.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l3)
        self.assertGreaterEqual(len(mode_triggers), 3)
        self.assertEqual(mode_triggers[-1][0], "WIND")
        self.assertEqual(mode_triggers[-1][1], "SETANG-95")
        self.assertEqual(mode_triggers[-1][2], "CYCLONE")
        self.assertIn("SETANG-95", self.dispatched_cmds)

    def test_rain_three_threshold_tiers(self):
        mode_triggers = []
        weather_mode_service.mode_triggered.connect(lambda mode, tx, env: mode_triggers.append((mode, tx, env)))

        # Level 1 Hit (8 mm/h >= 5 mm/h) -> Transmits Level 1 TX (SETANG-110)
        wx_l1 = WeatherData(wind_speed=10.0, temperature=24.0, rain_rate=8.0)
        weather_mode_service._on_weather_data(wx_l1)
        self.assertGreaterEqual(len(mode_triggers), 1)
        self.assertEqual(mode_triggers[-1][0], "RAIN")
        self.assertEqual(mode_triggers[-1][1], "SETANG-110")
        self.assertEqual(mode_triggers[-1][2], "RAINY")
        self.assertIn("SETANG-110", self.dispatched_cmds)

        # Level 2 Hit (25 mm/h >= 20 mm/h) -> Transmits Level 2 TX (SETANG-125)
        wx_l2 = WeatherData(wind_speed=10.0, temperature=24.0, rain_rate=25.0)
        weather_mode_service._on_weather_data(wx_l2)
        self.assertGreaterEqual(len(mode_triggers), 2)
        self.assertEqual(mode_triggers[-1][0], "RAIN")
        self.assertEqual(mode_triggers[-1][1], "SETANG-125")
        self.assertEqual(mode_triggers[-1][2], "HEAVY_RAIN")
        self.assertIn("SETANG-125", self.dispatched_cmds)

        # Level 3 Hit (50 mm/h >= 45 mm/h) -> Transmits Level 3 TX (SETANG-140)
        wx_l3 = WeatherData(wind_speed=10.0, temperature=24.0, rain_rate=50.0)
        weather_mode_service._on_weather_data(wx_l3)
        self.assertGreaterEqual(len(mode_triggers), 3)
        self.assertEqual(mode_triggers[-1][0], "RAIN")
        self.assertEqual(mode_triggers[-1][1], "SETANG-140")
        self.assertEqual(mode_triggers[-1][2], "HEAVY_RAIN")
        self.assertIn("SETANG-140", self.dispatched_cmds)

    def test_snow_three_threshold_tiers(self):
        mode_triggers = []
        weather_mode_service.mode_triggered.connect(lambda mode, tx, env: mode_triggers.append((mode, tx, env)))

        # Level 1 Hit (2.0°C <= 3.0°C) -> Transmits Level 1 TX (SETANG-115)
        wx_l1 = WeatherData(wind_speed=10.0, temperature=2.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l1)
        self.assertGreaterEqual(len(mode_triggers), 1)
        self.assertEqual(mode_triggers[-1][0], "SNOW")
        self.assertEqual(mode_triggers[-1][1], "SETANG-115")
        self.assertIn("SETANG-115", self.dispatched_cmds)

        # Level 2 Hit (-1.0°C <= 0.0°C) -> Transmits Level 2 TX (SETANG-135)
        wx_l2 = WeatherData(wind_speed=10.0, temperature=-1.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l2)
        self.assertGreaterEqual(len(mode_triggers), 2)
        self.assertEqual(mode_triggers[-1][0], "SNOW")
        self.assertEqual(mode_triggers[-1][1], "SETANG-135")
        self.assertIn("SETANG-135", self.dispatched_cmds)

        # Level 3 Hit (-8.0°C <= -5.0°C) -> Transmits Level 3 TX (SETANG-150)
        wx_l3 = WeatherData(wind_speed=10.0, temperature=-8.0, rain_rate=0.0)
        weather_mode_service._on_weather_data(wx_l3)
        self.assertGreaterEqual(len(mode_triggers), 3)
        self.assertEqual(mode_triggers[-1][0], "SNOW")
        self.assertEqual(mode_triggers[-1][1], "SETANG-150")
        self.assertIn("SETANG-150", self.dispatched_cmds)

    # -------------------------------------------------------------------------
    # 4. Multi-Threshold Collision Matrix (Simultaneous Triggers)
    # -------------------------------------------------------------------------
    def test_multi_threshold_collision_resolution(self):
        collisions = []
        weather_mode_service.collision_resolved.connect(lambda pair, tx: collisions.append((pair, tx)))

        # Set specific collision pair override: WIND+RAIN -> SETANG-95
        weather_mode_service.set_collision_pair_tx("WIND+RAIN", "SETANG-95")

        # Simultaneously trigger WIND (60 km/h) and RAIN (35 mm/h)
        wx_collision = WeatherData(wind_speed=60.0, rain_rate=35.0, temperature=22.0)
        weather_mode_service._on_weather_data(wx_collision)

        self.assertGreaterEqual(len(collisions), 1)
        self.assertEqual(collisions[0][0], "WIND+RAIN")
        self.assertEqual(collisions[0][1], "SETANG-95")
        self.assertIn("SETANG-95", self.dispatched_cmds)

    # -------------------------------------------------------------------------
    # 5. Role-Based Access Control: View-Only vs Admin Mode
    # -------------------------------------------------------------------------
    def test_role_based_access_control(self):
        # Default state: NORMAL_USER (View-Only)
        self.assertFalse(auth_service.is_admin())
        self.assertFalse(auth_service.can_control_actuator())
        self.assertFalse(auth_service.can_modify_weather_modes())
        self.assertFalse(auth_service.can_access_admin_panel())

        # Authenticate with admin password
        login_ok = auth_service.login("Universal123")
        self.assertTrue(login_ok)
        self.assertTrue(auth_service.is_admin())
        self.assertTrue(auth_service.can_control_actuator())
        self.assertTrue(auth_service.can_modify_weather_modes())
        self.assertTrue(auth_service.can_access_admin_panel())

        # Logout
        auth_service.logout()
        self.assertFalse(auth_service.is_admin())

    def test_admin_console_page_gatekeeper(self):
        admin_page = AdminConsolePage()
        app.processEvents()

        # When logged out, gatekeeper view is active
        self.assertEqual(admin_page.root_layout.currentWidget(), admin_page.gatekeeper_view)

        # Login as Admin
        auth_service.login("admin")
        app.processEvents()

        # Unlocked view is active
        self.assertEqual(admin_page.root_layout.currentWidget(), admin_page.unlocked_view)

        # Logout reverts to gatekeeper
        auth_service.logout()
        app.processEvents()
        self.assertEqual(admin_page.root_layout.currentWidget(), admin_page.gatekeeper_view)

    def test_tracker_page_controls_locked_for_non_admin(self):
        tracker_page = TrackerPage()
        app.processEvents()

        # In View-Only mode, actuator controls must be disabled
        self.assertFalse(auth_service.is_admin())
        self.assertFalse(tracker_page.target_slider.isEnabled())
        self.assertFalse(tracker_page.target_spin.isEnabled())
        self.assertFalse(tracker_page.set_tgt_btn.isEnabled())
        self.assertFalse(tracker_page.btn_track.isEnabled())
        self.assertFalse(tracker_page.btn_test.isEnabled())
        self.assertFalse(tracker_page.btn_east.isEnabled())
        self.assertFalse(tracker_page.btn_flat.isEnabled())
        self.assertFalse(tracker_page.btn_west.isEnabled())
        self.assertIn("VIEW-ONLY", tracker_page.auth_title.text().upper())

        # Authenticate as Admin
        auth_service.login("Universal123")
        app.processEvents()

        # All controls are enabled
        self.assertTrue(auth_service.is_admin())
        self.assertTrue(tracker_page.target_slider.isEnabled())
        self.assertTrue(tracker_page.target_spin.isEnabled())
        self.assertTrue(tracker_page.set_tgt_btn.isEnabled())
        self.assertTrue(tracker_page.btn_track.isEnabled())
        self.assertTrue(tracker_page.btn_test.isEnabled())
        self.assertTrue(tracker_page.btn_east.isEnabled())
        self.assertTrue(tracker_page.btn_flat.isEnabled())
        self.assertTrue(tracker_page.btn_west.isEnabled())
        self.assertIn("ADMIN MODE", tracker_page.auth_title.text().upper())

    # -------------------------------------------------------------------------
    # 6. General Modes & Position Modes Dispatched Commands
    # -------------------------------------------------------------------------
    def test_general_and_position_modes_dispatch(self):
        # General Modes
        weather_mode_service.send_tx_command("LP-0,1")
        self.assertIn("LP-0,1", self.dispatched_cmds)

        weather_mode_service.send_tx_command("LP-1,0")
        self.assertIn("LP-1,0", self.dispatched_cmds)

        # Position Modes
        pos = weather_mode_service.get_position_modes()
        weather_mode_service.send_tx_command(pos["east_tx"])
        weather_mode_service.send_tx_command(pos["flat_tx"])
        weather_mode_service.send_tx_command(pos["west_tx"])

        self.assertIn("SETANG-50", self.dispatched_cmds)
        self.assertIn("SETANG-95", self.dispatched_cmds)
        self.assertIn("SETANG-140", self.dispatched_cmds)

    # -------------------------------------------------------------------------
    # 7. Weather Mode Dialog UI: 3 Tiers for WIND/RAIN/SNOW & Single for FLOOD
    # -------------------------------------------------------------------------
    def test_weather_mode_dialog_ui_three_tiers_and_rbac(self):
        # 1. WIND Dialog has 3 tiers
        dlg_wind = WeatherModeConfigDialog("WIND")
        app.processEvents()
        self.assertEqual(len(dlg_wind.tier_widgets), 3)
        self.assertFalse(dlg_wind.save_btn.isEnabled())  # View-only by default

        # 2. RAIN Dialog has 3 tiers with rate and daily accumulation
        dlg_rain = WeatherModeConfigDialog("RAIN")
        app.processEvents()
        self.assertEqual(len(dlg_rain.tier_widgets), 3)
        self.assertIsNotNone(dlg_rain.tier_widgets[0]["spin_daily"])

        # 3. SNOW Dialog has 3 tiers
        dlg_snow = WeatherModeConfigDialog("SNOW")
        app.processEvents()
        self.assertEqual(len(dlg_snow.tier_widgets), 3)

        # 4. FLOOD Dialog has single hardware probe (Probe Active = 1.0)
        dlg_flood = WeatherModeConfigDialog("FLOOD")
        app.processEvents()
        self.assertEqual(len(dlg_flood.tier_widgets), 0)
        self.assertEqual(dlg_flood.spin_thresh.value(), 1.0)

        # 5. Role Unlock: Admin enables all inputs (degree spinboxes, thresholds, recovery minutes)
        auth_service.login("Universal123")
        app.processEvents()
        dlg_wind_admin = WeatherModeConfigDialog("WIND")
        app.processEvents()
        self.assertTrue(dlg_wind_admin.save_btn.isEnabled())
        self.assertTrue(dlg_wind_admin.start_btn.isEnabled())
        self.assertTrue(dlg_wind_admin.recovery_spin.isEnabled())
        self.assertTrue(dlg_wind_admin.tier_widgets[0]["angle_spin"].isEnabled())
        self.assertTrue(dlg_wind_admin.tier_widgets[0]["spin_thresh"].isEnabled())
        self.assertTrue(dlg_wind_admin.tier_widgets[1]["angle_spin"].isEnabled())
        self.assertTrue(dlg_wind_admin.tier_widgets[2]["angle_spin"].isEnabled())
        # Verify no raw TX command input field is exposed in dialog
        self.assertFalse(hasattr(dlg_wind_admin, "tx_input"))
        self.assertEqual(dlg_wind_admin.tier_widgets[0]["angle_spin"].value(), -30.0)
        self.assertEqual(dlg_wind_admin.tier_widgets[1]["angle_spin"].value(), -15.0)
        self.assertEqual(dlg_wind_admin.tier_widgets[2]["angle_spin"].value(), 0.0)

    # -------------------------------------------------------------------------
    # 8. Cleanup: Simulator Removal, Motor Schematic, Single Battery & Tracker UI
    # -------------------------------------------------------------------------
    def test_ui_cleanup_motor_battery_and_tracker_page(self):
        from ui.components.header import Header
        from ui.pages.overview_page import OverviewPage

        # 1. Header has no simulator button
        hdr = Header()
        self.assertFalse(hasattr(hdr, "sim_btn"))

        # 2. OverviewPage has no simulator button, one battery schematic, and Motor Schematic
        ov = OverviewPage()
        self.assertFalse(hasattr(ov, "btn_simulator"))
        self.assertFalse(hasattr(ov, "arc_battery"))
        self.assertTrue(hasattr(ov, "animated_battery"))
        self.assertIn("MOTOR SCHEMATIC", ov.motor_hdr.text().upper())

        # Sync exact DATA- frame values (rem_cap=1179, design_cap=1500) without fake recalc
        td = TrackerData(
            current_angle=12.5,
            target_angle=15.0,
            battery_voltage=14.25,
            battery_current=-0.35,
            battery_soc=78.0,
            design_capacity=1500.0,
            remaining_capacity_ah=1179.0,
            motor_current=0.23,
            motor_voltage=12.4,
        )
        ov.update_tracker_data(td)
        self.assertEqual(ov.animated_battery.remaining_capacity, 1179.0)
        self.assertEqual(ov.animated_battery.design_capacity, 1500.0)
        self.assertEqual(ov.animated_battery._format_capacity_str(), "1179 / 1500 mAh")
        self.assertEqual(ov.animated_motor.motor_current, 0.23)

        # 3. TrackerPage has no Manual Jog / Astronomical Presets / Actuator Motion State, and fixed footer
        tp = TrackerPage()
        self.assertFalse(hasattr(tp, "jog_box"))
        self.assertFalse(hasattr(tp, "preset_box"))
        self.assertFalse(hasattr(tp, "motor_state_lbl"))
        self.assertFalse(hasattr(tp, "foot_motor"))
        self.assertEqual(tp.footer_frame.objectName(), "footerFrame")
        tp.update_data(td)
        self.assertEqual(tp.foot_angle.text(), "+12.5°")
        self.assertEqual(tp.foot_tgt.text(), "+15.0°")
        self.assertEqual(tp.foot_err.text(), "2.50°")

    def test_no_automatic_wxdata_transmission_from_system(self):
        """Ensure system does NOT automatically transmit WXDATA- frames on weather updates."""
        from unittest.mock import patch
        from app.config import config
        from services.weather_service import weather_service
        from services.tracker_service import tracker_service

        self.assertFalse(config.weather_ethernet_auto_transfer)
        wx = WeatherData(temperature=19.9, wind_speed=0.0, wind_gust=0.3, wind_direction=45.0, rain_rate=0.0, pressure=1013.2, humidity=76.0)
        with patch.object(tracker_service, "send_weather_record") as mock_send:
            weather_service._on_weather_updated(wx)
            mock_send.assert_not_called()

    def test_degree_to_setang_and_recovery_to_track_mode(self):
        """Verify Degree -> SETANG mapping and Track Mode (LP-0,1) recovery after verified normal minutes."""
        import time as _time

        # 1. Verify degree <-> SETANG conversion
        self.assertEqual(weather_mode_service.degree_to_setang(-45.0), "SETANG-50")
        self.assertEqual(weather_mode_service.degree_to_setang(-30.0), "SETANG-65")
        self.assertEqual(weather_mode_service.degree_to_setang(0.0), "SETANG-95")
        self.assertEqual(weather_mode_service.degree_to_setang(30.0), "SETANG-125")
        self.assertEqual(weather_mode_service.degree_to_setang(45.0), "SETANG-140")
        self.assertEqual(weather_mode_service.setang_to_degree("SETANG-65"), -30.0)
        self.assertEqual(weather_mode_service.setang_to_degree("SETANG-95"), 0.0)

        # Configure 2.0 minute normal recovery verification window
        orig_min = weather_mode_service.get_recovery_verify_minutes()
        try:
            weather_mode_service.set_recovery_verify_minutes(2.0)

            # 2. Trigger threshold hit -> Must send SETANG TX and enter defense state
            wx_wind = WeatherData(wind_speed=40.0, temperature=26.0, rain_rate=0.0)
            weather_mode_service._on_weather_data(wx_wind)
            self.assertIn("SETANG-65", self.dispatched_cmds)
            self.assertTrue(weather_mode_service._in_weather_defense)
            self.assertIsNone(weather_mode_service._normal_since_ts)

            # 3. Sensor values return to normal -> Verification timer starts, LP-0,1 NOT sent yet!
            wx_normal = WeatherData(wind_speed=10.0, temperature=26.0, rain_rate=0.0)
            weather_mode_service._on_weather_data(wx_normal)
            self.assertTrue(weather_mode_service._in_weather_defense)
            self.assertIsNotNone(weather_mode_service._normal_since_ts)
            self.assertNotIn("LP-0,1", self.dispatched_cmds)

            # 4. If sensor spikes above threshold mid-verification -> Timer resets & LP-0,1 NOT sent
            weather_mode_service._normal_since_ts = _time.time() - 60.0  # 1 min elapsed out of 2
            weather_mode_service._on_weather_data(wx_wind)
            self.assertIsNone(weather_mode_service._normal_since_ts)
            self.assertNotIn("LP-0,1", self.dispatched_cmds)

            # 5. Back to normal again and verify full 2.0 minutes elapsed -> Sends LP-0,1 Track Mode!
            weather_mode_service._on_weather_data(wx_normal)
            self.assertIsNotNone(weather_mode_service._normal_since_ts)
            weather_mode_service._normal_since_ts = _time.time() - 125.0  # 2m05s >= 2.0 min
            restored_msgs = []
            weather_mode_service.track_mode_restored.connect(lambda m: restored_msgs.append(m))
            weather_mode_service._check_recovery_countdown()

            self.assertFalse(weather_mode_service._in_weather_defense)
            self.assertIsNone(weather_mode_service._normal_since_ts)
            self.assertIn("LP-0,1", self.dispatched_cmds)
            self.assertGreaterEqual(len(restored_msgs), 1)
        finally:
            weather_mode_service.set_recovery_verify_minutes(orig_min)


if __name__ == "__main__":
    unittest.main()
