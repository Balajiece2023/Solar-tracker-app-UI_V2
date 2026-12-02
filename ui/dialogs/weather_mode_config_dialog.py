"""Weather Mode & Threshold Configuration Dialog for SolarTracker V2.

All angle inputs use intuitive calibrated degrees (-60° to +60°) and translate internally
into hardware SETANG-<raw> commands without exposing technical command strings.
Includes configurable Normal Recovery Verification Time (in minutes) before returning to Track Mode.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QLabel,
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
    - Threshold values (Wind Speed, Rain Rate/Accumulation, Temperature, Flood Probe)
    - Panel Target Angle (°) on threshold hit (internally translates to SETANG-<raw>)
    - Auto-Return to Track Mode recovery verification duration (minutes)
    - Dashboard Visual Environment scenario selector
    - Multi-threshold simultaneous collision overrides (also in degrees)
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

        self.resize(620, 720)
        self.setMinimumSize(540, 540)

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
            QDoubleSpinBox, QComboBox {
                background-color: #1E293B;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 6px 10px;
                color: #38BDF8;
                font-size: 13px;
                font-weight: 700;
                min-height: 32px;
            }
            QDoubleSpinBox:focus, QComboBox:focus {
                border-color: #0284C7;
                background-color: #0B132B;
            }
            QDoubleSpinBox:disabled, QComboBox:disabled {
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

        # Tab 1: Mode Parameters & Normal Recovery
        self.tab_single_scroll = QScrollArea()
        self.tab_single_scroll.setWidgetResizable(True)
        self.tab_single_scroll.setFrameShape(QFrame.NoFrame)
        self.tab_single_scroll.viewport().setStyleSheet("background-color: #0F172A; border: none;")
        self.tab_single_widget = QWidget()
        self.tab_single_widget.setStyleSheet("background-color: #0F172A;")
        self._setup_single_mode_tab()
        self.tab_single_scroll.setWidget(self.tab_single_widget)
        self.tabs.addTab(self.tab_single_scroll, f"⚡ {self.mode_name} Settings")

        # Tab 2: Simultaneous Thresholds Matrix
        self.tab_collisions_scroll = QScrollArea()
        self.tab_collisions_scroll.setWidgetResizable(True)
        self.tab_collisions_scroll.setFrameShape(QFrame.NoFrame)
        self.tab_collisions_scroll.viewport().setStyleSheet("background-color: #0F172A; border: none;")
        self.tab_collisions_widget = QWidget()
        self.tab_collisions_widget.setStyleSheet("background-color: #0F172A;")
        self._setup_collisions_tab()
        self.tab_collisions_scroll.setWidget(self.tab_collisions_widget)
        self.tabs.addTab(self.tab_collisions_scroll, "⚔️ Simultaneous Conditions Angles")

        # 3. Bottom Controls Row
        btn_row = QHBoxLayout()

        self.cancel_btn = QPushButton("Close")
        self.cancel_btn.setObjectName("cancelBtn")
        self.cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(self.cancel_btn)

        btn_row.addStretch()

        self.start_btn = QPushButton("▶️ Start Mode")
        self.start_btn.setObjectName("startBtn")
        self.start_btn.setToolTip("Move tracker to configured safety angle now and activate visual environment.")
        self.start_btn.clicked.connect(self._on_start_clicked)
        btn_row.addWidget(self.start_btn)

        self.save_btn = QPushButton("💾 Save Settings")
        self.save_btn.setObjectName("saveBtn")
        self.save_btn.setToolTip("Save thresholds, target panel angles, recovery time, and environment settings.")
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
        if hasattr(self, "enable_check"):
            self.enable_check.setEnabled(is_admin)
        if hasattr(self, "recovery_spin"):
            self.recovery_spin.setEnabled(is_admin)

        # Flood single widgets (if FLOOD)
        if hasattr(self, "angle_spin"):
            self.angle_spin.setEnabled(is_admin)
        if hasattr(self, "env_combo"):
            self.env_combo.setEnabled(is_admin)
        if hasattr(self, "spin_thresh"):
            self.spin_thresh.setEnabled(is_admin and self.mode_name != "FLOOD")
        if hasattr(self, "spin_daily"):
            self.spin_daily.setEnabled(is_admin)

        # Tier widgets (WIND, RAIN, SNOW)
        for tw in getattr(self, "tier_widgets", []):
            if tw.get("spin_thresh"):
                tw["spin_thresh"].setEnabled(is_admin)
            if tw.get("spin_daily"):
                tw["spin_daily"].setEnabled(is_admin)
            if tw.get("angle_spin"):
                tw["angle_spin"].setEnabled(is_admin)
            if tw.get("env_combo"):
                tw["env_combo"].setEnabled(is_admin)
            if tw.get("apply_btn"):
                tw["apply_btn"].setEnabled(is_admin)
            for b in tw.get("preset_btns", []):
                b.setEnabled(is_admin)

        for b in getattr(self, "preset_buttons", []):
            b.setEnabled(is_admin)
        for sp in getattr(self, "pair_angle_spins", {}).values():
            sp.setEnabled(is_admin)
        for b in getattr(self, "pair_apply_btns", []):
            b.setEnabled(is_admin)

        self.save_btn.setEnabled(is_admin)
        self.start_btn.setEnabled(is_admin)

    # -------------------------------------------------------------------------
    # Tab 1: Mode Setup
    # -------------------------------------------------------------------------
    def _setup_single_mode_tab(self):
        layout = QVBoxLayout(self.tab_single_widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(14)

        cfg = weather_mode_service.get_mode_config(self.mode_name)
        self.tier_widgets = []
        self.preset_buttons = []

        # Enable/Disable toggle
        self.enable_check = QCheckBox(f"Enable automated protection for {self.mode_name}")
        self.enable_check.setChecked(cfg.get("enabled", True))
        self.enable_check.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px; min-height: 22px;")
        layout.addWidget(self.enable_check)

        if self.mode_name == "FLOOD":
            self._setup_flood_mode_ui(layout, cfg)
        else:
            self._setup_three_tiers_mode_ui(layout, cfg)

        # Normal Recovery Verification Timer Card (Applies across all weather modes)
        rec_frame = QFrame()
        rec_frame.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #0EA5E960;
                border-radius: 8px;
            }
        """)
        rf_layout = QVBoxLayout(rec_frame)
        rf_layout.setContentsMargins(14, 12, 14, 14)
        rf_layout.setSpacing(8)

        rec_hdr = QLabel("⏱️ Auto-Return to Track Mode (Normal Weather Verification)")
        rec_hdr.setStyleSheet("font-weight: 800; color: #10B981; font-size: 12px; border: none;")
        rf_layout.addWidget(rec_hdr)

        rec_desc = QLabel(
            "When weather values return to normal, the system verifies stability continuously for the duration below before switching back to Track Mode:"
        )
        rec_desc.setWordWrap(True)
        rec_desc.setStyleSheet("color: #94A3B8; font-size: 11px; border: none;")
        rf_layout.addWidget(rec_desc)

        rec_row = QHBoxLayout()
        rec_row.setSpacing(10)
        lbl_rec = QLabel("Normal Verification Time:")
        lbl_rec.setStyleSheet("color: #E2E8F0; font-weight: 700; font-size: 12px; border: none;")
        rec_row.addWidget(lbl_rec)

        self.recovery_spin = QDoubleSpinBox()
        self.recovery_spin.setRange(0.5, 120.0)
        self.recovery_spin.setSingleStep(0.5)
        self.recovery_spin.setDecimals(1)
        self.recovery_spin.setValue(weather_mode_service.get_recovery_verify_minutes())
        self.recovery_spin.setSuffix(" min")
        rec_row.addWidget(self.recovery_spin, 1)
        rf_layout.addLayout(rec_row)

        # Show current verification status if active
        st = weather_mode_service.get_recovery_status()
        status_txt = "Status: Normal monitoring"
        if st.get("verifying"):
            rem_min = st.get("remaining_sec", 0.0) / 60.0
            status_txt = f"Status: Verifying normal weather ({rem_min:.1f} min remaining before Track Mode)"
        elif st.get("in_defense"):
            status_txt = f"Status: Protection active ({', '.join(st.get('active_modes', []))})"
        self.recovery_status_lbl = QLabel(status_txt)
        self.recovery_status_lbl.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 600; border: none;")
        rf_layout.addWidget(self.recovery_status_lbl)

        layout.addWidget(rec_frame)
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

        lbl_title = QLabel("🌊 Pedestal Water Level Sensor Trigger:")
        lbl_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px; border: none;")
        pf_layout.addWidget(lbl_title)

        f_info = QLabel("Triggers automatically when pedestal water sensor reports active flooding (1.0).")
        f_info.setStyleSheet("color: #94A3B8; font-size: 11px; border: none;")
        pf_layout.addWidget(f_info)

        f_row = QHBoxLayout()
        lbl_b = QLabel("Active Sensor State:")
        lbl_b.setStyleSheet("border: none;")
        f_row.addWidget(lbl_b)
        self.spin_thresh = QDoubleSpinBox()
        self.spin_thresh.setValue(1.0)
        self.spin_thresh.setEnabled(False)
        self.spin_thresh.setPrefix("Water Detected = ")
        f_row.addWidget(self.spin_thresh, 1)
        pf_layout.addLayout(f_row)
        layout.addWidget(param_frame)

        # Target Angle Card (in Degrees)
        ang_frame = QFrame()
        ang_frame.setStyleSheet("""
            QFrame {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 8px;
            }
        """)
        ang_layout = QVBoxLayout(ang_frame)
        ang_layout.setContentsMargins(14, 12, 14, 14)
        ang_layout.setSpacing(8)

        lbl_ang_title = QLabel("📐 Target Panel Angle When Flood Detected (°):")
        lbl_ang_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px; border: none;")
        ang_layout.addWidget(lbl_ang_title)

        self.angle_spin = QDoubleSpinBox()
        self.angle_spin.setRange(-60.0, 60.0)
        self.angle_spin.setSingleStep(5.0)
        self.angle_spin.setDecimals(1)
        self.angle_spin.setSuffix(" °")
        self.angle_spin.setValue(weather_mode_service.setang_to_degree(cfg.get("tx_cmd", "SETANG-95"), 0.0))
        ang_layout.addWidget(self.angle_spin)

        preset_row = QHBoxLayout()
        preset_row.setSpacing(8)
        lbl_pr = QLabel("Presets:")
        lbl_pr.setStyleSheet("color: #94A3B8; font-size: 11px; font-weight: 600; border: none;")
        preset_row.addWidget(lbl_pr)

        presets = [
            ("Flat (0°)", 0.0),
            ("Tilt (+30°)", 30.0),
            ("Steep (+45°)", 45.0),
            ("East (-45°)", -45.0),
        ]
        for name, deg in presets:
            btn = QPushButton(name)
            btn.setObjectName("presetBtn")
            btn.clicked.connect(lambda _, d=deg: self.angle_spin.setValue(d))
            preset_row.addWidget(btn)
            self.preset_buttons.append(btn)
        preset_row.addStretch()
        ang_layout.addLayout(preset_row)
        layout.addWidget(ang_frame)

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

        lbl_env_title = QLabel("🎨 Environment (Dashboard Visual Scenario):")
        lbl_env_title.setStyleSheet("font-weight: 700; color: #38BDF8; font-size: 12px; border: none;")
        env_layout.addWidget(lbl_env_title)

        self.env_combo = QComboBox()
        cur_env = cfg.get("environment", "FLOODING")
        selected_idx = 0
        for i, (env_code, label) in enumerate(self.SCENARIO_OPTIONS):
            self.env_combo.addItem(f"{label}", env_code)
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
                "desc": "Precautionary tilt position",
            },
            {
                "badge": "🟠 Level 2: High / Severe Risk",
                "badge_bg": "#F9731620",
                "badge_border": "#F97316",
                "badge_color": "#FDBA74",
                "desc": "Severe deflection posture",
            },
            {
                "badge": "🔴 Level 3: Extreme / Storm Force",
                "badge_bg": "#EF444420",
                "badge_border": "#EF4444",
                "badge_color": "#FCA5A5",
                "desc": "Critical hazard safety position",
            },
        ]

        info_lbl = QLabel(f"Set 3 threshold tiers for {self.mode_name} and choose the panel angle (in degrees) for each level:")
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
            desc_lbl.setStyleSheet("color: #64748B; font-size: 10px; font-style: italic; border: none;")
            h_row.addWidget(desc_lbl)
            tc_layout.addLayout(h_row)

            # Threshold parameter inputs
            spin_thresh = None
            spin_daily = None

            if self.mode_name == "WIND":
                w_row = QHBoxLayout()
                w_row.setSpacing(10)
                lbl_param = QLabel("Wind Speed Threshold (km/h) >")
                lbl_param.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; min-height: 20px; border: none;")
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
                lbl_r1.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; border: none;")
                r_grid.addWidget(lbl_r1, 0, 0)

                spin_thresh = QDoubleSpinBox()
                spin_thresh.setRange(1.0, 200.0)
                spin_thresh.setSingleStep(2.0)
                default_rate = [5.0, 20.0, 45.0][i]
                spin_thresh.setValue(float(t_data.get("threshold_rate", default_rate)))
                spin_thresh.setSuffix(" mm/h")
                r_grid.addWidget(spin_thresh, 0, 1)

                lbl_r2 = QLabel("OR Daily Accumulation >")
                lbl_r2.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; border: none;")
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
                lbl_param = QLabel("Temperature Threshold (°C) ≤")
                lbl_param.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 700; min-height: 20px; border: none;")
                s_row.addWidget(lbl_param)

                spin_thresh = QDoubleSpinBox()
                spin_thresh.setRange(-40.0, 15.0)
                spin_thresh.setSingleStep(0.5)
                default_s = [3.0, 0.0, -5.0][i]
                spin_thresh.setValue(float(t_data.get("threshold", default_s)))
                spin_thresh.setSuffix(" °C")
                s_row.addWidget(spin_thresh, 1)
                tc_layout.addLayout(s_row)

            # Target Panel Angle (Degrees) & Apply Button
            ang_row = QHBoxLayout()
            ang_row.setSpacing(8)
            lbl_ang = QLabel("Target Panel Angle (°):")
            lbl_ang.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: 700; min-height: 20px; border: none;")
            ang_row.addWidget(lbl_ang)

            default_tx = ["SETANG-65", "SETANG-80", "SETANG-95"][i] if self.mode_name == "WIND" else (
                ["SETANG-110", "SETANG-125", "SETANG-140"][i] if self.mode_name == "RAIN" else
                ["SETANG-115", "SETANG-135", "SETANG-150"][i]
            )
            default_deg = weather_mode_service.setang_to_degree(t_data.get("tx_cmd", default_tx), 0.0)

            angle_spin = QDoubleSpinBox()
            angle_spin.setRange(-60.0, 60.0)
            angle_spin.setSingleStep(5.0)
            angle_spin.setDecimals(1)
            angle_spin.setSuffix(" °")
            angle_spin.setValue(default_deg)
            ang_row.addWidget(angle_spin, 1)

            apply_btn = QPushButton("▶️ Apply Angle")
            apply_btn.setObjectName("presetBtn")
            apply_btn.setToolTip(f"Move panels to Level {i+1} target angle immediately")
            apply_btn.clicked.connect(lambda _, sp=angle_spin: weather_mode_service.send_angle_command(sp.value()))
            ang_row.addWidget(apply_btn)
            tc_layout.addLayout(ang_row)

            # Friendly Degree Presets Row
            pr_row = QHBoxLayout()
            pr_row.setSpacing(6)
            lbl_p = QLabel("Quick Angles:")
            lbl_p.setStyleSheet("color: #64748B; font-size: 10px; font-weight: 600; border: none;")
            pr_row.addWidget(lbl_p)

            degree_presets = [
                ("-30°", -30.0),
                ("-15°", -15.0),
                ("0° (Flat)", 0.0),
                ("+30°", 30.0),
                ("+45°", 45.0),
            ]
            preset_btns = []
            for p_name, deg_val in degree_presets:
                p_btn = QPushButton(p_name)
                p_btn.setObjectName("presetBtn")
                p_btn.clicked.connect(lambda _, d=deg_val, sp=angle_spin: sp.setValue(d))
                pr_row.addWidget(p_btn)
                preset_btns.append(p_btn)
            pr_row.addStretch()
            tc_layout.addLayout(pr_row)

            # Environment scenario row
            env_row = QHBoxLayout()
            env_row.setSpacing(8)
            lbl_e = QLabel("Environment:")
            lbl_e.setStyleSheet("color: #CBD5E1; font-size: 11px; font-weight: 600; border: none;")
            env_row.addWidget(lbl_e)

            env_combo = QComboBox()
            default_env = ["HIGH_WIND", "EXTREME_WIND", "CYCLONE"][i] if self.mode_name == "WIND" else (
                ["RAINY", "HEAVY_RAIN", "HEAVY_RAIN"][i] if self.mode_name == "RAIN" else "COLD"
            )
            cur_env = t_data.get("environment", default_env)
            sel_idx = 0
            for idx, (ecode, elabel) in enumerate(self.SCENARIO_OPTIONS):
                env_combo.addItem(f"{elabel}", ecode)
                if ecode == cur_env:
                    sel_idx = idx
            env_combo.setCurrentIndex(sel_idx)
            env_row.addWidget(env_combo, 1)
            tc_layout.addLayout(env_row)

            layout.addWidget(tier_card)

            self.tier_widgets.append({
                "level": i + 1,
                "label": meta["badge"],
                "spin_thresh": spin_thresh,
                "spin_daily": spin_daily,
                "angle_spin": angle_spin,
                "env_combo": env_combo,
                "apply_btn": apply_btn,
                "preset_btns": preset_btns,
            })

    # -------------------------------------------------------------------------
    # Tab 2: Simultaneous Conditions Angle Overrides (Degrees -> SETANG)
    # -------------------------------------------------------------------------
    def _setup_collisions_tab(self):
        layout = QVBoxLayout(self.tab_collisions_widget)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(12)

        info = QLabel(
            "When two weather thresholds are exceeded at the same time (e.g. High Wind + Heavy Rain),\n"
            "the tracker moves to the priority panel angle (in degrees) configured below:"
        )
        info.setWordWrap(True)
        info.setStyleSheet("color: #94A3B8; font-size: 11px; line-height: 1.4; min-height: 32px;")
        layout.addWidget(info)

        pairs = weather_mode_service.get_all_collision_pairs()
        self.pair_angle_spins = {}
        self.pair_apply_btns = []

        grid = QGridLayout()
        grid.setSpacing(10)

        pair_keys = [
            ("WIND+RAIN", "💨 WIND + 🌧️ RAIN Together:"),
            ("WIND+FLOOD", "💨 WIND + 🌊 FLOOD Together:"),
            ("RAIN+FLOOD", "🌧️ RAIN + 🌊 FLOOD Together:"),
            ("WIND+SNOW", "💨 WIND + ❄️ SNOW Together:"),
            ("RAIN+SNOW", "🌧️ RAIN + ❄️ SNOW Together:"),
        ]

        for row, (pkey, plabel) in enumerate(pair_keys):
            lbl = QLabel(plabel)
            lbl.setStyleSheet("font-size: 11px; font-weight: 700; color: #CBD5E1; min-height: 28px;")
            grid.addWidget(lbl, row, 0)

            deg_val = weather_mode_service.setang_to_degree(pairs.get(pkey, "SETANG-95"), 0.0)
            sp = QDoubleSpinBox()
            sp.setRange(-60.0, 60.0)
            sp.setSingleStep(5.0)
            sp.setDecimals(1)
            sp.setSuffix(" °")
            sp.setValue(deg_val)
            self.pair_angle_spins[pkey] = sp
            grid.addWidget(sp, row, 1)

            btn = QPushButton("Apply Angle")
            btn.setObjectName("presetBtn")
            btn.clicked.connect(lambda _, spin=sp: weather_mode_service.send_angle_command(spin.value()))
            self.pair_apply_btns.append(btn)
            grid.addWidget(btn, row, 2)

        layout.addLayout(grid)
        layout.addStretch()

    # -------------------------------------------------------------------------
    # Actions
    # -------------------------------------------------------------------------
    def _on_save_clicked(self):
        if not auth_service.is_admin():
            QMessageBox.warning(self, "Unauthorized", "Administrator authentication required to save settings.")
            return

        cfg = weather_mode_service.get_mode_config(self.mode_name)
        cfg["enabled"] = self.enable_check.isChecked()

        if self.mode_name == "FLOOD":
            cfg["threshold"] = 1.0
            cfg["tx_cmd"] = weather_mode_service.degree_to_setang(self.angle_spin.value())
            cfg["environment"] = self.env_combo.currentData()
        else:
            thresholds = []
            for tw in self.tier_widgets:
                deg_val = tw["angle_spin"].value()
                tx_cmd = weather_mode_service.degree_to_setang(deg_val)
                t_dict = {
                    "level": tw["level"],
                    "label": tw["label"],
                    "tx_cmd": tx_cmd,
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

        # Persist recovery verify minutes + mode config + collision angles
        weather_mode_service.set_recovery_verify_minutes(self.recovery_spin.value())
        weather_mode_service.update_mode_config(self.mode_name, cfg)

        for pkey, sp in self.pair_angle_spins.items():
            weather_mode_service.set_collision_pair_tx(pkey, weather_mode_service.degree_to_setang(sp.value()))

        QMessageBox.information(
            self,
            "Settings Saved",
            f"Saved {self.mode_name} threshold settings, target panel angles (°), and {self.recovery_spin.value():.1f} min Track recovery verification time.",
        )
        self.accept()

    def _on_start_clicked(self):
        if not auth_service.is_admin():
            QMessageBox.warning(self, "Unauthorized", "Administrator authentication required.")
            return

        if self.mode_name == "FLOOD":
            deg_val = self.angle_spin.value()
            env = self.env_combo.currentData()
        else:
            if self.tier_widgets:
                deg_val = self.tier_widgets[0]["angle_spin"].value()
                env = self.tier_widgets[0]["env_combo"].currentData()
            else:
                deg_val = 0.0
                env = "NORMAL_SUNNY"

        weather_mode_service.send_angle_command(deg_val)
        if env:
            weather_mode_service.activate_scenario(env)

        QMessageBox.information(
            self,
            "Mode Activated",
            f"Panel target angle set to {deg_val:+.1f}°\nDashboard environment activated.",
        )
        self.accept()
