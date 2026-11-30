"""Position Modes Configuration Modal Dialog for SolarTracker V2."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
    QFrame,
)
from services.auth_service import auth_service
from services.weather_mode_service import weather_mode_service


class PositionModesConfigDialog(QDialog):
    """
    Modal configuration dialog allowing Administrator to customize and calibrate
    the TX commands dispatched for EAST, WEST, and FLAT positions.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Calibrated Position Modes Configuration")
        self.resize(520, 440)
        self.setMinimumSize(480, 380)
        self.setStyleSheet("""
            QDialog {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 12px;
            }
            QLabel {
                color: #F8FAFC;
                font-family: 'Segoe UI', Arial, sans-serif;
            }
            QLineEdit {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 8px 12px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 700;
            }
            QLineEdit:focus {
                border-color: #0284C7;
                background-color: #0B132B;
            }
            QLineEdit:disabled {
                background-color: #0F172A;
                color: #64748B;
                border-color: #334155;
            }
            QPushButton#saveBtn {
                background-color: #0284C7;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 700;
                font-size: 12px;
            }
            QPushButton#saveBtn:hover {
                background-color: #0369A1;
            }
            QPushButton#saveBtn:disabled {
                background-color: #334155;
                color: #64748B;
            }
            QPushButton#cancelBtn {
                background-color: transparent;
                color: #94A3B8;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 12px;
            }
            QPushButton#cancelBtn:hover {
                background-color: #1E293B;
                color: #FFFFFF;
            }
            QPushButton#testBtn {
                background-color: #1E293B;
                color: #F59E0B;
                border: 1px solid #F59E0B40;
                border-radius: 6px;
                padding: 6px 10px;
                font-weight: 700;
                font-size: 11px;
            }
            QPushButton#testBtn:hover {
                background-color: #F59E0B20;
            }
            QPushButton#testBtn:disabled {
                color: #64748B;
                border-color: #334155;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 20)
        layout.setSpacing(14)

        # Header Title
        title_box = QHBoxLayout()
        title = QLabel("📍 Calibrated Position TX Commands")
        title.setStyleSheet("font-size: 15px; font-weight: 800; color: #38BDF8;")
        title_box.addWidget(title)
        title_box.addStretch()

        is_admin = auth_service.is_admin()
        auth_badge = QLabel("🛡️ Admin (Editable)" if is_admin else "🔒 View-Only")
        auth_badge.setStyleSheet(
            "font-size: 11px; font-weight: 700; padding: 3px 8px; border-radius: 4px; "
            + ("background: #0284C720; color: #38BDF8; border: 1px solid #0284C7;" if is_admin else "background: #F59E0B20; color: #F59E0B; border: 1px solid #F59E0B;")
        )
        title_box.addWidget(auth_badge)
        layout.addLayout(title_box)

        desc = QLabel("Configure the exact hardware Ethernet TCP command strings dispatched when activating East, West, and Flat preset positions:")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 11px; line-height: 1.4;")
        layout.addWidget(desc)

        # Position inputs
        pos_cfg = weather_mode_service.get_position_modes()

        # 1. East Mode
        layout.addWidget(QLabel("🌅 EAST Position Command (Calibrated -45° East):"))
        r_east = QHBoxLayout()
        self.east_input = QLineEdit(pos_cfg.get("east_tx", "SETANG-50"))
        self.east_input.setEnabled(is_admin)
        r_east.addWidget(self.east_input, 1)
        self.east_test_btn = QPushButton("Test TX")
        self.east_test_btn.setObjectName("testBtn")
        self.east_test_btn.setEnabled(is_admin)
        self.east_test_btn.clicked.connect(lambda: weather_mode_service.send_tx_command(self.east_input.text()))
        r_east.addWidget(self.east_test_btn)
        layout.addLayout(r_east)

        # 2. Flat Mode
        layout.addWidget(QLabel("☀️ FLAT / ZENITH Position Command (Calibrated 0° Stow):"))
        r_flat = QHBoxLayout()
        self.flat_input = QLineEdit(pos_cfg.get("flat_tx", "SETANG-95"))
        self.flat_input.setEnabled(is_admin)
        r_flat.addWidget(self.flat_input, 1)
        self.flat_test_btn = QPushButton("Test TX")
        self.flat_test_btn.setObjectName("testBtn")
        self.flat_test_btn.setEnabled(is_admin)
        self.flat_test_btn.clicked.connect(lambda: weather_mode_service.send_tx_command(self.flat_input.text()))
        r_flat.addWidget(self.flat_test_btn)
        layout.addLayout(r_flat)

        # 3. West Mode
        layout.addWidget(QLabel("🌇 WEST Position Command (Calibrated +45° West):"))
        r_west = QHBoxLayout()
        self.west_input = QLineEdit(pos_cfg.get("west_tx", "SETANG-140"))
        self.west_input.setEnabled(is_admin)
        r_west.addWidget(self.west_input, 1)
        self.west_test_btn = QPushButton("Test TX")
        self.west_test_btn.setObjectName("testBtn")
        self.west_test_btn.setEnabled(is_admin)
        self.west_test_btn.clicked.connect(lambda: weather_mode_service.send_tx_command(self.west_input.text()))
        r_west.addWidget(self.west_test_btn)
        layout.addLayout(r_west)

        # Buttons row
        layout.addStretch()
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.cancel_btn = QPushButton("Close")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("💾 Save Position Commands")
        self.save_btn.setObjectName("saveBtn")
        self.save_btn.setEnabled(is_admin)
        self.save_btn.clicked.connect(self._save)
        btn_row.addWidget(self.save_btn)

        layout.addLayout(btn_row)

    def _save(self):
        e = self.east_input.text().strip()
        w = self.west_input.text().strip()
        f = self.flat_input.text().strip()
        if not (e and w and f):
            QMessageBox.warning(self, "Invalid Inputs", "Position TX commands cannot be empty.")
            return

        success = weather_mode_service.update_position_modes(east_tx=e, west_tx=w, flat_tx=f)
        if success:
            QMessageBox.information(self, "Configuration Saved", "Position TX commands successfully persisted.")
            self.accept()
        else:
            QMessageBox.critical(self, "Save Failed", "Failed to persist configuration to disk.")
