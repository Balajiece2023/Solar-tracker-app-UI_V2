"""Historical Analytics Page with PyQtGraph visualization, filtering, and data export."""

import os
from datetime import datetime, timedelta
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QPushButton,
    QComboBox,
    QFileDialog,
    QMessageBox,
    QCheckBox,
)
import pyqtgraph as pg
import pandas as pd
import numpy as np
from database.repositories.tracker_repository import tracker_repo
from database.repositories.weather_repository import weather_repo
from services.analytics_service import analytics_service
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


class AnalyticsPage(QWidget):
    """
    Historical Analytics page:
    - Filters: Last 1 hour, Last 6 hours, Last 24 hours, Last 7 days
    - PyQtGraph multi-trace visualization
    - Parameter toggles (Angle, Voltage, SOC, Power, Temp, Wind)
    - Export data to CSV / Excel
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(14)

        # 1. Top Controls Bar Card
        control_card = QFrame()
        control_card.setObjectName("cardFrame")
        cl = QHBoxLayout(control_card)
        cl.setContentsMargins(18, 12, 18, 12)
        cl.setSpacing(16)

        # Time Filter Combo
        cl.addWidget(QLabel("Time Range Filter:"))
        self.range_combo = QComboBox()
        self.range_combo.addItems([
            "Last 1 Hour",
            "Last 6 Hours",
            "Last 24 Hours",
            "Last 7 Days",
        ])
        self.range_combo.setCurrentIndex(2)  # Default 24h
        self.range_combo.currentIndexChanged.connect(self.load_data)
        cl.addWidget(self.range_combo)

        cl.addSpacing(12)

        # Parameter checkboxes
        cl.addWidget(QLabel("Display Traces:"))
        self.chk_angle = QCheckBox("Tracker Angle (°)")
        self.chk_angle.setChecked(True)
        self.chk_angle.stateChanged.connect(self.update_plot_traces)
        cl.addWidget(self.chk_angle)

        self.chk_battery = QCheckBox("Battery Voltage & SOC")
        self.chk_battery.setChecked(True)
        self.chk_battery.stateChanged.connect(self.update_plot_traces)
        cl.addWidget(self.chk_battery)

        self.chk_pv = QCheckBox("PV Power (W)")
        self.chk_pv.setChecked(True)
        self.chk_pv.stateChanged.connect(self.update_plot_traces)
        cl.addWidget(self.chk_pv)

        self.chk_weather = QCheckBox("Ambient Temp (°C)")
        self.chk_weather.setChecked(False)
        self.chk_weather.stateChanged.connect(self.update_plot_traces)
        cl.addWidget(self.chk_weather)

        cl.addStretch()

        # Refresh & Export Buttons
        self.refresh_btn = QPushButton("🔄 Refresh")
        self.refresh_btn.setObjectName("secondaryButton")
        self.refresh_btn.clicked.connect(self.load_data)
        cl.addWidget(self.refresh_btn)

        self.export_btn = QPushButton("📥 Export to CSV")
        self.export_btn.clicked.connect(self.export_data)
        cl.addWidget(self.export_btn)

        layout.addWidget(control_card)

        # 2. Main PyQtGraph Historical Plot
        plot_card = QFrame()
        plot_card.setObjectName("cardFrame")
        pl = QVBoxLayout(plot_card)
        pl.setContentsMargins(16, 14, 16, 14)

        pg.setConfigOption("background", "#FFFFFF")
        pg.setConfigOption("foreground", COLOR_SECONDARY_TEXT)
        pg.setConfigOption("antialias", True)

        self.plot_widget = pg.PlotWidget()
        self.plot_widget.showGrid(x=True, y=True, alpha=0.35)
        self.plot_widget.setLabel("bottom", "Time / Samples")
        self.plot_widget.addLegend(offset=(20, 20))

        # Curves
        self.curve_cur_angle = self.plot_widget.plot(pen=pg.mkPen(color=COLOR_PRIMARY_BLUE, width=2.0), name="Current Angle (°)")
        self.curve_tgt_angle = self.plot_widget.plot(pen=pg.mkPen(color=COLOR_CYAN, width=1.5, style=Qt.DashLine), name="Target Angle (°)")
        self.curve_bat_volt = self.plot_widget.plot(pen=pg.mkPen(color="#8B5CF6", width=2.0), name="Battery Voltage (V)")
        self.curve_bat_soc = self.plot_widget.plot(pen=pg.mkPen(color=COLOR_SUCCESS, width=2.0), name="Battery SOC (%)")
        self.curve_pv_power = self.plot_widget.plot(pen=pg.mkPen(color="#F59E0B", width=2.2), name="PV Generation Power (W)")
        self.curve_temp = self.plot_widget.plot(pen=pg.mkPen(color=COLOR_CRITICAL, width=1.8), name="Ambient Temp (°C)")

        pl.addWidget(self.plot_widget)
        layout.addWidget(plot_card, 1)

        # 3. Summary Aggregate Metrics
        summary_card = QFrame()
        summary_card.setObjectName("cardFrame")
        sl = QHBoxLayout(summary_card)
        sl.setContentsMargins(20, 12, 20, 12)
        sl.setSpacing(24)

        self.sum_peak_pv = self._create_summary_pill("Peak PV Power", "0.0 W", COLOR_PRIMARY_BLUE)
        self.sum_avg_volt = self._create_summary_pill("Avg Battery Voltage", "0.0 V", "#8B5CF6")
        self.sum_min_soc = self._create_summary_pill("Min Battery SOC", "0.0%", COLOR_WARNING)
        self.sum_max_temp = self._create_summary_pill("Max Temperature", "0.0°C", COLOR_CRITICAL)
        self.sum_max_wind = self._create_summary_pill("Peak Wind Gust", "0.0 km/h", COLOR_CYAN)

        sl.addWidget(self.sum_peak_pv)
        sl.addWidget(self.sum_avg_volt)
        sl.addWidget(self.sum_min_soc)
        sl.addWidget(self.sum_max_temp)
        sl.addWidget(self.sum_max_wind)

        layout.addWidget(summary_card)

        self._cached_tracker_df = pd.DataFrame()
        self._cached_weather_df = pd.DataFrame()

        self.load_data()

    def _create_summary_pill(self, label: str, val: str, color: str) -> QFrame:
        f = QFrame()
        f.setStyleSheet("background-color: #F8FAFC; border-radius: 8px; padding: 6px 14px;")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(0, 0, 0, 0)
        vl.setSpacing(2)
        lbl = QLabel(label)
        lbl.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {COLOR_SECONDARY_TEXT}; text-transform: uppercase;")
        v = QLabel(val)
        v.setStyleSheet(f"font-size: 15px; font-weight: 800; color: {color};")
        f.v = v
        vl.addWidget(lbl)
        vl.addWidget(v)
        return f

    def get_selected_hours(self) -> float:
        idx = self.range_combo.currentIndex()
        if idx == 0:
            return 1.0
        elif idx == 1:
            return 6.0
        elif idx == 2:
            return 24.0
        elif idx == 3:
            return 168.0  # 7 days
        return 24.0

    def load_data(self):
        hours = self.get_selected_hours()
        self._cached_tracker_df = tracker_repo.get_history(hours=hours, max_points=1200)
        self._cached_weather_df = weather_repo.get_history(hours=hours, max_points=1200)

        # Update summary metrics
        metrics = analytics_service.calculate_summary_metrics(hours=hours)
        self.sum_peak_pv.v.setText(f"{metrics['peak_pv_power']:.1f} W")
        self.sum_avg_volt.v.setText(f"{metrics['avg_battery_voltage']:.2f} V")
        self.sum_min_soc.v.setText(f"{metrics['min_soc']:.1f}%")
        self.sum_max_temp.v.setText(f"{metrics['max_temp']:.1f}°C")
        self.sum_max_wind.v.setText(f"{metrics['max_wind_gust']:.1f} km/h")

        self.update_plot_traces()

    def update_plot_traces(self):
        # Tracker curves
        if not self._cached_tracker_df.empty:
            df = self._cached_tracker_df
            x = np.arange(len(df))

            if self.chk_angle.isChecked():
                self.curve_cur_angle.setData(x, df["current_angle"].values)
                self.curve_tgt_angle.setData(x, df["target_angle"].values)
                self.curve_cur_angle.show()
                self.curve_tgt_angle.show()
            else:
                self.curve_cur_angle.hide()
                self.curve_tgt_angle.hide()

            if self.chk_battery.isChecked():
                self.curve_bat_volt.setData(x, df["battery_voltage"].values)
                self.curve_bat_soc.setData(x, df["battery_soc"].values)
                self.curve_bat_volt.show()
                self.curve_bat_soc.show()
            else:
                self.curve_bat_volt.hide()
                self.curve_bat_soc.hide()

            if self.chk_pv.isChecked():
                self.curve_pv_power.setData(x, df["pv_power"].values)
                self.curve_pv_power.show()
            else:
                self.curve_pv_power.hide()

        # Weather curves
        if not self._cached_weather_df.empty and self.chk_weather.isChecked():
            df_w = self._cached_weather_df
            x_w = np.arange(len(df_w))
            self.curve_temp.setData(x_w, df_w["temperature"].values)
            self.curve_temp.show()
        else:
            self.curve_temp.hide()

    def export_data(self):
        if self._cached_tracker_df.empty and self._cached_weather_df.empty:
            QMessageBox.information(self, "Export", "No historical records to export.")
            return

        file_path, _ = QFileDialog.getSaveFileName(
            self,
            "Export SolarTracker Analytics",
            f"solartracker_export_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            "CSV Files (*.csv)"
        )

        if not file_path:
            return

        try:
            if not self._cached_tracker_df.empty:
                self._cached_tracker_df.to_csv(file_path, index=False)
            elif not self._cached_weather_df.empty:
                self._cached_weather_df.to_csv(file_path, index=False)
            QMessageBox.information(self, "Export Success", f"Successfully exported analytics to:\n{file_path}")
        except Exception as e:
            QMessageBox.critical(self, "Export Failed", f"Could not write file: {e}")
