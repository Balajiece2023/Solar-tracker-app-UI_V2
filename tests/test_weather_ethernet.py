"""Unit tests for Weather Station Record Ethernet Transmission and Reception."""

import unittest
import json
from datetime import datetime
from models.weather_model import WeatherData
from communication.tcp_receiver import TcpPacketParser
from communication.ethernet_client import EthernetClient
from communication.simulated_provider import SimulatedProvider
from services.weather_service import weather_service
from services.tracker_service import tracker_service
from core.signals import signals


class TestWeatherEthernetTransfer(unittest.TestCase):
    def setUp(self):
        self.sample_weather = WeatherData(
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
            timestamp=datetime(2026, 11, 29, 10, 30, 0),
        )

    def test_format_weather_frame_wxdata(self):
        """Verify WXDATA key-value hardware frame formatting."""
        frame = EthernetClient.format_weather_frame(self.sample_weather, "WXDATA")
        self.assertTrue(frame.startswith("WXDATA-"))
        self.assertIn("TEMP:31.2", frame)
        self.assertIn("WIND:12.5", frame)
        self.assertIn("DIR:135", frame)
        self.assertIn("RAIN:0.0", frame)
        self.assertIn("PRESS:1012.8", frame)
        self.assertIn("HUM:68", frame)
        self.assertIn("SOLAR:785.0", frame)
        self.assertIn("UV:6.4", frame)

    def test_format_weather_frame_json(self):
        """Verify JSON IoT telemetry frame formatting."""
        frame = EthernetClient.format_weather_frame(self.sample_weather, "JSON")
        d = json.loads(frame)
        self.assertEqual(d["type"], "WEATHER_RECORD")
        self.assertAlmostEqual(d["temperature"], 31.2)
        self.assertAlmostEqual(d["wind_speed"], 12.5)
        self.assertAlmostEqual(d["pressure"], 1012.8)
        self.assertAlmostEqual(d["humidity"], 68.0)
        self.assertAlmostEqual(d["solar_radiation"], 785.0)

    def test_format_weather_frame_csv(self):
        """Verify compact CSV microcontroller frame formatting."""
        frame = EthernetClient.format_weather_frame(self.sample_weather, "CSV")
        self.assertTrue(frame.startswith("WX-"))
        parts = frame[3:].split(",")
        self.assertEqual(len(parts), 8)
        self.assertEqual(float(parts[0]), 31.2)
        self.assertEqual(float(parts[1]), 12.5)
        self.assertEqual(float(parts[2]), 135.0)

    def test_parse_incoming_wxdata_frame(self):
        """Verify parsing of incoming raw WXDATA- bytes."""
        raw = b"WXDATA-TEMP:28.4,WIND:9.2,GUST:14.0,DIR:90,RAIN:1.5,PRESS:1015.0,HUM:75,SOLAR:650.0,UV:5.2\r\n"
        wx, err = TcpPacketParser.parse_weather_frame(raw)
        self.assertIsNone(err)
        self.assertIsNotNone(wx)
        self.assertAlmostEqual(wx.temperature, 28.4)
        self.assertAlmostEqual(wx.wind_speed, 9.2)
        self.assertAlmostEqual(wx.wind_direction, 90.0)
        self.assertAlmostEqual(wx.rain_rate, 1.5)
        self.assertAlmostEqual(wx.pressure, 1015.0)
        self.assertAlmostEqual(wx.humidity, 75.0)
        self.assertAlmostEqual(wx.solar_radiation, 650.0)
        self.assertAlmostEqual(wx.uv_index, 5.2)

    def test_parse_incoming_json_weather_frame(self):
        """Verify parsing of incoming JSON weather stream."""
        data_dict = {
            "type": "WEATHER_RECORD",
            "temperature": 29.8,
            "wind_speed": 14.1,
            "wind_direction": 180.0,
            "rain_rate": 0.0,
            "pressure": 1010.5,
            "humidity": 62.0,
            "solar_radiation": 820.0,
            "uv_index": 7.1,
            "condition": "Sunny",
        }
        raw = json.dumps(data_dict).encode("utf-8")
        wx, err = TcpPacketParser.parse_weather_frame(raw)
        self.assertIsNone(err)
        self.assertIsNotNone(wx)
        self.assertAlmostEqual(wx.temperature, 29.8)
        self.assertAlmostEqual(wx.wind_speed, 14.1)
        self.assertAlmostEqual(wx.pressure, 1010.5)

    def test_parse_incoming_csv_weather_frame(self):
        """Verify parsing of incoming compact WX- CSV stream."""
        raw = b"WX-33.5,16.0,225.0,0.0,1008.2,55.0,910.0,8.5\r\n"
        wx, err = TcpPacketParser.parse_weather_frame(raw)
        self.assertIsNone(err)
        self.assertIsNotNone(wx)
        self.assertAlmostEqual(wx.temperature, 33.5)
        self.assertAlmostEqual(wx.wind_speed, 16.0)
        self.assertAlmostEqual(wx.wind_direction, 225.0)

    def test_simulated_provider_weather_transfer(self):
        """Verify simulated provider accepts weather record transfer."""
        sim = SimulatedProvider()
        result = sim.send_weather_record(self.sample_weather, "WXDATA")
        self.assertTrue(result)
        result_json = sim.send_weather_record(self.sample_weather, "JSON")
        self.assertTrue(result_json)
        result_csv = sim.send_weather_record(self.sample_weather, "CSV")
        self.assertTrue(result_csv)

    def test_ethernet_client_signal_emission(self):
        """Verify signals are emitted during weather record transfer."""
        client = EthernetClient(ip="127.0.0.1", port=9999)
        emitted = []

        def on_transferred(success, payload):
            emitted.append((success, payload))

        signals.weather_ethernet_transferred.connect(on_transferred)
        # Not connected, should emit success=False with helpful error
        result = client.send_weather_record(self.sample_weather, "WXDATA")
        self.assertFalse(result)
        self.assertTrue(len(emitted) > 0)
        self.assertFalse(emitted[-1][0])
        signals.weather_ethernet_transferred.disconnect(on_transferred)

    def test_weather_service_transfer_now(self):
        """Verify WeatherService coordinates transfer through TrackerService."""
        sent = weather_service.transfer_now(format_type="WXDATA")
        # In default simulation mode, TrackerService has SimulatedProvider which succeeds
        self.assertTrue(sent)


if __name__ == "__main__":
    unittest.main()
