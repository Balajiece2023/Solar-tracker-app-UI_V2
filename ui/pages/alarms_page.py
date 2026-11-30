"""Event and Alarm Logs Page with real-time alerting and audit trail."""

from datetime import datetime
from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QColor, QFont
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QFrame,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QTabWidget,
)
from database.repositories.alarm_repository import alarm_repo
from services.alarm_service import alarm_service
from models.alarm_model import AlarmModel
from core.constants import (
    COLOR_PRIMARY_BLUE,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_SUCCESS,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    COLOR_CARD_BORDER,
)
from core.signals import signals


class AlarmsPage(QWidget):
    """
    Alarm Management and Event Audit Log:
    - Active alarms banner/list
    - Historical alarms table with severity filters
    - Event log records
    - Acknowledge and Clear actions
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(16)

        # Tab widget for Alarms vs System Events
        self.tabs = QTabWidget()

        # Tab 1: Alarms
        alarms_widget = QWidget()
        al = QVBoxLayout(alarms_widget)
        al.setContentsMargins(12, 12, 12, 12)
        al.setSpacing(12)

        # Header action bar
        hdr = QHBoxLayout()
        self.active_count_lbl = QLabel("Active Alarms: 0")
        self.active_count_lbl.setStyleSheet(f"font-size: 14px; font-weight: 800; color: {COLOR_CRITICAL};")
        hdr.addWidget(self.active_count_lbl)
        hdr.addStretch()

        self.ack_all_btn = QPushButton("Acknowledge All Alarms")
        self.ack_all_btn.setObjectName("secondaryButton")
        self.ack_all_btn.clicked.connect(self._acknowledge_all)
        hdr.addWidget(self.ack_all_btn)

        self.refresh_btn = QPushButton("🔄 Refresh Alarms")
        self.refresh_btn.setObjectName("secondaryButton")
        self.refresh_btn.clicked.connect(self.load_alarms)
        hdr.addWidget(self.refresh_btn)
        al.addLayout(hdr)

        # Table
        self.table = QTableWidget()
        self.table.setColumnCount(7)
        self.table.setHorizontalHeaderLabels([
            "Timestamp", "Severity", "Alarm Title", "Measured Value", "Threshold Limit", "Acknowledged", "Status"
        ])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setAlternatingRowColors(True)
        al.addWidget(self.table)

        self.tabs.addTab(alarms_widget, "🚨 Alarms & Alerts")

        # Tab 2: System Event Logs
        events_widget = QWidget()
        el = QVBoxLayout(events_widget)
        el.setContentsMargins(12, 12, 12, 12)
        el.setSpacing(12)

        ehdr = QHBoxLayout()
        ehdr.addWidget(QLabel("SYSTEM AUDIT TRAIL LOGS"))
        ehdr.addStretch()
        self.refresh_events_btn = QPushButton("🔄 Refresh Events")
        self.refresh_events_btn.setObjectName("secondaryButton")
        self.refresh_events_btn.clicked.connect(self.load_events)
        ehdr.addWidget(self.refresh_events_btn)
        el.addLayout(ehdr)

        self.events_table = QTableWidget()
        self.events_table.setColumnCount(4)
        self.events_table.setHorizontalHeaderLabels(["Timestamp", "Level", "Category", "Event Description"])
        self.events_table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.events_table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.events_table.setSelectionBehavior(QTableWidget.SelectRows)
        el.addWidget(self.events_table)

        self.tabs.addTab(events_widget, "📋 System Event Logs")

        layout.addWidget(self.tabs)

        # Connect signals
        signals.alarm_triggered.connect(self._on_alarm_triggered)
        signals.alarm_cleared.connect(self._on_alarm_cleared)

        self.load_alarms()
        self.load_events()

    def load_alarms(self):
        records = alarm_repo.get_all_alarms(limit=100)
        self.table.setRowCount(len(records))

        active_count = 0
        for row, r in enumerate(records):
            if not r.cleared:
                active_count += 1

            ts_item = QTableWidgetItem(r.timestamp.strftime("%Y-%m-%d %H:%M:%S"))
            
            # Severity pill
            sev_item = QTableWidgetItem(f" {r.severity} ")
            if "CRITICAL" in r.severity:
                sev_item.setForeground(Qt.white)
                sev_item.setBackground(QColor(COLOR_CRITICAL))
            elif "WARNING" in r.severity:
                sev_item.setForeground(Qt.black)
                sev_item.setBackground(QColor(COLOR_WARNING))
            else:
                sev_item.setForeground(Qt.white)
                sev_item.setBackground(QColor(COLOR_PRIMARY_BLUE))

            title_item = QTableWidgetItem(r.title)
            val_item = QTableWidgetItem(f"{r.value:.2f} {r.unit}")
            thresh_item = QTableWidgetItem(f"{r.threshold:.2f} {r.unit}")
            ack_item = QTableWidgetItem("Yes" if r.acknowledged else "Pending Ack")
            status_item = QTableWidgetItem("Resolved" if r.cleared else "ACTIVE")
            if not r.cleared:
                status_item.setForeground(QColor(COLOR_CRITICAL))

            self.table.setItem(row, 0, ts_item)
            self.table.setItem(row, 1, sev_item)
            self.table.setItem(row, 2, title_item)
            self.table.setItem(row, 3, val_item)
            self.table.setItem(row, 4, thresh_item)
            self.table.setItem(row, 5, ack_item)
            self.table.setItem(row, 6, status_item)

        self.active_count_lbl.setText(f"Active Alarms: {active_count}")

    def load_events(self):
        events = alarm_repo.get_events(limit=100)
        self.events_table.setRowCount(len(events))
        for row, e in enumerate(events):
            self.events_table.setItem(row, 0, QTableWidgetItem(e.timestamp.strftime("%Y-%m-%d %H:%M:%S")))
            self.events_table.setItem(row, 1, QTableWidgetItem(e.level))
            self.events_table.setItem(row, 2, QTableWidgetItem(e.category))
            self.events_table.setItem(row, 3, QTableWidgetItem(e.message))

    def _acknowledge_all(self):
        for code, alarm in list(alarm_service.active_alarms.items()):
            signals.alarm_acknowledged.emit(alarm.id)
        self.load_alarms()

    @Slot(object)
    def _on_alarm_triggered(self, alarm: AlarmModel):
        self.load_alarms()

    @Slot(str)
    def _on_alarm_cleared(self, alarm_id: str):
        self.load_alarms()
