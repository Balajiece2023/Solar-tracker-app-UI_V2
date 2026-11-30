"""Admin Authentication Modal Dialog for SolarTracker V2."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QMessageBox,
)
from services.auth_service import auth_service


class AdminLoginDialog(QDialog):
    """
    Modern modal dialog for Admin authentication.
    Requires administrator password (default: Universal123 / admin)
    to unlock hardware parameter editing and manual TX operations.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Admin Authentication")
        self.setFixedSize(400, 230)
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
                padding: 10px 14px;
                color: #38BDF8;
                font-size: 14px;
                font-weight: 600;
            }
            QLineEdit:focus {
                border-color: #0284C7;
                background-color: #0F172A;
            }
            QPushButton#loginBtn {
                background-color: #0284C7;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 700;
                font-size: 13px;
            }
            QPushButton#loginBtn:hover {
                background-color: #0369A1;
            }
            QPushButton#cancelBtn {
                background-color: transparent;
                color: #94A3B8;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px 16px;
                font-weight: 600;
                font-size: 13px;
            }
            QPushButton#cancelBtn:hover {
                background-color: #1E293B;
                color: #FFFFFF;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 24, 24, 24)
        layout.setSpacing(14)

        title = QLabel("🔒 Admin Access Verification")
        title.setStyleSheet("font-size: 16px; font-weight: 800; color: #38BDF8;")
        layout.addWidget(title)

        desc = QLabel("Enter administrator password to unlock parameter calibration, RTC synchronization, and hardware commands:")
        desc.setWordWrap(True)
        desc.setStyleSheet("color: #94A3B8; font-size: 12px; line-height: 1.4;")
        layout.addWidget(desc)

        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.setPlaceholderText("Enter Admin Password (e.g. Universal123)")
        self.pass_input.returnPressed.connect(self.attempt_login)
        layout.addWidget(self.pass_input)

        btn_row = QHBoxLayout()
        btn_row.addStretch()

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        self.login_btn = QPushButton("Unlock Admin")
        self.login_btn.setObjectName("loginBtn")
        self.login_btn.clicked.connect(self.attempt_login)
        btn_row.addWidget(self.login_btn)

        layout.addLayout(btn_row)

    def attempt_login(self):
        password = self.pass_input.text().strip()
        if auth_service.login(password):
            self.accept()
        else:
            QMessageBox.warning(self, "Access Denied", "Incorrect administrator password. Please try again.")
            self.pass_input.clear()
            self.pass_input.setFocus()
