"""Battery Monitoring page detailing storage telemetry, SOC, voltage, and health."""

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QScrollArea,
    QProgressBar,
)
import pyqtgraph as pg
from models.tracker_model import TrackerData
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


class BatteryPage(QWidget):
    """
    Dedicated Battery Storage Monitoring Dashboard:
    - Big State of Charge (SOC) visual gauge
    - Battery Terminal Voltage & Current readings
    - Nominal Design Capacity (Ah) vs Remaining Capacity (Ah)
    - Battery Power flow (+ Charging / - Discharging)
    - State of Health (SOH) & Cycle count
    - Real-time PyQtGraph Battery Voltage & Current dual trace chart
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

        # 1. Top Battery KPI Row
        kpi_row = QHBoxLayout()
        kpi_row.setSpacing(14)

        self.kpi_soc = self._create_kpi_card("STATE OF CHARGE", "--%", "🔋", COLOR_SUCCESS)
        self.kpi_volt = self._create_kpi_card("TERMINAL VOLTAGE", "-- V", "⚡", "#8B5CF6")
        self.kpi_curr = self._create_kpi_card("NET BATTERY CURRENT", "-- A", "🔄", COLOR_CYAN)
        self.kpi_power = self._create_kpi_card("STORAGE POWER", "-- W", "💡", COLOR_PRIMARY_BLUE)

        kpi_row.addWidget(self.kpi_soc)
        kpi_row.addWidget(self.kpi_volt)
        kpi_row.addWidget(self.kpi_curr)
        kpi_row.addWidget(self.kpi_power)
        layout.addLayout(kpi_row)

        # 2. Middle Row: Battery Gauges & Capacity Breakdown
        middle_row = QHBoxLayout()
        middle_row.setSpacing(16)

        # Left: Visual SOC Progress Card
        soc_card = QFrame()
        soc_card.setObjectName("cardFrame")
        sl = QVBoxLayout(soc_card)
        sl.setContentsMargins(20, 18, 20, 18)
        sl.setSpacing(14)

        sl_title = QLabel("BATTERY STATE OF CHARGE & REMAINING CAPACITY")
        sl_title.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        sl.addWidget(sl_title)

        # Custom Styled Progress Bar
        self.soc_bar = QProgressBar()
        self.soc_bar.setRange(0, 100)
        self.soc_bar.setValue(85)
        self.soc_bar.setFixedHeight(28)
        self.soc_bar.setTextVisible(True)
        self.soc_bar.setStyleSheet(f"""
            QProgressBar {{
                background-color: #E2E8F0;
                border: none;
                border-radius: 14px;
                text-align: center;
                font-weight: 800;
                font-size: 12px;
                color: #FFFFFF;
            }}
            QProgressBar::chunk {{
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 {COLOR_SUCCESS}, stop:1 #22C55E);
                border-radius: 14px;
            }}
        """)
        sl.addWidget(self.soc_bar)

        # Capacity metrics grid
        cap_grid = QGridLayout()
        cap_grid.setSpacing(12)
        self.des_cap_lbl = self._create_stat_box("Design Capacity", "--")
        self.rem_cap_lbl = self._create_stat_box("Remaining Capacity", "--")
        self.state_lbl = self._create_stat_box("Operating State", "AWAITING DATA")
        self.raw_mv_lbl = self._create_stat_box("Raw Cell Voltage (mV)", "-- mV")

        cap_grid.addWidget(self.des_cap_lbl, 0, 0)
        cap_grid.addWidget(self.rem_cap_lbl, 0, 1)
        cap_grid.addWidget(self.state_lbl, 1, 0)
        cap_grid.addWidget(self.raw_mv_lbl, 1, 1)
        sl.addLayout(cap_grid)

        middle_row.addWidget(soc_card, 1)

        # Right: Real-time PyQtGraph Live Voltage Chart
        chart_card = QFrame()
        chart_card.setObjectName("cardFrame")
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(8)

        cl_title = QLabel("REAL-TIME BATTERY VOLTAGE TRACE (VOLTS)")
        cl_title.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        cl.addWidget(cl_title)

        pg.setConfigOption("background", "#FFFFFF")
        pg.setConfigOption("foreground", COLOR_SECONDARY_TEXT)
        pg.setConfigOption("antialias", True)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.showGrid(x=True, y=True, alpha=0.3)
        self.plot_widget.setLabel("left", "Voltage", units="V")
        self.plot_widget.setLabel("bottom", "Samples")
        self.plot_widget.setYRange(11.0, 15.0)

        self.volt_curve = self.plot_widget.plot(pen=pg.mkPen(color="#8B5CF6", width=2.2))
        self.volt_data = []

        cl.addWidget(self.plot_widget)
        middle_row.addWidget(chart_card, 2)

        layout.addLayout(middle_row)

        scroll.setWidget(container)
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(scroll)

        signals.tracker_data_updated.connect(self.update_data)

    def _create_kpi_card(self, title: str, val: str, icon: str, color: str) -> QFrame:
        f = QFrame()
        f.setObjectName("cardFrame")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(16, 14, 16, 14)
        vl.setSpacing(6)

        hl = QHBoxLayout()
        ic = QLabel(icon)
        ic.setStyleSheet(f"font-size: 16px; background-color: {color}15; border-radius: 6px; padding: 4px;")
        t = QLabel(title)
        t.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        hl.addWidget(ic)
        hl.addWidget(t)
        hl.addStretch()
        vl.addLayout(hl)

        v = QLabel(val)
        v.setStyleSheet(f"font-size: 22px; font-weight: 800; color: {COLOR_MAIN_TEXT};")
        f.val_lbl = v
        vl.addWidget(v)
        return f

    def _create_stat_box(self, label: str, val: str) -> QFrame:
        f = QFrame()
        f.setStyleSheet("background-color: #F8FAFC; border: 1px solid #E2E8F0; border-radius: 8px; padding: 10px;")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(4)
        lbl = QLabel(label)
        lbl.setStyleSheet(f"font-size: 11px; color: {COLOR_SECONDARY_TEXT}; font-weight: 600;")
        v = QLabel(val)
        v.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_MAIN_TEXT};")
        f.v = v
        vl.addWidget(lbl)
        vl.addWidget(v)
        return f

    @Slot(object)
    def update_data(self, data: TrackerData):
        self.kpi_soc.val_lbl.setText(f"{data.battery_soc:.1f}%")
        self.kpi_volt.val_lbl.setText(f"{data.battery_voltage:.2f} V")
        sign = "+" if data.battery_current >= 0 else ""
        self.kpi_curr.val_lbl.setText(f"{sign}{data.battery_current:.2f} A")
        self.kpi_power.val_lbl.setText(f"{abs(data.battery_power):.1f} W")

        # SOC Bar
        self.soc_bar.setValue(int(round(data.battery_soc)))

        # Capacity (strictly synced to dataframe values: design_cap & rem_cap)
        unit = "mAh" if data.design_capacity >= 200 else "Ah"
        if unit == "mAh":
            self.des_cap_lbl.v.setText(f"{int(round(data.design_capacity))} mAh")
            self.rem_cap_lbl.v.setText(f"{int(round(data.remaining_capacity_ah))} mAh")
        else:
            self.des_cap_lbl.v.setText(f"{data.design_capacity:.1f} Ah")
            self.rem_cap_lbl.v.setText(f"{data.remaining_capacity_ah:.1f} Ah")

        self.raw_mv_lbl.v.setText(f"{data.battery_voltage_mv} mV")

        if data.battery_current > 0.05:
            self.state_lbl.v.setText("CHARGING")
        elif data.battery_current < -0.05:
            self.state_lbl.v.setText("DISCHARGING")
        else:
            self.state_lbl.v.setText("IDLE / FLOAT")

        # Real-time chart update
        self.volt_data.append(data.battery_voltage)
        if len(self.volt_data) > 60:
            self.volt_data.pop(0)
        self.volt_curve.setData(self.volt_data)
