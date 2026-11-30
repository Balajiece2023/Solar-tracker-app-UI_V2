"""Weather Mode & Threshold Configuration Dialog for SolarTracker V2."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
    QLineEdit,
    QDoubleSpinBox,
    QComboBox,
    QPushButton,
    QCheckBox,
    QFrame,
    QTabWidget,
    QWidget,
    QScrollArea,
    QMessageBox,
)
from services.auth_service import auth_service
from services.weather_mode_service import weather_mode_service
from ui.dialogs.admin_login_dialog import AdminLoginDialog


class WeatherModeConfigDialog(QDialog):
    """
    Configuration dialog for Weather Modes (WIND, RAIN, FLOOD, SNOW).
    Parameters:
    - Threshold values (Wind Speed, Rain Rate/Accumulation, Temperature, Flood Probe)
    - TX Command to transmit over Ethernet TCP
    - Environment (Choose the dashboard scenario)
    - Multi-threshold simultaneous collision overrides
    - Two primary buttons: Save (save config) and Start (send TX command immediately)
    - Role protection: Editable by Admin only; View-Only for normal users.
    - Responsive layout with QScrollArea to prevent text overlapping/compression on all displays.
    """

    SCENARIO_OPTIONS = [
        ("HIGH_WIND", "High Wind (Turbulent Gusts)"),
        ("EXTREME_WIND", "Extreme Wind (Storm Force)"),
        ("RAINY", "Rainy (Steady Rainfall)"),
        ("HEAVY_RAIN", "Heavy Rain (Downpour)"),
        ("FLOODING", "Flooding (Rising Water Hazard)"),
        ("COLD", "Cold / Freezing (Frost / Snow)"),
        ("CYCLONE", "Cyclone / Tropical Storm"),
        ("NORMAL_SUNNY", "Clear Sky / Normal Tracking"),
    ]

    MODE_ICONS = {
        "WIND": "💨",
        "RAIN": "🌧️",
        "FLOOD": "🌊",
        "SNOW": "❄️",
    }

    def __init__(self, mode_name: str = "WIND", parent=None):
        super().__init__(parent)
        self.mode_name = mode_name.upper()
        self.setWindowTitle(f"Weather Mode Configuration — {self.mode_name}")
        
        # Generous responsive sizing with minimum constraints to prevent text squishing
        self.resize(620, 680)
        self.setMinimumSize(540, 520)

        self.setStyleSheet("""
            QDialog {
                background-color: #0F172A;
                border: 1px solid #334155;
                border-radius: 12px;
            }
            QLabel {
                color: #F8FAFC;
                font-family: 'Segoe UI', Arial, sans-serif;
                font-size: 12px;
                min-height: 18px;
            }
            QLineEdit, QDoubleSpinBox, QComboBox {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 6px 10px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 700;
                min-height: 32px;
            }
            QLineEdit:focus, QDoubleSpinBox:focus, QComboBox:focus {
                border-color: #0284C7;
                background-color: #0B132B;
            }
            QLineEdit:disabled, QDoubleSpinBox:disabled, QComboBox:disabled {
                background-color: #0F172A;
                color: #64748B;
                border-color: #334155;
            }
            QTabWidget::pane {
                border: 1px solid #334155;
                background-color: #0F172A;
                border-radius: 8px;
            }
            QTabBar::tab {
                background-color: #1E293B;
                color: #94A3B8;
                border-top-left-radius: 6px;
                border-top-right-radius: 6px;
                padding: 8px 18px;
                font-weight: 700;
                font-size: 11px;
                margin-right: 4px;
                min-height: 24px;
            }
            QTabBar::tab:selected {
                background-color: #0284C7;
                color: #FFFFFF;
            }
            QPushButton#saveBtn {
                background-color: #0284C7;
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 22px;
                font-weight: 700;
                font-size: 12px;
                min-height: 34px;
            }
            QPushButton#saveBtn:hover {
                background-color: #0369A1;
            }
            QPushButton#saveBtn:disabled {
                background-color: #334155;
                color: #64748B;
            }
            QPushButton#startBtn {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #10B981, stop:1 #059669);
                color: #FFFFFF;
                border: none;
                border-radius: 8px;
                padding: 8px 22px;
                font-weight: 800;
                font-size: 12px;
                min-height: 34px;
            }
            QPushButton#startBtn:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #059669, stop:1 #047857);
            }
            QPushButton#startBtn:disabled {
                background-color: #334155;
                color: #64748B;
            }
            QPushButton#cancelBtn {
                background-color: transparent;
                color: #94A3B8;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 8px 18px;
                font-weight: 600;
                font-size: 12px;
                min-height: 34px;
            }
            QPushButton#cancelBtn:hover {
                background-color: #1E293B;
                color: #FFFFFF;
            }
            QPushButton#presetBtn {
                background-color: #1E293B;
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 5px;
                color: #CBD5E1;
                font-size: 11px;
                font-weight: 700;
                padding: 6px 10px;
                min-height: 28px;
            }
            QPushButton#presetBtn:hover {
                background-color: #0284C730;
                border-color: #38BDF8;
                color: #38BDF8;
            }
            QPushButton#presetBtn:disabled {
                color: #475569;
                border-color: #1E293B;
            }
            QScrollArea, QScrollArea > QWidget, QScrollArea > QWidget > QWidget {
                background-color: #0F172A;
                border: none;
            }
            QScrollBar:vertical {
                background: #0F172A;
                width: 8px;
                margin: 0px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical {
                background: #334155;
                min-height: 20px;
                border-radius: 4px;
            }
            QScrollBar::handle:vertical:hover {
                background: #0284C7;
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 18)
        layout.setSpacing(12)

        # 1. Header Bar
        hdr_layout = QHBoxLayout()
        icon = self.MODE_ICONS.get(self.mode_name, "⚙️")
        title = QLabel(f"{icon} {self.mode_name} MODE CONFIGURATION")
        title.setStyleSheet("font-size: 15px; font-weight: 800; color: #38BDF8; letter-spacing: 0.5px;")
        hdr_layout.addWidget(title)
        hdr_layout.addStretch()

        self.auth_badge = QPushButton()
        self._update_auth_badge()
        self.auth_badge.clicked.connect(self._handle_auth_click)
        hdr_layout.addWidget(self.auth_badge)
        layout.addLayout(hdr_layout)

        # 2. Main Tabs
        self.tabs = QTabWidget()
        layout.addWidget(self.tabs, 1)

        # Tab 1: Single Mode Parameters wrapped in ScrollArea
        self.tab_single_scroll = QScrollArea()
        self.tab_single_scroll.setWidgetResizable(True)
        self.tab_single_scroll.setFrameShape(QFrame.NoFrame)
        self.tab_single_scroll.viewport().setStyleSheet("background-color: #0F172A; border: none;")
        self.tab_single_widget = QWidget()
        self.tab_single_widget.setStyleSheet("background-color: #0F172A;")
        self._setup_single_mode_tab()
        self.tab_single_scroll.setWidget(self.tab_single_widget)
        self.tabs.addTab(self.tab_single_scroll, f"⚡ {self.mode_name} Parameters")

        # Tab 2: Simultaneous Collision Overrides wrapped in ScrollArea
        self.tab_collisions_scroll = QScrollArea()
        self.tab_collisions_scroll.setWidgetResizable(True)
        self.tab_collisions_scroll.setFrameShape(QFrame.NoFrame)
        self.tab_collisions_scroll.viewport().setStyleSheet("background-color: #0F172A; border: none;")
        self.tab_collisions_widget = QWidget()
        self.tab_collisions_widget.setStyleSheet("background-color: #0F172A;")
        self._setup_collisions_tab()
        self.tab_collisions_scroll.setWidget(self.tab_collisions_widget)
        self.tabs.addTab(self.tab_collisions_scroll, "⚔️ Simultaneous Thresholds Collision Matrix")

        # 3. Bottom Controls Row (Save + Start Buttons)
        btn_row = QHBoxLayout()

        self.cancel_btn = QPushButton("Close")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        btn_row.addStretch()

        # Start / Send TX Now Button
        self.start_btn = QPushButton("🚀 Start (Send TX Now)")
        self.start_btn.setObjectName("startBtn")
        self.start_btn.setToolTip("Immediately dispatch this mode's TX command and activate its environment scenario.")
        self.start_btn.clicked.connect(self._on_start_clicked)
        btn_row.addWidget(self.start_btn)

        # Save Configuration Button
        self.save_btn = QPushButton("💾 Save Config")
        self.save_btn.setObjectName("saveBtn")
        self.save_btn.setToolTip("Persist thresholds, TX command, and environment into configuration and arm the monitor.")
        self.save_btn.clicked.connect(self._on_save_clicked)
        btn_row.addWidget(self.save_btn)

        layout.addLayout(btn_row)

        # Apply role enforcement
        self._apply_role_permissions()
        auth_service.role_changed.connect(self._on_role_changed)

    def _update_auth_badge(self):
        is_admin = auth_service.is_admin()
        if is_admin:
            self.auth_badge.setText("🛡️ Admin (Editable)")
            self.auth_badge.setStyleSheet("""
                QPushButton {
                    background-color: #0284C720;
                    color: #38BDF8;
                    border: 1px solid #0284C7;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-size: 11px;
                    font-weight: 700;
                    min-height: 24px;
                }
            """)
        else:
            self.auth_badge.setText("🔒 View-Only [Unlock]")
            self.auth_badge.setStyleSheet("""
                QPushButton {
                    background-color: #F59E0B20;
                    color: #F59E0B;
                    border: 1px solid #F59E0B;
                    border-radius: 6px;
                    padding: 5px 12px;
                    font-size: 11px;
                    font-weight: 700;
                    min-height: 24px;
                }
                QPushButton:hover {
                    background-color: #F59E0B30;
                }
            """)

    def _handle_auth_click(self):
        if not auth_service.is_admin():
            dlg = AdminLoginDialog(self)
            dlg.exec()

    def _on_role_changed(self, role: str):
        self._update_auth_badge()
        self._apply_role_permissions()

    def _apply_role_permissions(self):
        is_admin = auth_service.is_admin()
        # Toggle inputs
        if hasattr(self, "enable_check"):
            self.enable_check.setEnabled(is_admin)

        # Flood single widgets (if FLOOD)
        if hasattr(self, "tx_input"):
            self.tx_input.setEnabled(is_admin)
        if hasattr(self, "env_combo"):
            self.env_combo.setEnabled(is_admin)
        if hasattr(self, "spin_thresh"):
            self.spin_thresh.setEnabled(is_admin)
        if hasattr(self, "spin_daily"):
            self.spin_daily.setEnabled(is_admin)

        # Tier widgets (WIND, RAIN, SNOW)
        for tw in getattr(self, "tier_widgets", []):
            if tw.get("spin_thresh"):
                tw["spin_thresh"].setEnabled(is_admin)
            if tw.get("spin_daily"):
                tw["spin_daily"].setEnabled(is_admin)
            if tw.get("tx_input"):
                tw["tx_input"].setEnabled(is_admin)
            if tw.get("env_combo"):
                tw["env_combo"].setEnabled(is_admin)
            if tw.get("test_btn"):
                tw["test_btn"].setEnabled(is_admin)
            for b in tw.get("preset_btns", []):
                b.setEnabled(is_admin)

        if hasattr(self, "preset_buttons"):
            for b in self.preset_buttons:
                b.setEnabled(is_admin)
        if hasattr(self, "pair_inputs"):
            for inp in self.pair_inputs.values():
                inp.setEnabled(is_admin)

        self.save_btn.setEnabled(is_admin)
        self.start_btn.setEnabled(is_admin)

    # -------------------------------------------------------------------------
    # Tab 1: Single Mode Setup (3 Tiers for WIND, RAIN, SNOW; 1 for FLOOD)
    # -------------------------------------------------------------------------
    def _setup_single_mode_tab(self):
        layout = QVBoxLayout(self.tab_single_widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        cfg = weather_mode_service.get_mode_config(self.mode_name)
        self.tier_widgets = []
        self.preset_buttons = []

        # Enable/Disable toggle
        self.enable_check = QCheckBox(f"Enable automated real-time threshold monitoring for {self.mode_name}")
        self.enable_check.setChecked(cfg.get("enabled", True))
        self.enable_check.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px; min-height: 22px;")
        layout.addWidget(self.enable_check)

        if self.mode_name == "FLOOD":
            self._setup_flood_mode_ui(layout, cfg)
        else:
            self._setup_three_tiers_mode_ui(layout, cfg)

        layout.addStretch()

    def _setup_flood_mode_ui(self, layout: QVBoxLayout, cfg: dict):
        param_frame = QFrame()
        param_frame.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        pf_layout = QVBoxLayout(param_frame)
        pf_layout.setContentsMargins(14, 12, 14, 14)
        pf_layout.setSpacing(10)

        lbl_title = QLabel("🌊 Physical Flood Probe Telemetry Trigger:")
        lbl_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px;")
        pf_layout.addWidget(lbl_title)

        f_info = QLabel("Monitors 11th float field in incoming DATA- frame.\nTriggers automatically when hardware probe reports 1.0 (water detected on pedestal).")
        f_info.setStyleSheet("color: #94A3B8; font-size: 11px; line-height: 1.4;")
        pf_layout.addWidget(f_info)

        f_row = QHBoxLayout()
        f_row.addWidget(QLabel("Active Sensor Bit Value:"))
        self.spin_thresh = QDoubleSpinBox()
        self.spin_thresh.setValue(1.0)
        self.spin_thresh.setEnabled(False)
        self.spin_thresh.setPrefix("Probe Active = ")
        f_row.addWidget(self.spin_thresh, 1)
        pf_layout.addLayout(f_row)
        layout.addWidget(param_frame)

        # TX Command
        tx_frame = QFrame()
        tx_frame.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        tx_layout = QVBoxLayout(tx_frame)
        tx_layout.setContentsMargins(14, 12, 14, 14)
        tx_layout.setSpacing(8)

        lbl_tx_title = QLabel("📡 Hardware Ethernet TX Command to Transmit:")
        lbl_tx_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px;")
        tx_layout.addWidget(lbl_tx_title)

        self.tx_input = QLineEdit(cfg.get("tx_cmd", "SETANG-95"))
        tx_layout.addWidget(self.tx_input)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(8)
        lbl_pr = QLabel("Presets:")
        lbl_pr.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: 600;")
        preset_row.addWidget(lbl_pr)

        presets = [
            ("Stow Flat (0°)", "SETANG-95"),
            ("Drain (+30°)", "SETANG-125"),
            ("Shed (+50°)", "SETANG-145"),
            ("Hold Safe", "LP-0,0"),
        ]
        for name, cmd in presets:
            btn = QPushButton(name)
            btn.setObjectName("presetBtn")
            btn.clicked.connect(lambda _, c=cmd: self.tx_input.setText(c))
            preset_row.addWidget(btn)
            self.preset_buttons.append(btn)
        preset_row.addStretch()
        tx_layout.addLayout(preset_row)
        layout.addWidget(tx_frame)

        # Environment
        env_frame = QFrame()
        env_frame.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        env_layout = QVBoxLayout(env_frame)
        env_layout.setContentsMargins(14, 12, 14, 14)
        env_layout.setSpacing(8)

        lbl_env_title = QLabel("🎨 Environment (Choose Dashboard Visual Scenario):")
        lbl_env_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px;")
        env_layout.addWidget(lbl_env_title)

        self.env_combo = QComboBox()
        cur_env = cfg.get("environment", "FLOODING")
        selected_idx = 0
        for i, (env_code, label) in enumerate(self.SCENARIO_OPTIONS):
            self.env_combo.addItem(f"{label} [{env_code}]", env_code)
            if env_code == cur_env:
                selected_idx = i
        self.env_combo.setCurrentIndex(selected_idx)
        env_layout.addWidget(self.env_combo)
        layout.addWidget(env_frame)

    def _setup_three_tiers_mode_ui(self, layout: QVBoxLayout, cfg: dict):
        tiers_data = cfg.get("thresholds", [])
        if len(tiers_data) < 3:
            tiers_data = weather_mode_service.DEFAULT_CONFIG.get("weather_modes", {}).get(self.mode_name, {}).get("thresholds", [])

        tier_meta = [
            {
                "badge": "🟡 Level 1: Moderate / Warning",
                "badge_bg": "#EAB30820",
                "badge_border": "#EAB308",
                "badge_color": "#FDE047",
                "desc": "Initial threshold crossing. Precautionary tilt adjustment.",
            },
            {
                "badge": "🟠 Level 2: High / Severe Risk",
                "badge_bg": "#F9731620",
                "badge_border": "#F97316",
                "badge_color": "#FDBA74",
                "desc": "Severe weather intensification. Deep deflection defense.",
            },
            {
                "badge": "🔴 Level 3: Extreme / Storm Force",
                "badge_bg": "#EF444420",
                "badge_border": "#EF4444",
                "badge_color": "#FCA5A5",
                "desc": "Critical hazard threshold. Immediate stow flat / safe lock.",
            },
        ]

        info_lbl = QLabel(f"Configure 3 threshold tiers for {self.mode_name}. Each threshold hit transmits its own dedicated TX command:")
        info_lbl.setStyleSheet("color: #94A3B8; font-size: 11px; min-height: 18px;")
        layout.addWidget(info_lbl)

        for i in range(3):
            t_data = tiers_data[i] if i < len(tiers_data) else {}
            meta = tier_meta[i]

            tier_card = QFrame()
            tier_card.setStyleSheet("""
                QFrame {
                    background-color: #1E293B;
                    border: 1px solid #334155;
                    border-radius: 8px;
                }
            """)
            tc_layout = QVBoxLayout(tier_card)
            tc_layout.setContentsMargins(14, 12, 14, 14)
            tc_layout.setSpacing(10)

            # Header row
            h_row = QHBoxLayout()
            badge = QLabel(meta["badge"])
            badge.setStyleSheet(f"""
                background-color: {meta['badge_bg']};
                color: {meta['badge_color']};
                border: 1px solid {meta['badge_border']};
                border-radius: 5px;
                padding: 3px 10px;
                font-weight: 800;
                font-size: 11px;
                min-height: 22px;
            """)
            h_row.addWidget(badge)
            h_row.addStretch()

            desc_lbl = QLabel(meta["desc"])
            desc_lbl.setStyleSheet("color: #64748B; font-size: 10px; font-style: italic;")
            h_row.addWidget(desc_lbl)
            tc_layout.addLayout(h_row)

            # Threshold parameter inputs
            spin_thresh = None
            spin_daily = None

            if self.mode_name == "WIND":
                w_row = QHBoxLayout()
                w_row.setSpacing(10)
                lbl_param = QLabel(f"Wind Speed Threshold (km/h) >")
                lbl_param.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; min-height: 20px;")
                w_row.addWidget(lbl_param)

                spin_thresh = QDoubleSpinBox()
                spin_thresh.setRange(10.0, 160.0)
                spin_thresh.setSingleStep(5.0)
                default_w = [35.0, 55.0, 75.0][i]
                spin_thresh.setValue(float(t_data.get("threshold", default_w)))
                spin_thresh.setSuffix(" km/h")
                w_row.addWidget(spin_thresh, 1)
                tc_layout.addLayout(w_row)

            elif self.mode_name == "RAIN":
                r_grid = QGridLayout()
                r_grid.setSpacing(8)

                lbl_r1 = QLabel("Precipitation Rate >")
                lbl_r1.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700;")
                r_grid.addWidget(lbl_r1, 0, 0)

                spin_thresh = QDoubleSpinBox()
                spin_thresh.setRange(1.0, 200.0)
                spin_thresh.setSingleStep(2.0)
                default_rate = [5.0, 20.0, 45.0][i]
                spin_thresh.setValue(float(t_data.get("threshold_rate", default_rate)))
                spin_thresh.setSuffix(" mm/h")
                r_grid.addWidget(spin_thresh, 0, 1)

                lbl_r2 = QLabel("OR Daily Accumulation >")
                lbl_r2.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700;")
                r_grid.addWidget(lbl_r2, 1, 0)

                spin_daily = QDoubleSpinBox()
                spin_daily.setRange(5.0, 500.0)
                spin_daily.setSingleStep(5.0)
                default_daily = [10.0, 30.0, 60.0][i]
                spin_daily.setValue(float(t_data.get("threshold_daily", default_daily)))
                spin_daily.setSuffix(" mm")
                r_grid.addWidget(spin_daily, 1, 1)

                tc_layout.addLayout(r_grid)

            elif self.mode_name == "SNOW":
                s_row = QHBoxLayout()
                s_row.setSpacing(10)
                lbl_param = QLabel(f"Temperature Threshold (°C) ≤")
                lbl_param.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; min-height: 20px;")
                s_row.addWidget(lbl_param)

                spin_thresh = QDoubleSpinBox()
                spin_thresh.setRange(-40.0, 15.0)
                spin_thresh.setSingleStep(0.5)
                default_s = [3.0, 0.0, -5.0][i]
                spin_thresh.setValue(float(t_data.get("threshold", default_s)))
                spin_thresh.setSuffix(" °C")
                s_row.addWidget(spin_thresh, 1)
                tc_layout.addLayout(s_row)

            # TX Command & Test Row
            tx_row = QHBoxLayout()
            tx_row.setSpacing(8)
            lbl_tx = QLabel("TX Command on Hit:")
            lbl_tx.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 700; min-height: 20px;")
            tx_row.addWidget(lbl_tx)

            default_tx = ["SETANG-65", "SETANG-80", "SETANG-95"][i] if self.mode_name == "WIND" else (
                ["SETANG-110", "SETANG-125", "SETANG-140"][i] if self.mode_name == "RAIN" else
                ["SETANG-115", "SETANG-135", "SETANG-150"][i]
            )
            tx_input = QLineEdit(t_data.get("tx_cmd", default_tx))
            tx_row.addWidget(tx_input, 1)

            test_btn = QPushButton("🚀 Test TX")
            test_btn.setObjectName("presetBtn")
            test_btn.setToolTip(f"Transmit Level {i+1} command immediately over Ethernet TCP")
            test_btn.clicked.connect(lambda _, inp=tx_input: weather_mode_service.send_tx_command(inp.text().strip()))
            tx_row.addWidget(test_btn)
            tc_layout.addLayout(tx_row)

            # Presets row
            pr_row = QHBoxLayout()
            pr_row.setSpacing(6)
            lbl_p = QLabel("Presets:")
            lbl_p.setStyleSheet("color: #64748B; font-size: 10px; font-weight: 600;")
            pr_row.addWidget(lbl_p)

            tier_presets = [
                ("SETANG-65", "Tilt 65°"),
                ("SETANG-80", "Tilt 80°"),
                ("SETANG-95", "Flat 0°"),
                ("SETANG-110", "Tilt 110°"),
                ("SETANG-125", "Drain 30°"),
                ("SETANG-140", "Shed 45°"),
                ("LP-0,0", "Hold Safe"),
            ]
            preset_btns = []
            for cmd, name in tier_presets[:4]:
                p_btn = QPushButton(f"{cmd}")
                p_btn.setObjectName("presetBtn")
                p_btn.clicked.connect(lambda _, c=cmd, inp=tx_input: inp.setText(c))
                pr_row.addWidget(p_btn)
                preset_btns.append(p_btn)
            pr_row.addStretch()
            tc_layout.addLayout(pr_row)

            # Environment scenario row
            env_row = QHBoxLayout()
            env_row.setSpacing(8)
            lbl_e = QLabel("Environment:")
            lbl_e.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 600;")
            env_row.addWidget(lbl_e)

            env_combo = QComboBox()
            default_env = ["HIGH_WIND", "EXTREME_WIND", "CYCLONE"][i] if self.mode_name == "WIND" else (
                ["RAINY", "HEAVY_RAIN", "HEAVY_RAIN"][i] if self.mode_name == "RAIN" else "COLD"
            )
            cur_env = t_data.get("environment", default_env)
            sel_idx = 0
            for idx, (ecode, elabel) in enumerate(self.SCENARIO_OPTIONS):
                env_combo.addItem(f"{elabel} [{ecode}]", ecode)
                if ecode == cur_env:
                    sel_idx = idx
            env_combo.setCurrentIndex(sel_idx)
            env_row.addWidget(env_combo, 1)
            tc_layout.addLayout(env_row)

            layout.addWidget(tier_card)

            # Store widget record
            self.tier_widgets.append({
                "level": i + 1,
                "label": meta["badge"],
                "spin_thresh": spin_thresh,
                "spin_daily": spin_daily,
                "tx_input": tx_input,
                "env_combo": env_combo,
                "test_btn": test_btn,
                "preset_btns": preset_btns,
            })

        layout.addStretch()

    # -------------------------------------------------------------------------
    # Tab 2: Simultaneous Collision Matrix Setup
    # -------------------------------------------------------------------------
    def _setup_collisions_tab(self):
        layout = QVBoxLayout(self.tab_collisions_widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        info = QLabel(
            "When two weather thresholds meet at the same time (e.g. High Wind + Heavy Rain),\n"
            "the system dispatches the dedicated saved TX command configured below for that pair:"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94A3B8; font-size: 11px; line-height: 1.4; min-height: 32px;")
        layout.addWidget(info)

        pairs = weather_mode_service.get_all_collision_pairs()
        self.pair_inputs = {}

        grid = QGridLayout()
        grid.setSpacing(10)

        pair_keys = [
            ("WIND+RAIN", "💨 WIND + 🌧️ RAIN Co-occurrence:"),
            ("WIND+FLOOD", "💨 WIND + 🌊 FLOOD Co-occurrence:"),
            ("RAIN+FLOOD", "🌧️ RAIN + 🌊 FLOOD Co-occurrence:"),
            ("WIND+SNOW", "💨 WIND + ❄️ SNOW Co-occurrence:"),
            ("RAIN+SNOW", "🌧️ RAIN + ❄️ SNOW Co-occurrence:"),
        ]

        for row, (pkey, plabel) in enumerate(pair_keys):
            lbl = QLabel(plabel)
            lbl.setStyleSheet("font-size: 11px; font-weight: 700; color: #CBD5E1; min-height: 28px;")
            grid.addWidget(lbl, row, 0)

            inp = QLineEdit(pairs.get(pkey, "SETANG-95"))
            self.pair_inputs[pkey] = inp
            grid.addWidget(inp, row, 1)

            btn = QPushButton("Test TX")
            btn.setObjectName("presetBtn")
            btn.clicked.connect(lambda _, k=pkey: weather_mode_service.send_tx_command(self.pair_inputs[k].text()))
            grid.addWidget(btn, row, 2)

        layout.addLayout(grid)
        layout.addStretch()

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------
    def _on_save_clicked(self):
        if not auth_service.is_admin():
            QMessageBox.warning(self, "Unauthorized", "Administrator authentication required to save configuration.")
            return

        cfg = weather_mode_service.get_mode_config(self.mode_name)
        cfg["enabled"] = self.enable_check.isChecked()

        if self.mode_name == "FLOOD":
            cfg["threshold"] = 1.0
            cfg["tx_cmd"] = self.tx_input.text().strip()
            cfg["environment"] = self.env_combo.currentData()
        else:
            # 3 Tiers for WIND, RAIN, SNOW
            thresholds = []
            for tw in self.tier_widgets:
                t_dict = {
                    "level": tw["level"],
                    "label": tw["label"],
                    "tx_cmd": tw["tx_input"].text().strip(),
                    "environment": tw["env_combo"].currentData(),
                }
                if self.mode_name in ("WIND", "SNOW"):
                    t_dict["threshold"] = tw["spin_thresh"].value()
                elif self.mode_name == "RAIN":
                    t_dict["threshold_rate"] = tw["spin_thresh"].value()
                    if tw.get("spin_daily"):
                        t_dict["threshold_daily"] = tw["spin_daily"].value()
                thresholds.append(t_dict)

            cfg["thresholds"] = thresholds
            if thresholds:
                cfg["tx_cmd"] = thresholds[0]["tx_cmd"]
                cfg["environment"] = thresholds[0]["environment"]
                if self.mode_name in ("WIND", "SNOW"):
                    cfg["threshold"] = thresholds[0]["threshold"]
                elif self.mode_name == "RAIN":
                    cfg["threshold_rate"] = thresholds[0]["threshold_rate"]
                    cfg["threshold_daily"] = thresholds[0]["threshold_daily"]

        # Update mode config
        weather_mode_service.update_mode_config(self.mode_name, cfg)

        # Update collision pairs
        for pkey, inp in self.pair_inputs.items():
            weather_mode_service.set_collision_pair_tx(pkey, inp.text().strip())

        QMessageBox.information(
            self,
            "Configuration Persisted",
            f"Successfully saved {self.mode_name} mode settings (3 threshold tiers) and collision matrix to tracker_config.json.\nLive monitor is armed.",
        )
        self.accept()

    def _on_start_clicked(self):
        if not auth_service.is_admin():
            QMessageBox.warning(self, "Unauthorized", "Administrator authentication required to transmit commands.")
            return

        if self.mode_name == "FLOOD":
            tx_cmd = self.tx_input.text().strip()
            env = self.env_combo.currentData()
        else:
            if self.tier_widgets:
                tx_cmd = self.tier_widgets[0]["tx_input"].text().strip()
                env = self.tier_widgets[0]["env_combo"].currentData()
            else:
                tx_cmd = "SETANG-95"
                env = "NORMAL_SUNNY"

        # Execute immediately
        weather_mode_service.send_tx_command(tx_cmd)
        if env:
            weather_mode_service.activate_scenario(env)

        QMessageBox.information(
            self,
            "Mode Triggered",
            f"Transmitted TX Command: {tx_cmd}\nActivated Environment Scenario: {env}",
        )
        self.accept()
