"""Settings and system configuration page."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QDoubleSpinBox,
    QSpinBox,
    QCheckBox,
    QMessageBox,
    QScrollArea,
)
from app.config import config
from core.constants import (
    COLOR_PRIMARY_BLUE,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_CARD_BORDER,
)
from core.signals import signals
from database.database import db_manager
from services.config_service import config_service, TrackerConfiguration
from services.logging_service import email_service
from services.firebase_sync_service import firebase_sync_service


class SettingsPage(QWidget):
    """
    Settings configuration page:
    - Ethernet Hardware settings
    - Weather Underground & WeatherCloud API keys
    - Simulation mode & speed controls
    - Alarm threshold limits
    - Database maintenance & retention
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(18)

        # 1. Hardware Ethernet Settings
        eth_card = self._create_section_card("1. HARDWARE ETHERNET TCP/IP SETTINGS")
        el = QGridLayout()
        el.setSpacing(12)

        self.ip_input = QLineEdit(config.tracker_hardware_ip)
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(config.tracker_hardware_port)
        self.timeout_input = QDoubleSpinBox()
        self.timeout_input.setRange(1.0, 30.0)
        self.timeout_input.setValue(config.tcp_connect_timeout_sec)
        self.reconnect_input = QDoubleSpinBox()
        self.reconnect_input.setRange(1.0, 60.0)
        self.reconnect_input.setValue(config.tcp_reconnect_interval_sec)

        el.addWidget(QLabel("Tracker Hardware IP Address:"), 0, 0)
        el.addWidget(self.ip_input, 0, 1)
        el.addWidget(QLabel("TCP Port:"), 0, 2)
        el.addWidget(self.port_input, 0, 3)

        el.addWidget(QLabel("Connect Timeout (sec):"), 1, 0)
        el.addWidget(self.timeout_input, 1, 1)
        el.addWidget(QLabel("Auto-Reconnect Interval (sec):"), 1, 2)
        el.addWidget(self.reconnect_input, 1, 3)
        eth_card.inner_layout.addLayout(el)
        layout.addWidget(eth_card)

        # 2. Weather Station API Settings
        weather_card = self._create_section_card("2. WEATHER STATION INTEGRATION CREDENTIALS")
        wl = QGridLayout()
        wl.setSpacing(12)

        self.wunder_station = QLineEdit(config.wunderground_station_id)
        self.wunder_key = QLineEdit(config.wunderground_api_key)
        self.wunder_key.setEchoMode(QLineEdit.Password)
        self.wcloud_device = QLineEdit(config.weathercloud_device_id)
        self.wcloud_key = QLineEdit(config.weathercloud_api_key)
        self.wcloud_key.setEchoMode(QLineEdit.Password)

        self.lat_input = QDoubleSpinBox()
        self.lat_input.setRange(-90.0, 90.0)
        self.lat_input.setDecimals(4)
        self.lat_input.setValue(config.latitude)

        self.lon_input = QDoubleSpinBox()
        self.lon_input.setRange(-180.0, 180.0)
        self.lon_input.setDecimals(4)
        self.lon_input.setValue(config.longitude)

        wl.addWidget(QLabel("Weather Underground Station ID:"), 0, 0)
        wl.addWidget(self.wunder_station, 0, 1)
        wl.addWidget(QLabel("Weather Underground API Key:"), 0, 2)
        wl.addWidget(self.wunder_key, 0, 3)

        wl.addWidget(QLabel("WeatherCloud Device ID:"), 1, 0)
        wl.addWidget(self.wcloud_device, 1, 1)
        wl.addWidget(QLabel("WeatherCloud API Key:"), 1, 2)
        wl.addWidget(self.wcloud_key, 1, 3)

        wl.addWidget(QLabel("Station Latitude:"), 2, 0)
        wl.addWidget(self.lat_input, 2, 1)
        wl.addWidget(QLabel("Station Longitude:"), 2, 2)
        wl.addWidget(self.lon_input, 2, 3)

        weather_card.inner_layout.addLayout(wl)
        layout.addWidget(weather_card)

        # 3. Alarm Threshold Limits
        alarm_card = self._create_section_card("3. ALARM & SAFETY THRESHOLDS")
        al = QGridLayout()
        al.setSpacing(12)

        self.th_bat_volt = QDoubleSpinBox()
        self.th_bat_volt.setRange(9.0, 15.0)
        self.th_bat_volt.setValue(config.alarm_battery_voltage_min)

        self.th_bat_soc = QDoubleSpinBox()
        self.th_bat_soc.setRange(5.0, 50.0)
        self.th_bat_soc.setValue(config.alarm_battery_soc_min)

        self.th_motor_i = QDoubleSpinBox()
        self.th_motor_i.setRange(1.0, 15.0)
        self.th_motor_i.setValue(config.alarm_motor_current_max)

        self.th_wind_speed = QDoubleSpinBox()
        self.th_wind_speed.setRange(15.0, 120.0)
        self.th_wind_speed.setValue(config.alarm_wind_speed_max)

        al.addWidget(QLabel("Min Battery Voltage Alarm (V):"), 0, 0)
        al.addWidget(self.th_bat_volt, 0, 1)
        al.addWidget(QLabel("Min Battery SOC Alarm (%):"), 0, 2)
        al.addWidget(self.th_bat_soc, 0, 3)

        al.addWidget(QLabel("Max Motor Current Limit (A):"), 1, 0)
        al.addWidget(self.th_motor_i, 1, 1)
        al.addWidget(QLabel("Max Wind Speed Panel Stow (km/h):"), 1, 2)
        al.addWidget(self.th_wind_speed, 1, 3)

        alarm_card.inner_layout.addLayout(al)
        layout.addWidget(alarm_card)

        # 4. Database Maintenance
        db_card = self._create_section_card("4. DATABASE & STORAGE MANAGEMENT")
        dl = QHBoxLayout()
        dl.addWidget(QLabel(f"Database Path: {config.database_url}"))
        dl.addStretch()

        self.purge_btn = QPushButton("🗑️ Purge Records Older Than 30 Days")
        self.purge_btn.setObjectName("secondaryButton")
        self.purge_btn.clicked.connect(self._on_purge)
        dl.addWidget(self.purge_btn)
        db_card.inner_layout.addLayout(dl)
        layout.addWidget(db_card)

        # 5. Automated 7:00 PM Email Dispatch
        cfg = config_service.get_config()
        email_card = self._create_section_card("5. AUTOMATED 7:00 PM DAILY EMAIL DISPATCH")
        eml = QGridLayout()
        eml.setSpacing(12)

        self.email_enabled_cb = QCheckBox("Enable Daily 7:00 PM Scheduled Report (06:00-18:59 Filtered CSVs)")
        self.email_enabled_cb.setChecked(cfg.email_enabled)
        eml.addWidget(self.email_enabled_cb, 0, 0, 1, 4)

        self.smtp_server_input = QLineEdit(cfg.smtp_server)
        self.smtp_port_input = QSpinBox()
        self.smtp_port_input.setRange(1, 65535)
        self.smtp_port_input.setValue(cfg.smtp_port)

        eml.addWidget(QLabel("SMTP Server:"), 1, 0)
        eml.addWidget(self.smtp_server_input, 1, 1)
        eml.addWidget(QLabel("SMTP Port:"), 1, 2)
        eml.addWidget(self.smtp_port_input, 1, 3)

        self.email_sender_input = QLineEdit(cfg.email_sender)
        self.email_sender_input.setPlaceholderText("your-email@gmail.com")
        self.email_pass_input = QLineEdit(cfg.email_password)
        self.email_pass_input.setEchoMode(QLineEdit.Password)
        self.email_pass_input.setPlaceholderText("App Password")

        eml.addWidget(QLabel("Sender Email:"), 2, 0)
        eml.addWidget(self.email_sender_input, 2, 1)
        eml.addWidget(QLabel("App Password:"), 2, 2)
        eml.addWidget(self.email_pass_input, 2, 3)

        self.email_recipients_input = QLineEdit(cfg.email_recipients)
        self.email_recipients_input.setPlaceholderText("engineer@solar.com, manager@solar.com")
        eml.addWidget(QLabel("Recipients:"), 3, 0)
        eml.addWidget(self.email_recipients_input, 3, 1, 1, 3)

        email_action_row = QHBoxLayout()
        self.email_countdown_lbl = QLabel("⏳ Next Dispatch in: Calculating...")
        self.email_countdown_lbl.setStyleSheet("font-weight: 700; color: #38BDF8;")
        email_service.countdown_tick.connect(lambda sec, s: self.email_countdown_lbl.setText(f"⏳ Next Dispatch in: {s}"))
        email_action_row.addWidget(self.email_countdown_lbl)
        email_action_row.addStretch()

        self.btn_test_email = QPushButton("📧 Dispatch Test Email Now")
        self.btn_test_email.setObjectName("secondaryButton")
        self.btn_test_email.clicked.connect(self._on_test_email)
        email_action_row.addWidget(self.btn_test_email)
        eml.addLayout(email_action_row, 4, 0, 1, 4)

        email_card.inner_layout.addLayout(eml)
        layout.addWidget(email_card)

        # 6. Firebase Realtime Cloud Sync & Mobile Web Dashboard
        fb_card = self._create_section_card("6. FIREBASE REALTIME CLOUD SYNC & MOBILE DASHBOARD")
        fbl = QGridLayout()
        fbl.setSpacing(12)

        self.firebase_enabled_cb = QCheckBox("Enable Firebase Realtime Cloud Telemetry Streaming")
        self.firebase_enabled_cb.setChecked(cfg.firebase_sync_enabled)
        fbl.addWidget(self.firebase_enabled_cb, 0, 0, 1, 4)

        self.device_id_input = QLineEdit(cfg.device_id)
        self.firebase_heartbeat_spin = QSpinBox()
        self.firebase_heartbeat_spin.setRange(5, 300)
        self.firebase_heartbeat_spin.setValue(cfg.firebase_heartbeat_seconds)

        fbl.addWidget(QLabel("Device ID:"), 1, 0)
        fbl.addWidget(self.device_id_input, 1, 1)
        fbl.addWidget(QLabel("Heartbeat (sec):"), 1, 2)
        fbl.addWidget(self.firebase_heartbeat_spin, 1, 3)

        self.firebase_url_input = QLineEdit(cfg.firebase_database_url)
        self.firebase_url_input.setPlaceholderText("https://your-project-rtdb.firebaseio.com")
        self.firebase_key_input = QLineEdit(cfg.firebase_api_key)
        self.firebase_key_input.setEchoMode(QLineEdit.Password)
        self.firebase_key_input.setPlaceholderText("Firebase Secret / API Key")

        fbl.addWidget(QLabel("Database URL:"), 2, 0)
        fbl.addWidget(self.firebase_url_input, 2, 1)
        fbl.addWidget(QLabel("API Key / Secret:"), 2, 2)
        fbl.addWidget(self.firebase_key_input, 2, 3)

        fb_action_row = QHBoxLayout()
        self.fb_status_lbl = QLabel("Cloud State: Ready")
        self.fb_status_lbl.setStyleSheet("font-weight: 700; color: #10B981;")
        firebase_sync_service.sync_status_changed.connect(lambda ok, m: self.fb_status_lbl.setText(f"Cloud State: {m}"))
        fb_action_row.addWidget(self.fb_status_lbl)
        fb_action_row.addStretch()

        self.btn_open_web = QPushButton("📱 Open Mobile Web Dashboard (Local)")
        self.btn_open_web.setObjectName("secondaryButton")
        self.btn_open_web.clicked.connect(self._on_open_mobile_web)
        fb_action_row.addWidget(self.btn_open_web)
        fbl.addLayout(fb_action_row, 3, 0, 1, 4)

        fb_card.inner_layout.addLayout(fbl)
        layout.addWidget(fb_card)

        # Save Button
        save_row = QHBoxLayout()
        save_row.addStretch()
        self.save_btn = QPushButton("💾 Save & Apply All Settings")
        self.save_btn.setFixedHeight(40)
        self.save_btn.clicked.connect(self.save_settings)
        save_row.addWidget(self.save_btn)
        layout.addLayout(save_row)

        scroll.setWidget(container)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

    def _create_section_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        vl = QVBoxLayout(card)
        vl.setContentsMargins(20, 16, 20, 16)
        vl.setSpacing(12)

        t = QLabel(title)
        t.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_SECONDARY_TEXT}; letter-spacing: 0.5px;")
        vl.addWidget(t)

        card.inner_layout = vl
        return card

    def _on_purge(self):
        reply = QMessageBox.question(
            self,
            "Confirm Purge",
            "Are you sure you want to delete historical telemetry older than 30 days?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        if reply == QMessageBox.Yes:
            db_manager.purge_old_data(30)
            QMessageBox.information(self, "Purged", "Old records successfully purged.")

    def _on_test_email(self):
        # Update active config first
        cfg = config_service.get_config()
        cfg.smtp_server = self.smtp_server_input.text().strip()
        cfg.smtp_port = self.smtp_port_input.value()
        cfg.email_sender = self.email_sender_input.text().strip()
        cfg.email_password = self.email_pass_input.text().strip()
        cfg.email_recipients = self.email_recipients_input.text().strip()
        cfg.email_enabled = self.email_enabled_cb.isChecked()
        email_service.update_configuration(cfg)

        if not cfg.email_sender or not cfg.email_recipients:
            QMessageBox.warning(self, "Incomplete Settings", "Please enter Sender Email and Recipient addresses first.")
            return

        email_service.send_email_async(trigger="Manual Settings Test")
        QMessageBox.information(self, "Dispatch Initiated", "Test email dispatch initiated in background thread. Check status label for completion.")

    def _on_open_mobile_web(self):
        import os
        import webbrowser
        web_index = os.path.abspath(os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "web", "index.html"))
        if os.path.exists(web_index):
            webbrowser.open(f"file:///{web_index.replace(os.sep, '/')}")
        else:
            QMessageBox.warning(self, "File Not Found", f"Mobile web dashboard file not found at:\n{web_index}")

    def save_settings(self):
        # Update config object
        config.tracker_hardware_ip = self.ip_input.text().strip()
        config.tracker_hardware_port = self.port_input.value()
        config.tcp_connect_timeout_sec = self.timeout_input.value()
        config.tcp_reconnect_interval_sec = self.reconnect_input.value()

        config.wunderground_station_id = self.wunder_station.text().strip()
        config.wunderground_api_key = self.wunder_key.text().strip()
        config.weathercloud_device_id = self.wcloud_device.text().strip()
        config.weathercloud_api_key = self.wcloud_key.text().strip()
        config.latitude = self.lat_input.value()
        config.longitude = self.lon_input.value()

        config.alarm_battery_voltage_min = self.th_bat_volt.value()
        config.alarm_battery_soc_min = self.th_bat_soc.value()
        config.alarm_motor_current_max = self.th_motor_i.value()
        config.alarm_wind_speed_max = self.th_wind_speed.value()

        # Update tracker_config.json
        cfg = config_service.get_config()
        cfg.ethernet_ip = self.ip_input.text().strip()
        cfg.ethernet_port = self.port_input.value()
        cfg.latitude = self.lat_input.value()
        cfg.longitude = self.lon_input.value()
        cfg.threshold_current = self.th_motor_i.value()

        cfg.email_enabled = self.email_enabled_cb.isChecked()
        cfg.smtp_server = self.smtp_server_input.text().strip()
        cfg.smtp_port = self.smtp_port_input.value()
        cfg.email_sender = self.email_sender_input.text().strip()
        cfg.email_password = self.email_pass_input.text().strip()
        cfg.email_recipients = self.email_recipients_input.text().strip()

        cfg.firebase_sync_enabled = self.firebase_enabled_cb.isChecked()
        cfg.device_id = self.device_id_input.text().strip()
        cfg.firebase_database_url = self.firebase_url_input.text().strip()
        cfg.firebase_api_key = self.firebase_key_input.text().strip()
        cfg.firebase_heartbeat_seconds = self.firebase_heartbeat_spin.value()

        config_service.save_config(cfg)
        email_service.update_configuration(cfg)
        firebase_sync_service.update_configuration(cfg)

        # Persist to .env
        self._write_env_file()

        # Re-initialize Weather providers with new credentials
        from weather.weather_manager import weather_manager
        weather_manager.init_providers()
        data = weather_manager.fetch_current()

        src = data.source_name if data else "Weather Station"
        reply = QMessageBox.information(
            self,
            "Settings Saved & Live Data Updated",
            f"Configuration and API keys have been saved and applied!\n\n"
            f"Active weather source: {src}\n\n"
            f"Would you like to open the Weather Station page now?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.Yes
        )
        if reply == QMessageBox.Yes:
            signals.navigation_requested.emit(2)

    def _write_env_file(self):
        env_content = f"""# SolarTracker Application Configuration
APP_NAME={config.app_name}
APP_ENV={config.app_env}
DEBUG={config.debug}
LOG_LEVEL={config.log_level}

# Simulation Configuration
SIMULATION_MODE={config.simulation_mode}
SIMULATION_INTERVAL_MS={config.simulation_interval_ms}
SIMULATION_SPEED={config.simulation_speed}

# Hardware Ethernet TCP/IP Configuration
TRACKER_HARDWARE_IP={config.tracker_hardware_ip}
TRACKER_HARDWARE_PORT={config.tracker_hardware_port}
TCP_CONNECT_TIMEOUT_SEC={config.tcp_connect_timeout_sec}
TCP_RECONNECT_INTERVAL_SEC={config.tcp_reconnect_interval_sec}

# Weather API Integrations
WEATHERCLOUD_DEVICE_ID={config.weathercloud_device_id}
WEATHERCLOUD_API_KEY={config.weathercloud_api_key}

WUNDERGROUND_STATION_ID={config.wunderground_station_id}
WUNDERGROUND_API_KEY={config.wunderground_api_key}

# Open-Meteo Fallback / Supplemental Coordinates
LATITUDE={config.latitude}
LONGITUDE={config.longitude}

# Weather Ethernet Transfer (Disabled by default)
WEATHER_ETHERNET_AUTO_TRANSFER=False
WEATHER_ETHERNET_FORMAT={config.weather_ethernet_format}

# Storage
DATABASE_URL={config.database_url}
DATA_RETENTION_DAYS={config.data_retention_days}

# Alarm Thresholds
ALARM_BATTERY_VOLTAGE_MIN={config.alarm_battery_voltage_min}
ALARM_BATTERY_SOC_MIN={config.alarm_battery_soc_min}
ALARM_MOTOR_CURRENT_MAX={config.alarm_motor_current_max}
ALARM_WIND_SPEED_MAX={config.alarm_wind_speed_max}
ALARM_COMM_TIMEOUT_SEC={config.alarm_comm_timeout_sec}
"""
        try:
            with open(".env", "w", encoding="utf-8") as f:
                f.write(env_content)
        except Exception as e:
            pass
