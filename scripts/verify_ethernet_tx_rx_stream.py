"""Visual verification script capturing the upgraded Communication Page with bidirectional TX/RX stream and comments."""

import sys
import os
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer

# Add project root to sys.path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.application import SolarTrackerApplication
from core.signals import signals
from app.config import config


def run_verification():
    solar_app = SolarTrackerApplication()
    app = solar_app.app
    window = solar_app.window

    window.resize(1400, 860)
    window.show()

    # Switch to Communication Page (Index 6)
    window.navigate_to_page(6)
    comm_page = window.communication_page

    # Simulate realistic live Ethernet hardware session
    def inject_frames():
        # 1. Connection established
        signals.tracker_connection_changed.emit("CONNECTED", "Live Hardware (192.168.1.120:5020)")
        signals.comm_frame_logged.emit("SYS", "TCP Socket Connected: 192.168.1.120:5020", "Live hardware handshake acknowledged")

        # 2. Hardware RTC sync command (TX)
        signals.comm_frame_logged.emit("TX", "SETRTC 26,11,29,22,05,00", "Hardware RTC Clock Synchronization (YY,MM,DD,HH,MM,SS)")

        # 3. Hardware limits config (TX)
        signals.comm_frame_logged.emit("TX", "CFG-35,155,13.0827,80.2707", "Configure Hardware Limits (Min/Max Angle) & GPS Coordinates")

        # 4. Incoming live hardware telemetry (RX)
        signals.comm_frame_logged.emit(
            "RX",
            "DATA-04/01/2000 21:56:43,95,95,78,4082,-43,1500,1179,2528,210",
            "Angle: +0.0°, Tgt: +0.0°, Bat: 14.29V (-43mA), Motor: 2.53A, SOC: 78%"
        )

        # 5. Outgoing target angle jog (TX)
        signals.comm_frame_logged.emit("TX", "SETANG-96", "Set target angle to +1.0° (raw offset: 96)")

        # 6. Incoming tracking slew telemetry (RX)
        signals.comm_frame_logged.emit(
            "RX",
            "DATA-04/01/2000 21:56:45,95,96,78,4079,-55,1500,1178,2840,210",
            "Angle: +0.0°, Tgt: +1.0°, Bat: 14.28V (-55mA), Motor: 2.84A [SLEW WEST], SOC: 78%"
        )

        # 7. Outgoing auto-tracking command (TX)
        signals.comm_frame_logged.emit("TX", "LP-0,TR-1", "Auto-Tracking Active • Single Position Slew")

        # 8. Incoming aligned telemetry (RX)
        signals.comm_frame_logged.emit(
            "RX",
            "DATA-04/01/2000 21:56:47,96,96,78,4080,-35,1500,1178,210,210",
            "Angle: +1.0°, Tgt: +1.0°, Bat: 14.28V (-35mA), Motor: 0.21A [IDLE ALIGNED], SOC: 78%"
        )

        # 9. Outgoing weather record push (TX)
        signals.comm_frame_logged.emit(
            "TX",
            "WXDATA-TEMP:28.9,WIND:11.2,GUST:15.4,DIR:82,RAIN:0.0,PRESS:1014.2,HUM:62,SOLAR:845.0,UV:7.2,COND:Clear",
            "Push Weather Station Live Record over TCP"
        )

        # 10. Weather station transfer acknowledgement (RX)
        signals.comm_frame_logged.emit(
            "RX",
            "WX-ACK:REC_OK,TIMESTAMP:1795968840",
            "Weather Station Record Acknowledged by Remote Host"
        )

    QTimer.singleShot(400, inject_frames)

    def capture():
        output_dir = r"C:\Users\bala1\.gemini\antigravity\brain\03904a96-bc20-4c91-817b-742bde6f518b"
        os.makedirs(output_dir, exist_ok=True)
        screenshot_path = os.path.join(output_dir, "communication_page_bidirectional_tx_rx.png")
        pixmap = window.grab()
        pixmap.save(screenshot_path, "PNG")
        print(f"Captured screenshot: {screenshot_path}")
        QTimer.singleShot(100, app.quit)

    QTimer.singleShot(900, capture)
    app.exec()


if __name__ == "__main__":
    run_verification()
