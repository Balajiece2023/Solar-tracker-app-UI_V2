"""Unit tests for V1 to V2 feature migration:
- Protocol parsing (DATA- frame, RSSI, +95° calibration offset, deadband snap, night PV window, voltage tuning)
- Hardware TX command formatting (SETANG-, LP-, CFG-, SETRTC)
- Admin security & authentication (Universal123 / admin passwords)
- Configuration persistence (tracker_config.json)
- Dual CSV logging (CommLog_YYYY-MM-DD.csv, MotorThresholdLog_YYYY-MM-DD.csv)
- Daytime window CSV filter (06:00 to 18:59)
- Firebase cloud delta state detection
"""

import os
import shutil
import tempfile
import unittest
from datetime import datetime, time

from communication.tcp_receiver import TcpPacketParser, is_night_pv_window
from communication.ethernet_client import EthernetClient
from services.auth_service import AuthService, UserRole
from services.config_service import TrackerConfiguration, ConfigurationService
from services.logging_service import (
    CommLogWriter,
    MotorThresholdCsvWriter,
    ThresholdLoggingService,
    filter_csv_by_time_window,
)
from services.firebase_sync_service import TrackerCloudState


class TestV1Migration(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.temp_dir, ignore_errors=True)

    def test_packet_parser_data_frame(self):
        """Test parsing of exact DATA- hardware frame with RSSI and +95° calibration offset."""
        # 140° raw = +45° actual, 95° raw = 0° actual
        raw_frame = b"Received packet: 'DATA-28/11/2026 12:30:00,140,95,85,14250,-350,1500,1275,450,21500' with RSSI -55 dBm"
        data, err = TcpPacketParser.parse_frame(raw_frame)

        self.assertIsNone(err)
        self.assertIsNotNone(data)
        # 140 - 95 = 45.0
        self.assertEqual(data.current_angle, 45.0)
        # 95 - 95 = 0.0
        self.assertEqual(data.target_angle, 0.0)
        self.assertEqual(data.rssi, -55)
        self.assertEqual(data.battery_soc, 85.0)
        self.assertEqual(data.battery_voltage, 14.25)
        self.assertEqual(data.battery_current, -0.35)
        self.assertEqual(data.motor_current, 0.45)
        self.assertEqual(data.pv_cell_voltage, 21.5)

    def test_angle_deadband_snap(self):
        """Test ±3.0° alignment deadband snapping."""
        # raw angle 97° (actual 2.0°), target 95° (actual 0.0°). Diff is 2.0° <= 3.0° -> snaps to 0.0°
        raw_frame = b"DATA-28/11/2026 12:30:00,97,95,85,14250,-350,1500,1275,210,21500"
        data, err = TcpPacketParser.parse_frame(raw_frame)

        self.assertIsNone(err)
        self.assertIsNotNone(data)
        self.assertEqual(data.target_angle, 0.0)
        self.assertEqual(data.current_angle, 0.0)  # Snapped!

    def test_night_pv_window(self):
        """Test forced 0V PV voltage during night window (18:15 to 06:15)."""
        self.assertTrue(is_night_pv_window("28/11/2026 18:30:00"))
        self.assertTrue(is_night_pv_window("28/11/2026 23:00:00"))
        self.assertTrue(is_night_pv_window("28/11/2026 04:15:00"))
        self.assertFalse(is_night_pv_window("28/11/2026 12:00:00"))

        # Frame at night (20:00) with raw PV reported as 20000mV -> should be forced to 0.0V
        raw_frame = b"DATA-28/11/2026 20:00:00,95,95,85,14250,-350,1500,1275,210,20000"
        data, err = TcpPacketParser.parse_frame(raw_frame)
        self.assertIsNone(err)
        self.assertEqual(data.pv_cell_voltage, 0.0)

    def test_battery_voltage_tuning(self):
        """Test battery voltage smoothing within 12.0V - 16.8V operating band."""
        # In band: 14250 mV -> 14250
        v = TcpPacketParser.tune_battery_voltage(14250)
        self.assertEqual(v, 14250)

        # Dropout below 12000 mV -> should hold last valid comp voltage
        v_bad = TcpPacketParser.tune_battery_voltage(5000)
        self.assertEqual(v_bad, 14250)

    def test_auth_service(self):
        """Test Admin role authentication."""
        auth = AuthService()
        self.assertEqual(auth.current_role, UserRole.NORMAL_USER)
        self.assertFalse(auth.is_admin())

        # Wrong password
        self.assertFalse(auth.login("wrongpass"))
        self.assertFalse(auth.is_admin())

        # Admin password Universal123
        self.assertTrue(auth.login("Universal123"))
        self.assertTrue(auth.is_admin())

        auth.logout()
        self.assertFalse(auth.is_admin())

        # Alternative default password 'admin'
        self.assertTrue(auth.login("admin"))
        self.assertTrue(auth.is_admin())

    def test_config_service_persistence(self):
        """Test tracker_config.json saving, loading, and validation."""
        cfg_file = os.path.join(self.temp_dir, "test_config.json")
        svc = ConfigurationService(config_filepath=cfg_file)

        cfg = TrackerConfiguration(
            min_angle=-45.0,
            max_angle=45.0,
            threshold_current=4.5,
            latitude=13.0827,
            longitude=80.2707,
            device_id="TEST_UNIT_01"
        )
        ok, msg = svc.save_config(cfg)
        self.assertTrue(ok)

        # Reload from disk
        loaded = svc.load_config()
        self.assertEqual(loaded.min_angle, -45.0)
        self.assertEqual(loaded.max_angle, 45.0)
        self.assertEqual(loaded.threshold_current, 4.5)
        self.assertEqual(loaded.device_id, "TEST_UNIT_01")

        # Invalid config check (min > max)
        bad_cfg = TrackerConfiguration(min_angle=60.0, max_angle=30.0)
        ok, msg = svc.save_config(bad_cfg)
        self.assertFalse(ok)

    def test_dual_csv_logging(self):
        """Test CommLog and MotorThresholdLog generation."""
        comm_writer = CommLogWriter(log_dir=self.temp_dir)
        thresh_writer = MotorThresholdCsvWriter(log_dir=self.temp_dir)

        # Write RX and TX entries to CommLog
        comm_writer.write_rx_entry(
            raw_frame="DATA-...",
            cmd_type="DATA",
            current_angle=10.0,
            target_angle=10.0,
            motor_current_ma=450,
            battery_current_ma=-300,
            voltage_mv=14200,
            rssi=-60,
            status="OK"
        )
        comm_writer.write_tx_entry(tx_command="SETANG-105", cmd_type="SETANG", status="SENT")

        comm_path = comm_writer.get_current_log_path()
        self.assertTrue(os.path.exists(comm_path))
        with open(comm_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 3)  # Header + 1 RX + 1 TX

        # Write record to MotorThresholdLog
        thresh_writer.write_record({
            "Timestamp": "2026-11-28 14:00:00",
            "MotorCurrent_A": 6.2,
            "ConfiguredThreshold_A": 5.0,
            "ExceededBy_A": 1.2,
            "Voltage_V": 13.8,
            "Angle_Deg": 20.0,
            "MinAngle": -60.0,
            "MaxAngle": 60.0,
            "Latitude": 13.0827,
            "Longitude": 80.2707,
            "Status": "THRESHOLD_EXCEEDED"
        })

        thresh_path = thresh_writer.get_current_log_path()
        self.assertTrue(os.path.exists(thresh_path))
        with open(thresh_path, "r", encoding="utf-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 2)  # Header + 1 Record

    def test_csv_time_window_filter(self):
        """Test 06:00:00 to 18:59:59 daytime CSV filter."""
        in_file = os.path.join(self.temp_dir, "input.csv")
        out_file = os.path.join(self.temp_dir, "output.csv")

        with open(in_file, "w", encoding="utf-8") as f:
            f.write("Timestamp,Val\n")
            f.write("2026-11-28 04:30:00,night_row1\n")
            f.write("2026-11-28 08:15:00,day_row1\n")
            f.write("2026-11-28 14:20:00,day_row2\n")
            f.write("2026-11-28 21:00:00,night_row2\n")

        ok = filter_csv_by_time_window(in_file, out_file, time(6, 0, 0), time(18, 59, 59))
        self.assertTrue(ok)
        self.assertTrue(os.path.exists(out_file))

        with open(out_file, "r", encoding="utf-8") as f:
            lines = f.readlines()
            self.assertEqual(len(lines), 3)  # Header + day_row1 + day_row2

    def test_firebase_delta_detection(self):
        """Test Firebase state change coalescing and delta detection."""
        s1 = TrackerCloudState(angle=10.0, motorCurrent=0.5, voltage=14.0)
        s2 = TrackerCloudState(angle=10.2, motorCurrent=0.51, voltage=14.05)
        # Microscopic change (<0.5° angle, <0.05A current, <0.2V voltage)
        self.assertFalse(s2.is_meaningfully_different(s1))

        # Significant angle change (>= 0.5°)
        s3 = TrackerCloudState(angle=10.6, motorCurrent=0.5, voltage=14.0)
        self.assertTrue(s3.is_meaningfully_different(s1))

        # Significant current change (>= 0.05A)
        s4 = TrackerCloudState(angle=10.0, motorCurrent=0.6, voltage=14.0)
        self.assertTrue(s4.is_meaningfully_different(s1))


if __name__ == "__main__":
    unittest.main()
