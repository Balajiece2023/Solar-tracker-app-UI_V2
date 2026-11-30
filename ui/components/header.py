"""Top header bar with breadcrumb, live clock, status pills, and notifications."""

from datetime import datetime
from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QWidget,
)
from ui.components.status_pill import StatusPill
from core.constants import (
    COLOR_CARD_BG,
    COLOR_CARD_BORDER,
    COLOR_PRIMARY_BLUE,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
    NAV_ITEMS,
)
from core.signals import signals
from ui.themes.theme_manager import theme_manager
from services.auth_service import auth_service, UserRole
from ui.dialogs.admin_login_dialog import AdminLoginDialog
from ui.dialogs.admin_config_dialog import AdminConfigDialog


class Header(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("headerFrame")
        self.setFixedHeight(64)

        self.setStyleSheet(f"""
            QFrame#headerFrame {{
                background-color: {COLOR_CARD_BG};
                border-bottom: 1px solid {COLOR_CARD_BORDER};
            }}
        """)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(20, 10, 20, 10)
        layout.setSpacing(14)

        # Page Title & Breadcrumb
        title_box = QWidget()
        vbox = QHBoxLayout(title_box)
        vbox.setContentsMargins(0, 0, 0, 0)
        vbox.setSpacing(8)

        self.page_title = QLabel("Overview Dashboard")
        self.page_title.setMinimumWidth(220)
        self.page_title.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 800;
            color: {COLOR_MAIN_TEXT};
        """)
        vbox.addWidget(self.page_title)
        layout.addWidget(title_box)

        layout.addStretch()

        # Live Clock
        self.clock_label = QLabel()
        self.clock_label.setStyleSheet(f"""
            font-size: 12px;
            font-weight: 600;
            color: {COLOR_SECONDARY_TEXT};
            background-color: #F8FAFC;
            padding: 4px 10px;
            border-radius: 6px;
            border: 1px solid #E2E8F0;
        """)
        layout.addWidget(self.clock_label)

        # Tracker Connection Pill
        self.tracker_pill = StatusPill("TRACKER", "SIMULATING")
        layout.addWidget(self.tracker_pill)

        # Weather API Pill
        self.weather_pill = StatusPill("WEATHER", "LIVE")
        layout.addWidget(self.weather_pill)

        # Studio Dock Segment: Themes | Customize | Simulator
        dock_style = """
            QPushButton {
                background-color: #F8FAFC;
                color: #1E293B;
                border: 1px solid #CBD5E1;
                border-radius: 8px;
                font-size: 12px;
                font-weight: 700;
                padding: 0 12px;
            }
            QPushButton:hover {
                background-color: #2563EB;
                color: #FFFFFF;
                border-color: #2563EB;
            }
        """

        # Theme Studio Button
        self.theme_btn = QPushButton("🎨 Themes")
        self.theme_btn.setFixedHeight(34)
        self.theme_btn.setStyleSheet(dock_style)
        self.theme_btn.setToolTip("Select UI/UX Theme")
        self.theme_btn.clicked.connect(self._open_theme_gallery)
        layout.addWidget(self.theme_btn)

        # Dashboard Customizer Button
        self.custom_btn = QPushButton("🛠️ Customize")
        self.custom_btn.setFixedHeight(34)
        self.custom_btn.setStyleSheet(dock_style)
        self.custom_btn.setToolTip("Customize Dashboard Layout")
        self.custom_btn.clicked.connect(self._open_customizer)
        layout.addWidget(self.custom_btn)

        # Scenario Simulator Button
        self.sim_btn = QPushButton("🧪 Simulator")
        self.sim_btn.setFixedHeight(34)
        self.sim_btn.setStyleSheet(dock_style)
        self.sim_btn.setToolTip("Scenario Engine Testing Simulator")
        self.sim_btn.clicked.connect(self._open_simulator)
        layout.addWidget(self.sim_btn)

        # Notifications Bell
        self.alarm_btn = QPushButton("🔔")
        self.alarm_btn.setFixedSize(36, 36)
        self.alarm_btn.setToolTip("View Alarm Logs")
        self.alarm_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #F8FAFC;
                border: 1px solid {COLOR_CARD_BORDER};
                border-radius: 8px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: #E2E8F0;
            }}
        """)
        self.alarm_btn.clicked.connect(lambda: signals.navigation_requested.emit(7))
        layout.addWidget(self.alarm_btn)

        # Operator Profile
        self.profile_btn = QPushButton("👤 Operator [Login]")
        self.profile_btn.setFixedHeight(36)
        self.profile_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: #F8FAFC;
                color: {COLOR_MAIN_TEXT};
                border: 1px solid {COLOR_CARD_BORDER};
                border-radius: 8px;
                padding: 4px 12px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: #E2E8F0;
            }}
        """)
        self.profile_btn.clicked.connect(self._handle_profile_click)
        auth_service.role_changed.connect(self._on_role_changed)
        layout.addWidget(self.profile_btn)

        # Timer for live clock
        self._clock_timer = QTimer(self)
        self._clock_timer.timeout.connect(self._update_clock)
        self._clock_timer.start(1000)
        self._update_clock()

        # Connect signals
        signals.navigation_requested.connect(self.set_title_from_index)
        signals.tracker_connection_changed.connect(self.tracker_pill.set_status)
        signals.weather_connection_changed.connect(self.weather_pill.set_status)

        # Theme synchronization
        theme_manager.theme_changed.connect(self._apply_theme)
        self._apply_theme(theme_manager.current_theme)

    def _apply_theme(self, theme):
        self.setStyleSheet(f"""
            QFrame#headerFrame {{
                background-color: {theme.card_bg};
                border-bottom: 1px solid {theme.card_border};
            }}
        """)
        self.page_title.setStyleSheet(f"""
            font-size: 18px;
            font-weight: 800;
            color: {theme.text_primary};
        """)
        self.clock_label.setStyleSheet(f"""
            font-size: 12px;
            font-weight: 600;
            color: {theme.text_secondary};
            background-color: {theme.card_bg};
            padding: 4px 10px;
            border-radius: 6px;
            border: 1px solid {theme.card_border};
        """)
        self.alarm_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.card_bg};
                border: 1px solid {theme.card_border};
                border-radius: 8px;
                font-size: 14px;
            }}
            QPushButton:hover {{
                background-color: {theme.card_border}60;
            }}
        """)
        self.profile_btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.card_bg};
                color: {theme.text_primary};
                border: 1px solid {theme.card_border};
                border-radius: 8px;
                padding: 4px 12px;
                font-weight: 600;
                font-size: 12px;
            }}
            QPushButton:hover {{
                background-color: {theme.card_border}60;
            }}
        """)

    def _update_clock(self):
        now = datetime.now()
        self.clock_label.setText(now.strftime("%a, %d %b %Y  •  %H:%M:%S"))

    def set_title_from_index(self, index: int):
        for item in NAV_ITEMS:
            if int(item["index"]) == index:
                self.page_title.setText(item["title"])
                break

    def _open_theme_gallery(self):
        from ui.themes.theme_gallery import ThemeGalleryDialog
        dialog = ThemeGalleryDialog(self)
        dialog.exec()

    def _open_customizer(self):
        from ui.customization.dashboard_editor import DashboardEditorDialog
        dialog = DashboardEditorDialog(self)
        dialog.exec()

    def _open_simulator(self):
        from ui.dialogs.scenario_simulator_dialog import ScenarioSimulatorDialog
        dialog = ScenarioSimulatorDialog(self)
        dialog.exec()

    def _handle_profile_click(self):
        if auth_service.is_admin():
            from PySide6.QtWidgets import QMenu
            menu = QMenu(self)
            menu.setStyleSheet("""
                QMenu {
                    background-color: #0F172A;
                    color: #F8FAFC;
                    border: 1px solid #334155;
                    border-radius: 8px;
                    padding: 4px;
                }
                QMenu::item {
                    padding: 8px 16px;
                    border-radius: 4px;
                }
                QMenu::item:selected {
                    background-color: #0284C7;
                }
            """)
            action_cfg = menu.addAction("⚙️ Hardware Calibration & RTC Sync")
            action_logout = menu.addAction("🚪 Lock / Logout Admin")
            chosen = menu.exec(self.profile_btn.mapToGlobal(self.profile_btn.rect().bottomLeft()))
            if chosen == action_cfg:
                dialog = AdminConfigDialog(self)
                dialog.exec()
            elif chosen == action_logout:
                auth_service.logout()
        else:
            dialog = AdminLoginDialog(self)
            if dialog.exec():
                # Open admin config directly upon successful login
                config_dialog = AdminConfigDialog(self)
                config_dialog.exec()

    def _on_role_changed(self, role_str: str):
        if role_str == UserRole.ADMIN.value:
            self.profile_btn.setText("🛡️ Admin (Unlocked)")
            self.profile_btn.setStyleSheet("""
                QPushButton {
                    background-color: #0F172A;
                    color: #38BDF8;
                    border: 1px solid #0284C7;
                    border-radius: 8px;
                    padding: 4px 12px;
                    font-weight: 700;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #1E293B;
                }
            """)
        else:
            self.profile_btn.setText("👤 Operator [Login]")
            self.profile_btn.setStyleSheet("""
                QPushButton {
                    background-color: #F8FAFC;
                    color: #1E293B;
                    border: 1px solid #CBD5E1;
                    border-radius: 8px;
                    padding: 4px 12px;
                    font-weight: 600;
                    font-size: 12px;
                }
                QPushButton:hover {
                    background-color: #E2E8F0;
                }
            """)
