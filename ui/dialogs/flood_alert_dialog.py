"""Flood Hazard Emergency Modal Dialog for SolarTracker V2."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
)


class FloodAlertDialog(QDialog):
    """
    Emergency Modal Dialog that appears automatically when incoming hardware telemetry
    detects active physical water sensor trigger (11th float field in DATA- frame == 1.0).
    """

    def __init__(self, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle("CRITICAL ALERT: Physical Flood Detected!")
        self.setFixedSize(500, 280)
        self.setStyleSheet("""
            QDialog {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 #1E1B4B, stop:1 #0F172A);
                border: 2px solid #EF4444;
                border-radius: 14px;
            }
            QLabel {
                color: #F8FAFC;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QPushButton#ackBtn {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #EF4444, stop:1 #DC2626);
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 10px 24px;
                font-weight: 800;
                font-size: 13px;
                letter-spacing: 0.5px;
            }
            QPushButton#ackBtn:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #DC2626, stop:1 #B91C1C);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(14)

        # Header with emergency icon
        hdr_row = QHBoxLayout()
        icon = QLabel("🌊🚨")
        icon.setStyleSheet("font-size: 32px;")
        hdr_row.addWidget(icon)

        title_box = QVBoxLayout()
        title = QLabel("PHYSICAL FLOOD HAZARD ACTIVE")
        title.setStyleSheet("font-size: 16px; font-weight: 900; color: #EF4444; letter-spacing: 0.8px;")
        sub = QLabel("Hardware Transducer Probe Field 11 = 1.0")
        sub.setStyleSheet("font-size: 11px; font-weight: 700; color: #FCA5A5;")
        title_box.addWidget(title)
        title_box.addWidget(sub)
        hdr_row.addLayout(title_box, 1)
        layout.addLayout(hdr_row)

        # Message box
        msg_frame = QFrame()
        msg_frame.setStyleSheet("background-color: rgba(239, 68, 68, 0.15); border: 1px solid rgba(239, 68, 68, 0.35); border-radius: 8px; padding: 12px;")
        mf_layout = QVBoxLayout(msg_frame)
        msg_lbl = QLabel(message)
        msg_lbl.setWordWrap(True)
        msg_lbl.setStyleSheet("color: #FEE2E2; font-size: 12px; font-weight: 600; line-height: 1.4;")
        mf_layout.addWidget(msg_lbl)
        layout.addWidget(msg_frame)

        # Action row
        layout.addStretch()
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.ack_btn = QPushButton("Acknowledge Hazard")
        self.ack_btn.setObjectName("ackBtn")
        self.ack_btn.clicked.connect(self.accept)
        btn_row.addWidget(self.ack_btn)

        layout.addLayout(btn_row)
