"""Unit tests for Ethernet TCP TX/RX packet stream logging, command comments, and mode switching."""

import unittest
import socket
import threading
import time
from datetime import datetime
from PySide6.QtWidgets import QApplication

# Ensure QApplication exists for signal and widget testing
app = QApplication.instance()
if not app:
    app = QApplication([])

from core.signals import signals
from app.config import config
from communication.ethernet_client import EthernetClient
from communication.tcp_receiver import TcpPacketParser
from services.tracker_service import tracker_service
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioType
from ui.pages.communication_page import CommunicationPage


class TestEthernetStreamLogging(unittest.TestCase):

    def setUp(self):
        self.logged_frames = []
        def on_comm_log(direction, frame, comment):
            self.logged_frames.append((direction, frame, comment))

        signals.comm_frame_logged.connect(on_comm_log)
        self.log_slot = on_comm_log

    def tearDown(self):
        try:
            signals.comm_frame_logged.disconnect(self.log_slot)
        except Exception:
            pass

    def test_tx_command_descriptions(self):
        """Test that hardware command frames are given rich descriptive comments."""
        desc1 = EthernetClient.describe_command("SETANG-95")
        self.assertIn("0.0°", desc1)
        self.assertIn("raw offset: 95", desc1)

        desc2 = EthernetClient.describe_command("SETANG-50")
        self.assertIn("-45.0°", desc2)

        desc3 = EthernetClient.describe_command("LP-0,TR-1")
        self.assertIn("Auto-Tracking Active", desc3)

        desc4 = EthernetClient.describe_command("LP-0,TR-0")
        self.assertIn("Tracking Standby", desc4)

        desc5 = EthernetClient.describe_command("SETRTC 26,11,29,21,45,00")
        self.assertIn("RTC Clock Synchronization", desc5)

        desc6 = EthernetClient.describe_command("CFG-35,155,13.0827,80.2707")
        self.assertIn("Limits", desc6)

    def test_rx_telemetry_frame_decoding_and_comment(self):
        """Test decoding and comment generation for the exact hardware packet from user's screenshot."""
        frame_bytes = b"DATA-04/01/2000 21:56:43,95,95,78,4082,-43,1500,1179,2528,210\n"
        tracker, err = TcpPacketParser.parse_frame(frame_bytes)

        self.assertIsNotNone(tracker)
        self.assertIsNone(err)
        self.assertEqual(tracker.current_angle, 0.0)
        self.assertEqual(tracker.target_angle, 0.0)
        self.assertEqual(tracker.battery_soc, 78.0)
        self.assertFalse(tracker.is_simulated)
        self.assertEqual(tracker.source_name, "Ethernet Hardware TCP/IP")

    def test_mock_ethernet_server_bidirectional_exchange(self):
        """Test mock Ethernet server receiving TX command and transmitting RX telemetry frame."""
        server_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        server_sock.bind(("127.0.0.1", 0))
        server_sock.listen(1)
        port = server_sock.getsockname()[1]

        received_by_server = []

        def server_worker():
            try:
                conn, _ = server_sock.accept()
                # Read command sent by client
                data = conn.recv(1024)
                if data:
                    received_by_server.append(data.decode("utf-8").strip())
                # Send back a real hardware DATA- packet
                reply = b"DATA-04/01/2000 21:56:43,95,95,78,4082,-43,1500,1179,2528,210\n"
                conn.sendall(reply)
                time.sleep(0.5)
                conn.close()
            except Exception:
                pass
            finally:
                server_sock.close()

        th = threading.Thread(target=server_worker, daemon=True)
        th.start()

        client = EthernetClient(ip="127.0.0.1", port=port, timeout_sec=2.0)
        client.connect()
        time.sleep(0.15)

        # Transmit SETANG-95 over Ethernet
        sent = client.send_raw("SETANG-95")
        self.assertTrue(sent)

        # Wait for reply to be processed by Ethernet client worker
        time.sleep(0.3)
        app.processEvents()
        client.disconnect()

        # Check server received TX command
        self.assertTrue(any("SETANG-95" in s for s in received_by_server))

        # Check comm_frame_logged captured TX and RX
        app.processEvents()
        tx_logs = [log for log in self.logged_frames if log[0] == "TX"]
        rx_logs = [log for log in self.logged_frames if log[0] == "RX"]

        self.assertTrue(len(tx_logs) >= 1)
        self.assertEqual(tx_logs[0][1], "SETANG-95")
        self.assertIn("0.0°", tx_logs[0][2])

        self.assertTrue(len(rx_logs) >= 1)
        self.assertIn("DATA-04/01/2000", rx_logs[0][1])
        self.assertIn("Angle: +0.0°", rx_logs[0][2])
        self.assertIn("SOC: 78%", rx_logs[0][2])

    def test_switching_to_ethernet_disengages_simulation(self):
        """Test that switching to Ethernet mode sets config.simulation_mode=False and clears demo override."""
        scenario_manager.set_demo_override(ScenarioType.NORMAL_SUNNY)
        self.assertTrue(scenario_manager.is_demo_mode)

        # Switch to Ethernet
        tracker_service.setup_provider(False)

        self.assertFalse(config.simulation_mode)
        self.assertFalse(tracker_service.is_simulated)
        self.assertFalse(scenario_manager.is_demo_mode)

        # Clean up by switching back to simulation
        tracker_service.setup_provider(True)
        self.assertTrue(config.simulation_mode)

    def test_communication_page_terminal_logging(self):
        """Test CommunicationPage displays TX, RX, and comments in terminal."""
        page = CommunicationPage()

        # Send test TX
        page.log_terminal_frame("TX", "SETANG-95", "Set target angle to 0.0°")
        # Send test RX
        page.log_terminal_frame("RX", "DATA-04/01/2000 21:56:43,95,95,78,4082,-43,1500,1179,2528,210", "Angle: +0.0°, Battery: 14.29V")

        plain_text = page.terminal.toPlainText()
        self.assertIn("SETANG-95", plain_text)
        self.assertIn("Set target angle to 0.0°", plain_text)
        self.assertIn("DATA-04/01/2000", plain_text)
        self.assertIn("Angle: +0.0°", plain_text)


if __name__ == "__main__":
    unittest.main()
