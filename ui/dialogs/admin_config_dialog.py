"""Admin Configuration Modal Dialog for SolarTracker V2.

Allows authorized administrators to:
- Adjust Min and Max tracker travel limits (-60° to +60°)
- Set Motor Current Threshold limit (A)
- Configure GPS geographic coordinates (Latitude / Longitude)
- Synchronize hardware RTC with local computer time (SETRTC)
- Transmit CFG- hardware configuration packet over Ethernet socket
- Save settings persistently to tracker_config.json
"""

from datetime import datetime
from PySide6.QtCore import Qt, QDateTime
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QGroupBox,
    QLabel,
    QDoubleSpinBox,
    QPushButton,
    QMessageBox,
    QDateTimeEdit,
    QFrame,
)
from services.config_service import config_service, TrackerConfiguration
from services.tracker_service import tracker_service
from core.logger import app_logger


class AdminConfigDialog(QDialog):
    """
    Administrator Hardware Configuration & Calibration Deck.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Administrator Hardware Configuration & Calibration")
        self.resize(540, 560)
        self.setStyleSheet("""
            QDialog {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 12px;
            }
            QLabel {
                color: #F8FAFC;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 13px;
            }
            QGroupBox {
                color: #38BDF8;
                font-weight: 700;
                font-size: 13px;
                border: 1px solid #334155;
                border-radius: 8px;
                margin-top: 14px;
                padding-top: 18px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                padding: 0 8px;
                background-color: #0F172A;
            }
            QDoubleSpinBox, QDateTimeEdit {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 6px 10px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 600;
            }
            QPushButton {
                background-color: #1E293B;
                color: #F8FAFC;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton:hover {
                background-color: #334155;
                border-color: #64748B;
            }
            QPushButton#actionBtn {
                background-color: #0284C7;
                color: #FFFFFF;
                border: none;
                font-weight: 700;
            }
            QPushButton#actionBtn:hover {
                background-color: #0369A1;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # Title Header
        header = QLabel("⚙️ Hardware Parameter Calibration & RTC Sync")
        header.setStyleSheet("font-size: 16px; font-weight: 800; color: #38BDF8;")
        layout.addWidget(header)

        cfg = config_service.get_config()

        # 1. Travel Limits & Threshold Current
        limits_group = QGroupBox("Tracker Kinematic Limits & Motor Safety")
        gl = QGridLayout(limits_group)
        gl.setSpacing(12)

        gl.addWidget(QLabel("Min Angle Limit (deg):"), 0, 0)
        self.min_ang_spin = QDoubleSpinBox()
        self.min_ang_spin.setRange(-90.0, 90.0)
        self.min_ang_spin.setValue(cfg.min_angle)
        gl.addWidget(self.min_ang_spin, 0, 1)

        gl.addWidget(QLabel("Max Angle Limit (deg):"), 1, 0)
        self.max_ang_spin = QDoubleSpinBox()
        self.max_ang_spin.setRange(-90.0, 90.0)
        self.max_ang_spin.setValue(cfg.max_angle)
        gl.addWidget(self.max_ang_spin, 1, 1)

        gl.addWidget(QLabel("Motor Current Threshold (A):"), 2, 0)
        self.threshold_spin = QDoubleSpinBox()
        self.threshold_spin.setRange(0.1, 20.0)
        self.threshold_spin.setSingleStep(0.1)
        self.threshold_spin.setValue(cfg.threshold_current)
        gl.addWidget(self.threshold_spin, 2, 1)
        layout.addWidget(limits_group)

        # 2. Geographic Positioning Coordinates
        gps_group = QGroupBox("Geographic Site Location (Astronomical Alignment)")
        g_layout = QGridLayout(gps_group)
        g_layout.setSpacing(12)

        g_layout.addWidget(QLabel("Site Latitude (°):"), 0, 0)
        self.lat_spin = QDoubleSpinBox()
        self.lat_spin.setRange(-90.0, 90.0)
        self.lat_spin.setDecimals(4)
        self.lat_spin.setValue(cfg.latitude)
        g_layout.addWidget(self.lat_spin, 0, 1)

        g_layout.addWidget(QLabel("Site Longitude (°):"), 1, 0)
        self.lon_spin = QDoubleSpinBox()
        self.lon_spin.setRange(-180.0, 180.0)
        self.lon_spin.setDecimals(4)
        self.lon_spin.setValue(cfg.longitude)
        g_layout.addWidget(self.lon_spin, 1, 1)
        layout.addWidget(gps_group)

        # 3. Hardware RTC Synchronization
        rtc_group = QGroupBox("Hardware Real-Time Clock (RTC)")
        rl = QHBoxLayout(rtc_group)
        rl.setSpacing(10)

        self.rtc_edit = QDateTimeEdit(QDateTime.currentDateTime())
        self.rtc_edit.setDisplayFormat("yyyy-MM-dd HH:mm:ss")
        rl.addWidget(self.rtc_edit, 1)

        self.btn_sync_now = QPushButton("🔄 Sync PC Clock")
        self.btn_sync_now.clicked.connect(self._sync_pc_time)
        rl.addWidget(self.btn_sync_now)

        self.btn_send_rtc = QPushButton("📡 Transmit SETRTC")
        self.btn_send_rtc.setObjectName("actionBtn")
        self.btn_send_rtc.clicked.connect(self._transmit_rtc)
        rl.addWidget(self.btn_send_rtc)
        layout.addWidget(rtc_group)

        # Action Buttons
        btn_box = QHBoxLayout()
        btn_box.setSpacing(10)

        self.btn_send_cfg = QPushButton("🚀 Transmit CFG to Hardware")
        self.btn_send_cfg.setObjectName("actionBtn")
        self.btn_send_cfg.clicked.connect(self._transmit_cfg)
        btn_box.addWidget(self.btn_send_cfg)

        self.btn_save = QPushButton("💾 Save Configuration")
        self.btn_save.clicked.connect(self._save_config)
        btn_box.addWidget(self.btn_save)

        self.btn_close = QPushButton("Close")
        self.btn_close.clicked.connect(self.accept)
        btn_box.addWidget(self.btn_close)

        layout.addLayout(btn_box)

    def _sync_pc_time(self):
        self.rtc_edit.setDateTime(QDateTime.currentDateTime())

    def _save_config(self):
        cfg = config_service.get_config()
        cfg.min_angle = self.min_ang_spin.value()
        cfg.max_angle = self.max_ang_spin.value()
        cfg.threshold_current = self.threshold_spin.value()
        cfg.latitude = self.lat_spin.value()
        cfg.longitude = self.lon_spin.value()

        ok, msg = config_service.save_config(cfg)
        if ok:
            QMessageBox.information(self, "Configuration Saved", "Settings successfully saved to tracker_config.json")
        else:
            QMessageBox.critical(self, "Save Failed", f"Failed to save settings: {msg}")

    def _transmit_cfg(self):
        self._save_config()
        cfg = config_service.get_config()
        raw_min = int(round(cfg.min_angle + 95.0))
        raw_max = int(round(cfg.max_angle + 95.0))
        cmd = f"CFG-{raw_min},{raw_max},{cfg.latitude:.4f},{cfg.longitude:.4f}"

        if tracker_service.provider:
            sent = tracker_service.provider.send_command(cmd)
            if sent:
                QMessageBox.information(self, "Command Transmitted", f"Hardware configuration sent successfully:\n{cmd}")
            else:
                QMessageBox.warning(self, "Transmission Error", "Hardware socket is not connected.")
        else:
            QMessageBox.warning(self, "Provider Error", "No active tracker communication provider.")

    def _transmit_rtc(self):
        dt = self.rtc_edit.dateTime().toPython()
        rtc_str = dt.strftime("%y,%m,%d,%H,%M,%S")
        cmd = f"SETRTC {rtc_str}"

        if tracker_service.provider:
            sent = tracker_service.provider.send_command(cmd)
            if sent:
                QMessageBox.information(self, "RTC Synced", f"Real-time clock command sent:\n{cmd}")
            else:
                QMessageBox.warning(self, "Transmission Error", "Hardware socket is not connected.")
        else:
            QMessageBox.warning(self, "Provider Error", "No active tracker communication provider.")
