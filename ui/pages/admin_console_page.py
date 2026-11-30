"""Admin Console & Communication Page for SolarTracker V2."""

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QStackedLayout,
    QFrame,
    QMessageBox,
)
from services.auth_service import auth_service
from ui.pages.communication_page import CommunicationPage
from ui.themes.theme_manager import theme_manager


class AdminConsolePage(QWidget):
    """
    Dedicated Administrator Engineering Console.
    Replaces raw communication page in navigation:
    - Non-admin users see an elegant Frosted Gatekeeper view requiring administrator authentication.
    - Authenticated administrators gain full access to live Ethernet socket controls, bidirectional
      packet inspection stream, raw hardware command terminal, and RTC/angle calibration.
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        self.root_layout = QStackedLayout(self)

        # -------------------------------------------------------------
        # View 0: Admin Gatekeeper Screen (Locked)
        # -------------------------------------------------------------
        self.gatekeeper_view = QWidget()
        self._setup_gatekeeper_view()
        self.root_layout.addWidget(self.gatekeeper_view)

        # -------------------------------------------------------------
        # View 1: Unlocked Communication & Diagnostics Console
        # -------------------------------------------------------------
        self.unlocked_view = QWidget()
        self._setup_unlocked_view()
        self.root_layout.addWidget(self.unlocked_view)

        # Connect authentication state listener
        auth_service.role_changed.connect(self._on_role_changed)
        self._update_view()

    def _setup_gatekeeper_view(self):
        layout = QVBoxLayout(self.gatekeeper_view)
        layout.setContentsMargins(40, 40, 40, 40)
        layout.setAlignment(Qt.AlignCenter)

        card = QFrame()
        card.setFixedSize(540, 360)
        card.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:1, stop:0 rgba(15, 23, 42, 0.95), stop:1 rgba(30, 41, 59, 0.90));
                border: 1px solid rgba(56, 189, 248, 0.35);
                border-radius: 16px;
            }
        """)
        cl = QVBoxLayout(card)
        cl.setContentsMargins(36, 32, 36, 32)
        cl.setSpacing(16)
        cl.setAlignment(Qt.AlignCenter)

        icon = QLabel("🔒")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 42px; background: transparent; border: none;")
        cl.addWidget(icon)

        title = QLabel("ADMINISTRATOR CONSOLE RESTRICTED")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 16px; font-weight: 900; color: #38BDF8; letter-spacing: 0.8px; background: transparent; border: none;")
        cl.addWidget(title)

        desc = QLabel(
            "Ethernet socket diagnostics, live hardware packet inspection, raw TX frame execution, "
            "and RTC/angle calibration require administrative security privileges."
        )
        desc.setWordWrap(True)
        desc.setAlignment(Qt.AlignCenter)
        desc.setStyleSheet("color: #94A3B8; font-size: 12px; line-height: 1.5; background: transparent; border: none;")
        cl.addWidget(desc)

        self.pass_input = QLineEdit()
        self.pass_input.setEchoMode(QLineEdit.EchoMode.Password)
        self.pass_input.setPlaceholderText("Enter Admin Password (e.g. Universal123)")
        self.pass_input.setStyleSheet("""
            QLineEdit {
                background-color: #0F172A;
                border: 1px solid #475569;
                border-radius: 8px;
                padding: 10px 14px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 700;
            }
            QLineEdit:focus {
                border-color: #0284C7;
            }
        """)
        self.pass_input.returnPressed.connect(self._attempt_login)
        cl.addWidget(self.pass_input)

        self.login_btn = QPushButton("🛡️ Authenticate as Administrator")
        self.login_btn.setCursor(Qt.PointingHandCursor)
        self.login_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #06B6D4);
                color: #FFFFFF;
                font-weight: 800;
                font-size: 13px;
                border: none;
                border-radius: 8px;
                padding: 10px 20px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369A1, stop:1 #0891B2);
            }
        """)
        self.login_btn.clicked.connect(self._attempt_login)
        cl.addWidget(self.login_btn)

        layout.addWidget(card)

    def _setup_unlocked_view(self):
        layout = QVBoxLayout(self.unlocked_view)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Header admin indicator strip
        self.admin_strip = QFrame()
        self.admin_strip.setFixedHeight(42)
        self.admin_strip.setStyleSheet("""
            QFrame {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0F172A, stop:1 #1E293B);
                border-bottom: 1px solid #0284C7;
                padding: 4px 16px;
            }
        """)
        sl = QHBoxLayout(self.admin_strip)
        sl.setContentsMargins(16, 0, 16, 0)

        badge = QLabel("🛡️ ADMINISTRATOR MODE ACTIVE — HARDWARE DIAGNOSTICS & COMMUNICATION")
        badge.setStyleSheet("font-size: 12px; font-weight: 800; color: #38BDF8; letter-spacing: 0.5px;")
        sl.addWidget(badge)
        sl.addStretch()

        logout_btn = QPushButton("🚪 Lock / Logout Admin")
        logout_btn.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #F87171;
                border: 1px solid #EF444450;
                border-radius: 6px;
                padding: 4px 12px;
                font-weight: 700;
                font-size: 11px;
            }
            QPushButton:hover {
                background-color: #EF444420;
                color: #FCA5A5;
            }
        """)
        logout_btn.clicked.connect(auth_service.logout)
        sl.addWidget(logout_btn)

        layout.addWidget(self.admin_strip)

        # Embedded full Communication Page
        self.comm_page = CommunicationPage(self)
        layout.addWidget(self.comm_page, 1)

    def _attempt_login(self):
        pwd = self.pass_input.text()
        if auth_service.login(pwd):
            self.pass_input.clear()
            self._update_view()
        else:
            QMessageBox.warning(self, "Authentication Failed", "Incorrect administrator password.")
            self.pass_input.selectAll()
            self.pass_input.setFocus()

    @Slot(str)
    def _on_role_changed(self, role: str):
        self._update_view()

    def _update_view(self):
        if auth_service.is_admin():
            self.root_layout.setCurrentWidget(self.unlocked_view)
        else:
            self.root_layout.setCurrentWidget(self.gatekeeper_view)
