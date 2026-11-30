"""Electrical parameters page detailing PV generation, motor telemetry, and power flow."""

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QScrollArea,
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


class ElectricalPage(QWidget):
    """
    Electrical Parameters Dashboard:
    - PV Array Generation (Voltage, Current, Power W, Daily Yield Wh)
    - Motor Drive Performance (Terminal Voltage, Motor Current A, Drive Power)
    - Power Distribution Flow
    - Dual real-time chart: PV Power vs Motor Power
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

        # 1. Top Section: PV Generation and Motor Cards
        top_grid = QGridLayout()
        top_grid.setSpacing(14)

        self.card_pv_v = self._create_card("PV CELL VOLTAGE", "0.0 V", "☀️", COLOR_WARNING)
        self.card_pv_i = self._create_card("PV CELL CURRENT", "0.0 A", "⚡", COLOR_WARNING)
        self.card_pv_p = self._create_card("PV GENERATION POWER", "0.0 W", "💡", COLOR_PRIMARY_BLUE)
        self.card_pv_e = self._create_card("DAILY ENERGY HARVEST", "0.0 Wh", "🏆", COLOR_SUCCESS)

        self.card_mot_v = self._create_card("MOTOR VOLTAGE", "12.0 V", "⚙️", "#64748B")
        self.card_mot_i = self._create_card("MOTOR CURRENT", "0.0 A", "⚡", COLOR_CRITICAL)
        self.card_mot_p = self._create_card("MOTOR DRIVE POWER", "0.0 W", "🔄", COLOR_CRITICAL)
        self.card_mot_state = self._create_card("MOTOR MOTION STATE", "IDLE", "🏎️", COLOR_CYAN)

        top_grid.addWidget(self.card_pv_v, 0, 0)
        top_grid.addWidget(self.card_pv_i, 0, 1)
        top_grid.addWidget(self.card_pv_p, 0, 2)
        top_grid.addWidget(self.card_pv_e, 0, 3)

        top_grid.addWidget(self.card_mot_v, 1, 0)
        top_grid.addWidget(self.card_mot_i, 1, 1)
        top_grid.addWidget(self.card_mot_p, 1, 2)
        top_grid.addWidget(self.card_mot_state, 1, 3)

        layout.addLayout(top_grid)

        # 2. Real-time Power Chart
        chart_card = QFrame()
        chart_card.setObjectName("cardFrame")
        cl = QVBoxLayout(chart_card)
        cl.setContentsMargins(18, 16, 18, 16)
        cl.setSpacing(10)

        cl_title = QLabel("REAL-TIME POWER DYNAMICS (PV GENERATION VS DRIVE MOTOR CONSUMPTION)")
        cl_title.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        cl.addWidget(cl_title)

        pg.setConfigOption("background", "#FFFFFF")
        pg.setConfigOption("foreground", COLOR_SECONDARY_TEXT)

        self.plot = pg.PlotWidget()
        self.plot.showGrid(x=True, y=True, alpha=0.3)
        self.plot.setLabel("left", "Power", units="W")
        self.plot.setLabel("bottom", "Time (seconds)")
        self.plot.addLegend()

        self.pv_curve = self.plot.plot(pen=pg.mkPen(color=COLOR_PRIMARY_BLUE, width=2.5), name="PV Generation Power (W)")
        self.mot_curve = self.plot.plot(pen=pg.mkPen(color=COLOR_CRITICAL, width=2.0), name="Motor Actuator Power (W)")

        self.pv_history = []
        self.mot_history = []

        cl.addWidget(self.plot)
        layout.addWidget(chart_card)

        scroll.setWidget(container)
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(scroll)

        signals.tracker_data_updated.connect(self.update_data)

    def _create_card(self, title: str, val: str, icon: str, color: str) -> QFrame:
        f = QFrame()
        f.setObjectName("cardFrame")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(16, 14, 16, 14)
        vl.setSpacing(6)

        hl = QHBoxLayout()
        ic = QLabel(icon)
        ic.setStyleSheet(f"font-size: 16px; background-color: {color}15; border-radius: 6px; padding: 4px;")
        t = QLabel(title)
        t.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        hl.addWidget(ic)
        hl.addWidget(t)
        hl.addStretch()
        vl.addLayout(hl)

        v = QLabel(val)
        v.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {COLOR_MAIN_TEXT};")
        f.val_lbl = v
        vl.addWidget(v)
        return f

    @Slot(object)
    def update_data(self, data: TrackerData):
        self.card_pv_v.val_lbl.setText(f"{data.pv_cell_voltage:.1f} V")
        self.card_pv_i.val_lbl.setText(f"{data.pv_cell_current:.2f} A")
        self.card_pv_p.val_lbl.setText(f"{data.pv_power:.1f} W")
        self.card_pv_e.val_lbl.setText(f"{data.daily_energy_wh:.1f} Wh")

        self.card_mot_v.val_lbl.setText(f"{data.motor_voltage:.1f} V")
        self.card_mot_i.val_lbl.setText(f"{data.motor_current:.2f} A")
        mot_p = data.motor_voltage * data.motor_current
        self.card_mot_p.val_lbl.setText(f"{mot_p:.1f} W")
        self.card_mot_state.val_lbl.setText(data.motor_state)

        # Update curves
        self.pv_history.append(data.pv_power)
        self.mot_history.append(mot_p)
        if len(self.pv_history) > 60:
            self.pv_history.pop(0)
            self.mot_history.pop(0)

        self.pv_curve.setData(self.pv_history)
        self.mot_curve.setData(self.mot_history)
