"""Unit and integration tests for SolarTracker core simulation and components."""

import unittest
from datetime import datetime
from communication.simulated_provider import SimulatedProvider
from communication.tcp_receiver import TcpPacketParser
from database.database import db_manager
from database.repositories.tracker_repository import tracker_repo
from database.repositories.weather_repository import weather_repo
from services.alarm_service import alarm_service
from models.tracker_model import TrackerData
from models.weather_model import WeatherData


class TestSolarTracker(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        db_manager.init_db()

    def test_simulation_engine_ticks(self):
        sim = SimulatedProvider()
        sim.connect()
        data1 = sim.tick()
        self.assertIsInstance(data1, TrackerData)
        self.assertTrue(-65.0 <= data1.current_angle <= 65.0)
        self.assertTrue(10.0 <= data1.battery_voltage <= 15.0)
        self.assertTrue(0.0 <= data1.battery_soc <= 100.0)
        self.assertTrue(data1.is_simulated)

        # Test command handling
        sim.send_command("set_target_angle", 35.0)
        data2 = sim.tick()
        self.assertEqual(data2.target_angle, 35.0)
        sim.disconnect()

    def test_tcp_packet_parser_json(self):
        json_frame = (
            b'{"cur_ang": 14.5, "tgt_ang": 15.0, "bat_v": 12.8, "bat_i": 3.2, '
            b'"pv_v": 39.5, "mot_i": 0.05, "des_cap": 100.0, "bat_soc": 88.0}\n'
        )
        data, err = TcpPacketParser.parse_frame(json_frame)
        self.assertIsNone(err)
        self.assertIsNotNone(data)
        self.assertEqual(data.current_angle, 14.5)
        self.assertEqual(data.target_angle, 15.0)
        self.assertEqual(data.battery_voltage, 12.8)
        self.assertEqual(data.battery_soc, 88.0)
        self.assertFalse(data.is_simulated)

    def test_tcp_packet_parser_csv(self):
        csv_frame = b"12.0,15.0,12.7,2.5,38.0,0.1,100.0,85.0\n"
        data, err = TcpPacketParser.parse_frame(csv_frame)
        self.assertIsNone(err)
        self.assertIsNotNone(data)
        self.assertEqual(data.current_angle, 12.0)
        self.assertEqual(data.target_angle, 15.0)

    def test_database_persistence_and_query(self):
        sim = SimulatedProvider()
        sim.connect()
        data = sim.tick()
        rec_id = tracker_repo.add_reading(data)
        self.assertIsNotNone(rec_id)

        df = tracker_repo.get_history(hours=1.0)
        self.assertFalse(df.empty)
        self.assertIn("battery_voltage", df.columns)
        self.assertIn("current_angle", df.columns)

    def test_alarm_service_evaluation(self):
        from app.config import config
        # Trigger Low Battery Alarm (below configured min voltage and SOC)
        crit_data = TrackerData(
            current_angle=0.0,
            target_angle=0.0,
            battery_voltage=round(config.alarm_battery_voltage_min - 0.7, 2),
            battery_current=-2.0,
            pv_cell_voltage=0.0,
            motor_current=0.05,
            design_capacity=100.0,
            battery_soc=max(1.0, config.alarm_battery_soc_min - 5.0),
        )
        alarm_service.check_tracker_alarms(crit_data)
        self.assertIn("ALM_BAT_VOLT_LOW", alarm_service.active_alarms)
        self.assertIn("ALM_BAT_SOC_LOW", alarm_service.active_alarms)

        # Clear alarm on normal reading
        normal_data = TrackerData(
            current_angle=0.0,
            target_angle=0.0,
            battery_voltage=12.6,
            battery_current=2.0,
            pv_cell_voltage=38.0,
            motor_current=0.05,
            design_capacity=100.0,
            battery_soc=85.0,
        )
        alarm_service.check_tracker_alarms(normal_data)
        self.assertNotIn("ALM_BAT_VOLT_LOW", alarm_service.active_alarms)
        self.assertNotIn("ALM_BAT_SOC_LOW", alarm_service.active_alarms)


if __name__ == "__main__":
    unittest.main()
