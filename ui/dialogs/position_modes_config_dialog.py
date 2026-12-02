"""Position Modes Configuration Modal Dialog for SolarTracker V2 (in calibrated degrees)."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QDoubleSpinBox,
    QPushButton,
    QMessageBox,
)
from services.auth_service import auth_service
from services.weather_mode_service import weather_mode_service


class PositionModesConfigDialog(QDialog):
    """
    Modal configuration dialog allowing Administrator to customize EAST, WEST, and FLAT
    preset angles in degrees (-60° to +60°), automatically converting to SETANG-<raw>.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Position Preset Angles Configuration")
        self.resize(500, 420)
        self.setMinimumSize(460, 360)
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
            QDoubleSpinBox {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 8px 12px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 700;
            }
            QDoubleSpinBox:focus {
                border-color: #0284C7;
                background-color: #0B132B;
            }
            QDoubleSpinBox:disabled {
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
                padding: 6px 12px;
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

        title_box = QHBoxLayout()
        title = QLabel("📍 Position Preset Angles (°)")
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

        desc = QLabel("Set the target panel angles in degrees for East, Flat, and West quick positioning buttons:")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 11px; line-height: 1.4;")
        layout.addWidget(desc)

        pos_cfg = weather_mode_service.get_position_modes()

        # 1. East Mode
        layout.addWidget(QLabel("🌅 EAST Position Angle (-60° to +60°):"))
        r_east = QHBoxLayout()
        self.east_spin = QDoubleSpinBox()
        self.east_spin.setRange(-60.0, 60.0)
        self.east_spin.setSingleStep(5.0)
        self.east_spin.setDecimals(1)
        self.east_spin.setSuffix(" °")
        self.east_spin.setValue(weather_mode_service.setang_to_degree(pos_cfg.get("east_tx", "SETANG-50"), -45.0))
        self.east_spin.setEnabled(is_admin)
        r_east.addWidget(self.east_spin, 1)
        self.east_test_btn = QPushButton("Apply")
        self.east_test_btn.setObjectName("testBtn")
        self.east_test_btn.setEnabled(is_admin)
        self.east_test_btn.clicked.connect(lambda: weather_mode_service.send_angle_command(self.east_spin.value()))
        r_east.addWidget(self.east_test_btn)
        layout.addLayout(r_east)

        # 2. Flat Mode
        layout.addWidget(QLabel("☀️ FLAT / Zenith Position Angle (-60° to +60°):"))
        r_flat = QHBoxLayout()
        self.flat_spin = QDoubleSpinBox()
        self.flat_spin.setRange(-60.0, 60.0)
        self.flat_spin.setSingleStep(5.0)
        self.flat_spin.setDecimals(1)
        self.flat_spin.setSuffix(" °")
        self.flat_spin.setValue(weather_mode_service.setang_to_degree(pos_cfg.get("flat_tx", "SETANG-95"), 0.0))
        self.flat_spin.setEnabled(is_admin)
        r_flat.addWidget(self.flat_spin, 1)
        self.flat_test_btn = QPushButton("Apply")
        self.flat_test_btn.setObjectName("testBtn")
        self.flat_test_btn.setEnabled(is_admin)
        self.flat_test_btn.clicked.connect(lambda: weather_mode_service.send_angle_command(self.flat_spin.value()))
        r_flat.addWidget(self.flat_test_btn)
        layout.addLayout(r_flat)

        # 3. West Mode
        layout.addWidget(QLabel("🌇 WEST Position Angle (-60° to +60°):"))
        r_west = QHBoxLayout()
        self.west_spin = QDoubleSpinBox()
        self.west_spin.setRange(-60.0, 60.0)
        self.west_spin.setSingleStep(5.0)
        self.west_spin.setDecimals(1)
        self.west_spin.setSuffix(" °")
        self.west_spin.setValue(weather_mode_service.setang_to_degree(pos_cfg.get("west_tx", "SETANG-140"), 45.0))
        self.west_spin.setEnabled(is_admin)
        r_west.addWidget(self.west_spin, 1)
        self.west_test_btn = QPushButton("Apply")
        self.west_test_btn.setObjectName("testBtn")
        self.west_test_btn.setEnabled(is_admin)
        self.west_test_btn.clicked.connect(lambda: weather_mode_service.send_angle_command(self.west_spin.value()))
        r_west.addWidget(self.west_test_btn)
        layout.addLayout(r_west)

        layout.addStretch()
        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.cancel_btn = QPushButton("Close")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("💾 Save Angles")
        self.save_btn.setObjectName("saveBtn")
        self.save_btn.setEnabled(is_admin)
        self.save_btn.clicked.connect(self._save)
        btn_row.addWidget(self.save_btn)

        layout.addLayout(btn_row)

    def _save(self):
        e = weather_mode_service.degree_to_setang(self.east_spin.value())
        w = weather_mode_service.degree_to_setang(self.west_spin.value())
        f = weather_mode_service.degree_to_setang(self.flat_spin.value())

        success = weather_mode_service.update_position_modes(east_tx=e, west_tx=w, flat_tx=f)
        if success:
            QMessageBox.information(self, "Settings Saved", "Position angles successfully saved.")
            self.accept()
        else:
            QMessageBox.critical(self, "Save Failed", "Failed to persist configuration to disk.")
