"""Sliding banner for real-time alarm notifications."""

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton
from models.alarm_model import AlarmModel
from core.constants import COLOR_CRITICAL, COLOR_WARNING, COLOR_SUCCESS
from core.signals import signals


class AlarmBanner(QFrame):
    """Notification bar displayed across the top of the dashboard for urgent alarms."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.current_alarm_id = None
        self.setFixedHeight(44)
        self.hide()

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 4, 16, 4)
        layout.setSpacing(12)

        self.icon_label = QLabel("⚠️")
        self.icon_label.setStyleSheet("font-size: 16px;")

        self.title_label = QLabel("Alarm Title")
        self.title_label.setStyleSheet("font-weight: 700; font-size: 13px; color: #FFFFFF;")

        self.desc_label = QLabel("Alarm Description details...")
        self.desc_label.setStyleSheet("font-size: 12px; color: #FEE2E2;")

        layout.addWidget(self.icon_label)
        layout.addWidget(self.title_label)
        layout.addWidget(self.desc_label, 1)

        self.ack_btn = QPushButton("Acknowledge")
        self.ack_btn.setFixedHeight(28)
        self.ack_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(255, 255, 255, 0.25);
                color: #FFFFFF;
                border: 1px solid rgba(255, 255, 255, 0.4);
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: 600;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.4);
            }
        """)
        self.ack_btn.clicked.connect(self._on_acknowledge)
        layout.addWidget(self.ack_btn)

        signals.alarm_triggered.connect(self.display_alarm)
        signals.alarm_cleared.connect(self._on_alarm_cleared)

    def display_alarm(self, alarm: AlarmModel):
        self.current_alarm_id = alarm.id
        self.title_label.setText(alarm.title)
        self.desc_label.setText(f"{alarm.description} ({alarm.value} {alarm.unit})")

        is_crit = "CRITICAL" in str(alarm.severity)
        bg = COLOR_CRITICAL if is_crit else COLOR_WARNING
        self.setStyleSheet(f"""
            AlarmBanner {{
                background-color: {bg};
                border-bottom: 2px solid rgba(0, 0, 0, 0.15);
                border-radius: 0px;
            }}
        """)
        self.show()

    def _on_acknowledge(self):
        if self.current_alarm_id:
            signals.alarm_acknowledged.emit(self.current_alarm_id)
        self.hide()

    def _on_alarm_cleared(self, alarm_id: str):
        if self.current_alarm_id == alarm_id:
            self.hide()
