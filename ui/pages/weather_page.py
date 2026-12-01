"""Live Weather Station monitoring page with animated meteorological widgets."""

from datetime import datetime
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QScrollArea,
    QPushButton,
    QComboBox,
    QCheckBox,
)
from app.config import config
from services.weather_service import weather_service
from ui.components.weather_widgets import (
    ThermometerWidget,
    WindCompassWidget,
    RainfallWidget,
    PressureGaugeWidget,
    HumidityWaveWidget,
    SolarRadiationWidget,
)
from models.weather_model import WeatherData
from ui.dialogs.weather_mode_config_dialog import WeatherModeConfigDialog
from core.constants import (
    COLOR_PRIMARY_BLUE,
    COLOR_CYAN,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_CARD_BORDER,
)
from core.signals import signals
from weather.weather_manager import weather_manager


class WeatherPage(QWidget):
    """
    Weather Station Monitoring Dashboard (Sections 7 & 8):
    Top: Large summary metrics (Temperature, Condition, Wind, Humidity, Pressure).
    Middle: 6 Animated PySide6 Custom Widgets:
      - Animated Thermometer (heat waves)
      - Rotating Wind Compass (airflow streaks)
      - Rainfall Water Drops (dynamic rate & splashes)
      - Circular Barometer Pressure Gauge (moving needle)
      - Circular Humidity Wave (sloshing liquid)
      - Solar Radiation Sun (rotating flares)
    Bottom: Station Metadata, Data Source, Last updated, Refresh button.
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

        # Weather Modes Quick Config & Monitoring Strip
        mode_strip = QFrame()
        mode_strip.setStyleSheet("background-color: rgba(15, 23, 42, 0.50); border: 1px solid rgba(255, 255, 255, 0.12); border-radius: 10px; padding: 4px 10px;")
        ms_layout = QHBoxLayout(mode_strip)
        ms_layout.setContentsMargins(8, 4, 8, 4)
        ms_layout.setSpacing(10)
        
        lbl_m = QLabel("⚡ WEATHER AUTOMATION MODES:")
        lbl_m.setStyleSheet("font-size: 11px; font-weight: 800; color: #38BDF8; letter-spacing: 0.5px;")
        ms_layout.addWidget(lbl_m)
        ms_layout.addStretch()

        for m_code in ["WIND", "RAIN", "FLOOD", "SNOW"]:
            m_icon = {"WIND": "💨", "RAIN": "🌧️", "FLOOD": "🌊", "SNOW": "❄️"}[m_code]
            btn = QPushButton(f"{m_icon} {m_code} Config")
            btn.setStyleSheet("""
                QPushButton {
                    background-color: #1E293B;
                    border: 1px solid rgba(255, 255, 255, 0.15);
                    color: #F1F5F9;
                    font-weight: 700;
                    font-size: 11px;
                    border-radius: 6px;
                    padding: 5px 12px;
                }
                QPushButton:hover {
                    background-color: rgba(2, 132, 199, 0.30);
                    border-color: #38BDF8;
                    color: #38BDF8;
                }
            """)
            btn.clicked.connect(lambda _, code=m_code: WeatherModeConfigDialog(code, self).exec())
            ms_layout.addWidget(btn)

        layout.addWidget(mode_strip)

        # 1. Top Weather Overview Card
        top_card = QFrame()
        top_card.setObjectName("cardFrame")
        tl = QHBoxLayout(top_card)
        tl.setContentsMargins(24, 18, 24, 18)
        tl.setSpacing(24)

        # Big Temp & Condition
        temp_box = QVBoxLayout()
        self.main_temp_lbl = QLabel("31.2°C")
        self.main_temp_lbl.setStyleSheet(f"font-size: 38px; font-weight: 800; color: {COLOR_MAIN_TEXT};")
        self.condition_lbl = QLabel("Partly Cloudy")
        self.condition_lbl.setStyleSheet(f"font-size: 14px; font-weight: 600; color: {COLOR_PRIMARY_BLUE};")
        self.feels_like_lbl = QLabel("Feels like: 35.0°C • Min: 24.5° / Max: 34.8°")
        self.feels_like_lbl.setStyleSheet(f"font-size: 11px; color: {COLOR_SECONDARY_TEXT};")
        temp_box.addWidget(self.main_temp_lbl)
        temp_box.addWidget(self.condition_lbl)
        temp_box.addWidget(self.feels_like_lbl)
        tl.addLayout(temp_box)

        tl.addStretch()

        # Top Quick Stats
        self.top_wind = self._create_top_stat("💨 WIND SPEED", "12.5 km/h", "SE (135°)")
        self.top_humidity = self._create_top_stat("💧 HUMIDITY", "68 %", "Dew Pt: 23.1°C")
        self.top_pressure = self._create_top_stat("⏲️ PRESSURE", "1012.8 hPa", "Steady")
        self.top_solar = self._create_top_stat("☀️ SOLAR IRRADIANCE", "785 W/m²", "UV Index: 6.4")

        tl.addWidget(self.top_wind)
        tl.addWidget(self.top_humidity)
        tl.addWidget(self.top_pressure)
        tl.addWidget(self.top_solar)

        layout.addWidget(top_card)

        # 2. Middle Grid: 6 Custom Animated Weather Widgets
        anim_grid = QGridLayout()
        anim_grid.setSpacing(16)

        # Card 1: Thermometer
        c1 = self._wrap_widget("AMBIENT TEMPERATURE & HEAT FLUX", ThermometerWidget())
        self.thermometer = c1.inner_widget
        anim_grid.addWidget(c1, 0, 0)

        # Card 2: Wind Compass
        c2 = self._wrap_widget("WIND DIRECTION & AIRFLOW SPEED", WindCompassWidget())
        self.wind_compass = c2.inner_widget
        anim_grid.addWidget(c2, 0, 1)

        # Card 3: Rainfall
        c3 = self._wrap_widget("PRECIPITATION & ACCUMULATION", RainfallWidget())
        self.rainfall = c3.inner_widget
        anim_grid.addWidget(c3, 0, 2)

        # Card 4: Pressure Gauge
        c4 = self._wrap_widget("BAROMETRIC PRESSURE GAUGE", PressureGaugeWidget())
        self.pressure_gauge = c4.inner_widget
        anim_grid.addWidget(c4, 1, 0)

        # Card 5: Humidity Wave
        c5 = self._wrap_widget("RELATIVE HUMIDITY VESSEL", HumidityWaveWidget())
        self.humidity_wave = c5.inner_widget
        anim_grid.addWidget(c5, 1, 1)

        # Card 6: Solar Radiation
        c6 = self._wrap_widget("SOLAR IRRADIANCE & UV INTENSITY", SolarRadiationWidget())
        self.solar_widget = c6.inner_widget
        anim_grid.addWidget(c6, 1, 2)

        layout.addLayout(anim_grid)

        # 3. Ethernet Weather Record Transmission Dock
        eth_card = QFrame()
        eth_card.setObjectName("cardFrame")
        el = QVBoxLayout(eth_card)
        el.setContentsMargins(20, 16, 20, 16)
        el.setSpacing(10)

        eth_hdr = QHBoxLayout()
        eth_title = QLabel("ETHERNET WEATHER TELEMETRY TRANSMISSION DOCK")
        eth_title.setStyleSheet(f"font-size: 12px; font-weight: 800; color: {COLOR_MAIN_TEXT}; letter-spacing: 0.5px;")
        eth_hdr.addWidget(eth_title)
        eth_hdr.addStretch()

        self.eth_status_pill = QLabel("ETHERNET READY")
        self.eth_status_pill.setStyleSheet("""
            background-color: rgba(6, 182, 212, 0.15);
            color: #06B6D4;
            font-size: 11px;
            font-weight: 700;
            padding: 4px 10px;
            border-radius: 6px;
            border: 1px solid rgba(6, 182, 212, 0.35);
        """)
        eth_hdr.addWidget(self.eth_status_pill)
        el.addLayout(eth_hdr)

        # Controls Row
        ctrl_row = QHBoxLayout()
        ctrl_row.setSpacing(12)

        ctrl_row.addWidget(QLabel("Frame Format:"))
        self.combo_format = QComboBox()
        self.combo_format.addItems(["WXDATA (Hardware Key-Value)", "JSON (IoT Structured Stream)", "CSV (Compact Microcontroller)"])
        self.combo_format.setStyleSheet("""
            QComboBox {
                background-color: #F8FAFC;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 4px 10px;
                font-weight: 600;
                font-size: 11px;
            }
        """)
        ctrl_row.addWidget(self.combo_format, 2)

        self.btn_transfer_eth = QPushButton("📡 Transfer Record via Ethernet")
        self.btn_transfer_eth.setStyleSheet("""
            QPushButton {
                background-color: #0284C7;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 12px;
                border-radius: 6px;
                padding: 6px 14px;
            }
            QPushButton:hover { background-color: #0369A1; }
        """)
        self.btn_transfer_eth.clicked.connect(self._on_transfer_ethernet)
        ctrl_row.addWidget(self.btn_transfer_eth, 2)

        self.btn_dump_eth = QPushButton("📦 Transfer 24h History Dump")
        self.btn_dump_eth.setObjectName("secondaryButton")
        self.btn_dump_eth.clicked.connect(self._on_dump_ethernet)
        ctrl_row.addWidget(self.btn_dump_eth, 2)

        self.chk_auto_transfer = QCheckBox("⚡ Auto-Transfer on Weather Update")
        self.chk_auto_transfer.setChecked(False)
        self.chk_auto_transfer.setVisible(False)
        self.chk_auto_transfer.setStyleSheet("font-size: 11px; font-weight: 600; color: #475569;")
        self.chk_auto_transfer.toggled.connect(self._on_auto_transfer_toggled)
        ctrl_row.addWidget(self.chk_auto_transfer, 2)

        el.addLayout(ctrl_row)

        # Live Transferred Frame Monitor
        self.frame_preview_box = QLabel("Last Transferred Frame: None")
        self.frame_preview_box.setStyleSheet("""
            background-color: rgba(15, 23, 42, 0.05);
            color: #334155;
            font-family: 'Consolas', 'Courier New', monospace;
            font-size: 11px;
            padding: 8px 12px;
            border-radius: 6px;
            border: 1px solid rgba(203, 213, 225, 0.6);
        """)
        self.frame_preview_box.setWordWrap(True)
        el.addWidget(self.frame_preview_box)

        layout.addWidget(eth_card)

        # 4. Bottom Card: Data Source & Station Telemetry
        bottom_card = QFrame()
        bottom_card.setObjectName("cardFrame")
        bl = QHBoxLayout(bottom_card)
        bl.setContentsMargins(20, 14, 20, 14)
        bl.setSpacing(16)

        self.source_label = QLabel("Data Source: Weather Underground (Station ID: IPONDI14)")
        self.source_label.setStyleSheet(f"font-size: 12px; font-weight: 600; color: {COLOR_SECONDARY_TEXT};")
        bl.addWidget(self.source_label)

        bl.addStretch()

        self.last_updated_label = QLabel("Last Updated: Just now")
        self.last_updated_label.setStyleSheet(f"font-size: 12px; color: {COLOR_SECONDARY_TEXT};")
        bl.addWidget(self.last_updated_label)

        self.refresh_btn = QPushButton("🔄 Refresh Weather")
        self.refresh_btn.setObjectName("secondaryButton")
        self.refresh_btn.clicked.connect(self._on_refresh)
        bl.addWidget(self.refresh_btn)

        layout.addWidget(bottom_card)

        scroll.setWidget(container)
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.addWidget(scroll)

        signals.weather_data_updated.connect(self.update_weather)
        signals.weather_ethernet_transferred.connect(self.update_ethernet_transfer_status)

    def _create_top_stat(self, title: str, main_val: str, sub_val: str) -> QFrame:
        f = QFrame()
        f.setStyleSheet("background-color: #F8FAFC; border: 1px solid #EDF2F7; border-radius: 8px; padding: 10px 14px;")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(2)

        t = QLabel(title)
        t.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {COLOR_SECONDARY_TEXT}; letter-spacing: 0.5px;")
        m = QLabel(main_val)
        m.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {COLOR_MAIN_TEXT};")
        s = QLabel(sub_val)
        s.setStyleSheet(f"font-size: 11px; font-weight: 500; color: {COLOR_SECONDARY_TEXT};")

        f.main_lbl = m
        f.sub_lbl = s

        vl.addWidget(t)
        vl.addWidget(m)
        vl.addWidget(s)
        return f

    def _wrap_widget(self, title: str, widget: QWidget) -> QFrame:
        card = QFrame()
        card.setObjectName("cardFrame")
        vl = QVBoxLayout(card)
        vl.setContentsMargins(14, 12, 14, 12)
        vl.setSpacing(8)

        lbl = QLabel(title)
        lbl.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {COLOR_SECONDARY_TEXT}; letter-spacing: 0.5px;")
        vl.addWidget(lbl)
        vl.addWidget(widget, 1)

        card.inner_widget = widget
        return card

    def _on_refresh(self):
        weather_manager.fetch_current()

    @Slot(object)
    def update_weather(self, data: WeatherData):
        # Top card
        self.main_temp_lbl.setText(f"{data.temperature:.1f}°C")
        self.condition_lbl.setText(data.condition)
        feels = f"Feels like: {data.feels_like:.1f}°C • " if data.feels_like else ""
        self.feels_like_lbl.setText(f"{feels}Min: {data.temp_min:.1f}° / Max: {data.temp_max:.1f}°")

        self.top_wind.main_lbl.setText(f"{data.wind_speed:.1f} km/h")
        self.top_wind.sub_lbl.setText(f"{data.wind_direction_cardinal} ({data.wind_direction:.0f}°)")

        self.top_humidity.main_lbl.setText(f"{data.humidity:.0f} %")
        dew = f"Dew Pt: {data.dew_point:.1f}°C" if data.dew_point else "Steady"
        self.top_humidity.sub_lbl.setText(dew)

        self.top_pressure.main_lbl.setText(f"{data.pressure:.1f} hPa")
        self.top_pressure.sub_lbl.setText(data.pressure_trend)

        self.top_solar.main_lbl.setText(f"{data.solar_radiation or 0.0:.0f} W/m²")
        uv = f"UV Index: {data.uv_index:.1f}" if data.uv_index else "Normal"
        self.top_solar.sub_lbl.setText(uv)

        # Animated widgets
        self.thermometer.set_temperature(data.temperature)
        self.wind_compass.set_wind(data.wind_speed, data.wind_direction)
        self.rainfall.set_rain(data.rain_rate, data.rain_daily)
        self.pressure_gauge.set_pressure(data.pressure)
        self.humidity_wave.set_humidity(data.humidity)
        self.solar_widget.set_solar(data.solar_radiation or 0.0, data.uv_index or 0.0)

        # Footer
        self.source_label.setText(f"Data Source: {data.source_name} (Station ID: {data.station_id})")
        self.last_updated_label.setText(f"Last Updated: {data.timestamp.strftime('%H:%M:%S')}")

    def _get_selected_format(self) -> str:
        idx = self.combo_format.currentIndex()
        if idx == 1:
            return "JSON"
        elif idx == 2:
            return "CSV"
        return "WXDATA"

    def _on_transfer_ethernet(self):
        fmt = self._get_selected_format()
        weather_service.transfer_now(fmt)

    def _on_dump_ethernet(self):
        fmt = self._get_selected_format()
        weather_service.transfer_history(hours=24.0, format_type=fmt)

    def _on_auto_transfer_toggled(self, checked: bool):
        config.weather_ethernet_auto_transfer = checked
        status = "ENABLED" if checked else "DISABLED"
        self.frame_preview_box.setText(f"Auto-transfer over Ethernet set to: {status}")

    @Slot(bool, str)
    def update_ethernet_transfer_status(self, success: bool, payload_or_msg: str):
        ts = datetime.now().strftime("%H:%M:%S")
        if success:
            self.eth_status_pill.setText(f"TRANSFERRED ({ts})")
            self.eth_status_pill.setStyleSheet("""
                background-color: rgba(16, 185, 129, 0.15);
                color: #10B981;
                font-size: 11px;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 6px;
                border: 1px solid rgba(16, 185, 129, 0.35);
            """)
            self.frame_preview_box.setText(f"[{ts} TX] {payload_or_msg}")
        else:
            self.eth_status_pill.setText(f"TRANSFER FAILED ({ts})")
            self.eth_status_pill.setStyleSheet("""
                background-color: rgba(239, 68, 68, 0.15);
                color: #EF4444;
                font-size: 11px;
                font-weight: 700;
                padding: 4px 10px;
                border-radius: 6px;
                border: 1px solid rgba(239, 68, 68, 0.35);
            """)
            self.frame_preview_box.setText(f"[{ts} ERR] {payload_or_msg}")
