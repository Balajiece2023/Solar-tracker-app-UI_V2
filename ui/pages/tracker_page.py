"""Solar Tracker dedicated control, precision kinematics, and diagnostics page."""

import math
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
    QDoubleSpinBox,
    QSlider,
    QScrollArea,
    QStackedLayout,
    QSizePolicy,
)
from PySide6.QtGui import QFont, QColor
from ui.components.real_solar_panel_tracker import RealSolarPanelTracker
from ui.components.full_screen_scenario_background import FullScreenScenarioBackground
from ui.components.automotive_kpi_tile import AutomotiveKpiTile
from models.tracker_model import TrackerData
from core.signals import signals
from scenario_engine.scenario_manager import scenario_manager
from scenario_engine.scenario_state import ScenarioCompositeState
from ui.themes.theme_manager import theme_manager
from services.auth_service import auth_service, UserRole
from services.weather_mode_service import weather_mode_service
from ui.dialogs.admin_login_dialog import AdminLoginDialog
from ui.dialogs.position_modes_config_dialog import PositionModesConfigDialog
from ui.dialogs.weather_mode_config_dialog import WeatherModeConfigDialog


class TrackerPage(QWidget):
    """
    Dedicated Immersive Solar Tracker Intelligence & Actuator Control Deck:
    - Layer 0: Full-Screen living environmental scenario background
    - Layer 1: Frosted glassmorphism dashboard
      - Top telemetry narrative bar with active mode and interlocks status
      - Hero Actuator & Kinematics Canvas featuring RealSolarPanelTracker
        (monocrystalline PV wafer cells, CAD electric motor housing, live motor HUD,
        active slew rotation ring, and overcurrent smoke effect)
      - Interactive Actuator Command & Jogging Deck (continuous angle slider, numeric setpoint,
        jog East/West, and one-touch astronomical presets)
      - 6 Automotive Diagnostic Kinematics & Health KPI Tiles
    """

    def __init__(self, parent=None):
        super().__init__(parent)

        # -------------------------------------------------------------
        # Root Stacked Layout for Living Depth
        # -------------------------------------------------------------
        stacked = QStackedLayout(self)
        stacked.setStackingMode(QStackedLayout.StackAll)

        # Layer 0: Full-Screen Living Environmental Background Canvas
        self.background_canvas = FullScreenScenarioBackground(self)
        stacked.addWidget(self.background_canvas)
        self.background_canvas.lower()

        # Layer 1: Foreground Glassmorphism Control Deck
        self.scroll_area = QScrollArea(self)
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setFrameShape(QFrame.NoFrame)
        self.scroll_area.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                background: transparent;
                border: none;
            }
            QScrollBar:vertical {
                background: rgba(15, 23, 42, 0.40);
                width: 10px;
                border-radius: 5px;
            }
            QScrollBar::handle:vertical {
                background: rgba(255, 255, 255, 0.25);
                border-radius: 5px;
            }
        """)
        self.scroll_area.viewport().setStyleSheet("background: transparent;")
        self.scroll_area.viewport().setAttribute(Qt.WA_TranslucentBackground, True)

        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.container.setAttribute(Qt.WA_TranslucentBackground, True)
        self.content_layout = QVBoxLayout(self.container)
        self.content_layout.setContentsMargins(20, 16, 20, 24)
        self.content_layout.setSpacing(16)

        # State tracking
        self._current_angle: float = 0.0
        self._target_angle: float = 0.0
        self._motor_state: str = "IDLE"
        self._mode_str: str = "AUTO_TRACKING"

        # -------------------------------------------------------------
        # 1. Top Narrative & Status Action Bar
        # -------------------------------------------------------------
        self.top_bar = self._create_top_bar()
        self.content_layout.addWidget(self.top_bar)

        # -------------------------------------------------------------
        # 2. Main Hero Section (Visualizer Left + Command Deck Right)
        # -------------------------------------------------------------
        main_row = QHBoxLayout()
        main_row.setSpacing(16)

        # Left Card: Hero Solar Tracker & Motor Canvas
        self.viz_card = self._create_visualizer_card()
        main_row.addWidget(self.viz_card, 53)

        # Right Card: Position & Mode Control Deck
        self.ctrl_card = self._create_control_deck()
        main_row.addWidget(self.ctrl_card, 47)

        self.content_layout.addLayout(main_row)

        # -------------------------------------------------------------
        # 3. Bottom Diagnostics & Kinematics KPI Tiles Grid
        # -------------------------------------------------------------
        self.diag_grid = self._create_diagnostics_grid()
        self.content_layout.addWidget(self.diag_grid)

        # Complete layout hierarchy
        self.scroll_area.setWidget(self.container)
        stacked.addWidget(self.scroll_area)
        stacked.setCurrentWidget(self.scroll_area)

        # Connect signals
        signals.tracker_data_updated.connect(self.update_data)
        scenario_manager.scenario_changed.connect(self._on_scenario_changed)
        theme_manager.theme_changed.connect(self._on_theme_changed)
        auth_service.role_changed.connect(self._update_auth_ui)

        # Apply initial theme glassmorphism and role access state
        self._apply_theme_glassmorphism()
        self._update_auth_ui(auth_service.current_role.value)

    def _get_glass_style(self, opacity: float = 0.55, border_radius: int = 14) -> str:
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state
        return theme.get_glass_style(opacity=opacity, border_radius=border_radius, scenario_state=sc_state)

    def _on_theme_changed(self, theme):
        self._apply_theme_glassmorphism()
        self.update()

    def _apply_theme_glassmorphism(self):
        theme = theme_manager.current_theme
        sc_state = scenario_manager.current_state
        is_light = not theme.is_dark and getattr(sc_state.primary_scenario, "name", "") not in ("NIGHT", "CYCLONE")

        if hasattr(self, "top_bar"):
            self.top_bar.setStyleSheet(f"QFrame#topBarFrame {{ {self._get_glass_style(0.55, 12)} }}")
        if hasattr(self, "viz_card"):
            self.viz_card.setStyleSheet(f"QFrame#vizCardFrame {{ {self._get_glass_style(0.45, 14)} }}")
        if hasattr(self, "ctrl_card"):
            self.ctrl_card.setStyleSheet(f"QFrame#ctrlDeckFrame {{ {self._get_glass_style(0.55, 14)} }}")
        if hasattr(self, "diag_grid"):
            self.diag_grid.setStyleSheet(f"QFrame#diagCardFrame {{ {self._get_glass_style(0.50, 14)} }}")
        if hasattr(self, "footer_frame"):
            self.footer_frame.setStyleSheet(
                f"QFrame#footerFrame {{ {self._get_glass_style(0.45, 10)} }} "
                f"QFrame#footerFrame QLabel {{ background: transparent; border: none; }}"
            )
        if hasattr(self, "setpoint_box"):
            self.setpoint_box.setStyleSheet(f"QFrame#setpointBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }} QFrame#setpointBox QLabel {{ background: transparent; border: none; }}")
        if hasattr(self, "gen_mode_box"):
            self.gen_mode_box.setStyleSheet(f"QFrame#genModeBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }} QFrame#genModeBox QLabel {{ background: transparent; border: none; }}")
        if hasattr(self, "pos_mode_box"):
            self.pos_mode_box.setStyleSheet(f"QFrame#posModeBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }} QFrame#posModeBox QLabel {{ background: transparent; border: none; }}")
        if hasattr(self, "row_box"):
            self.row_box.setStyleSheet(f"QFrame#rowBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }}")

        hdr_col = "#0F172A" if is_light else "#F8FAFC"
        sub_col = "#475569" if is_light else "#94A3B8"
        sep_col = "rgba(15, 23, 42, 0.14)" if is_light else "rgba(255, 255, 255, 0.14)"

        if hasattr(self, "h_title"):
            self.h_title.setStyleSheet(f"font-size: 13px; font-weight: 800; color: {hdr_col}; letter-spacing: 0.5px;")
        if hasattr(self, "h_sub"):
            self.h_sub.setStyleSheet(f"font-size: 11px; color: {sub_col};")
        if hasattr(self, "v_title"):
            self.v_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #0284C7; letter-spacing: 0.8px;" if is_light else "font-size: 11px; font-weight: 800; color: #38BDF8; letter-spacing: 0.8px;")
        if hasattr(self, "badge_sub"):
            self.badge_sub.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {sub_col};")
        if hasattr(self, "cl_title"):
            self.cl_title.setStyleSheet(f"font-size: 11px; font-weight: 800; color: #D97706; letter-spacing: 0.8px;" if is_light else "font-size: 11px; font-weight: 800; color: #F59E0B; letter-spacing: 0.8px;")
        if hasattr(self, "sec_title"):
            self.sec_title.setStyleSheet(f"font-size: 11px; font-weight: 800; color: #059669; letter-spacing: 0.8px;" if is_light else "font-size: 11px; font-weight: 800; color: #10B981; letter-spacing: 0.8px;")

        if hasattr(self, "sp_lbl"):
            self.sp_lbl.setStyleSheet(f"font-size: 11px; font-weight: 700; color: {hdr_col};")
        if hasattr(self, "gmb_lbl"):
            self.gmb_lbl.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {sub_col};")
        if hasattr(self, "pm_lbl"):
            self.pm_lbl.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {sub_col};")
        if hasattr(self, "target_value_display"):
            self.target_value_display.setStyleSheet("font-size: 13px; font-weight: 800; color: #0284C7;" if is_light else "font-size: 13px; font-weight: 800; color: #00F0FF;")

        # Inputs
        if hasattr(self, "target_spin"):
            spin_bg = "rgba(255, 255, 255, 0.85)" if is_light else "#0F172A"
            spin_border = "#CBD5E1" if is_light else "rgba(255, 255, 255, 0.20)"
            spin_color = "#0F172A" if is_light else "#FFFFFF"
            self.target_spin.setStyleSheet(f"QDoubleSpinBox {{ background-color: {spin_bg}; border: 1px solid {spin_border}; border-radius: 6px; color: {spin_color}; font-size: 12px; font-weight: 700; padding: 5px 8px; }}")

        if hasattr(self, "rows"):
            row_bg = "rgba(255, 255, 255, 0.70)" if is_light else "rgba(15, 23, 42, 0.45)"
            row_border = "#E2E8F0" if is_light else "rgba(255, 255, 255, 0.08)"
            for rf in self.rows:
                rf.setStyleSheet(f"background-color: {row_bg}; border: 1px solid {row_border}; border-radius: 6px; padding: 4px 8px;")
                if hasattr(rf, "t"):
                    rf.t.setStyleSheet(f"font-size: 11px; color: {sub_col}; font-weight: 600; background: transparent; border: none;")
                if hasattr(rf, "v"):
                    rf.v.setStyleSheet(f"font-size: 11px; color: {hdr_col}; font-weight: 700; background: transparent; border: none;")

        for fl_cap in getattr(self, "_foot_captions", []):
            fl_cap.setStyleSheet(f"font-size: 9px; font-weight: 800; color: {sub_col}; letter-spacing: 0.7px; background: transparent; border: none;")
        for fsep in getattr(self, "_foot_seps", []):
            fsep.setStyleSheet(f"background-color: {sep_col}; border: none; max-width: 1px;")

        if hasattr(self, "foot_angle"):
            self.foot_angle.setStyleSheet("font-size: 16px; font-weight: 800; color: #0284C7; background: transparent; border: none;" if is_light else "font-size: 16px; font-weight: 800; color: #00F0FF; background: transparent; border: none;")
        if hasattr(self, "foot_tgt"):
            self.foot_tgt.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {hdr_col}; background: transparent; border: none;")
        if hasattr(self, "foot_err"):
            self.foot_err.setStyleSheet("font-size: 16px; font-weight: 800; color: #059669; background: transparent; border: none;" if is_light else "font-size: 16px; font-weight: 800; color: #10B981; background: transparent; border: none;")

    def _on_scenario_changed(self, state: ScenarioCompositeState):
        sc_col = state.atmosphere.accent_glow
        if state.is_demo_mode:
            self.mode_badge.setText(f"🧪 DEMO: {state.primary_scenario.value.replace('_', ' ')}")
            self.mode_badge.setStyleSheet(f"font-size: 11px; font-weight: 800; color: {sc_col}; letter-spacing: 0.5px;")
        self._apply_theme_glassmorphism()
        self.update()

    # -------------------------------------------------------------
    # UI BUILDERS
    # -------------------------------------------------------------
    def _create_top_bar(self) -> QFrame:
        bar = QFrame()
        bar.setObjectName("topBarFrame")
        bar.setStyleSheet("""
            QFrame#topBarFrame {
                background-color: rgba(15, 23, 42, 0.65);
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 12px;
            }
        """)
        main_vl = QVBoxLayout(bar)
        main_vl.setContentsMargins(14, 10, 14, 10)
        main_vl.setSpacing(8)

        # Row 1: Title & Operational Status Badges
        row1 = QHBoxLayout()
        row1.setSpacing(10)

        icon_lbl = QLabel("☀️")
        icon_lbl.setFont(QFont("Segoe UI Emoji", 15))
        icon_lbl.setStyleSheet("background: transparent; border: none;")
        row1.addWidget(icon_lbl)

        title_box = QVBoxLayout()
        title_box.setSpacing(1)
        self.h_title = QLabel("SOLAR TRACKER & POSITION CONTROL")
        self.h_title.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.h_title.setMinimumWidth(0)
        self.h_title.setStyleSheet("font-size: 13px; font-weight: 800; color: #FFFFFF; letter-spacing: 0.5px;")
        self.h_sub = QLabel("Closed-Loop Azimuth / Zenith Tracker • Drive Monitoring")
        self.h_sub.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Preferred)
        self.h_sub.setMinimumWidth(0)
        self.h_sub.setStyleSheet("font-size: 11px; color: #94A3B8;")
        title_box.addWidget(self.h_title)
        title_box.addWidget(self.h_sub)
        row1.addLayout(title_box, 1)

        self.mode_badge = QLabel("● MODE: AUTO TRACKING")
        self.mode_badge.setStyleSheet("font-size: 11px; font-weight: 800; color: #00F0FF; letter-spacing: 0.5px; background: rgba(0, 240, 255, 0.10); border: 1px solid rgba(0, 240, 255, 0.30); border-radius: 6px; padding: 4px 10px;")
        row1.addWidget(self.mode_badge)

        self.interlock_badge = QLabel("● INTERLOCKS: ARMED")
        self.interlock_badge.setStyleSheet("font-size: 11px; font-weight: 800; color: #10B981; letter-spacing: 0.5px; background: rgba(16, 185, 129, 0.10); border: 1px solid rgba(16, 185, 129, 0.30); border-radius: 6px; padding: 4px 10px;")
        row1.addWidget(self.interlock_badge)
        main_vl.addLayout(row1)

        # Row 2: Weather Modes Strip + Quick Actions (prevents horizontal overflow!)
        hl = QHBoxLayout()
        hl.setSpacing(8)

        # Weather Modes Quick Access Strip
        self.weather_mode_buttons = []
        for m_code in ["WIND", "RAIN", "FLOOD", "SNOW"]:
            m_icon = {"WIND": "💨", "RAIN": "🌧️", "FLOOD": "🌊", "SNOW": "❄️"}[m_code]
            wm_btn = QPushButton(f"{m_icon} {m_code}")
            wm_btn.setToolTip(f"Open {m_code} Mode threshold, TX command & environment configuration")
            wm_btn.setStyleSheet("""
                QPushButton {
                    background-color: rgba(30, 41, 59, 0.65);
                    border: 1px solid rgba(255, 255, 255, 0.15);
                    color: #E2E8F0;
                    border-radius: 6px;
                    font-weight: 700;
                    font-size: 10px;
                    padding: 5px 10px;
                }
                QPushButton:hover {
                    background-color: rgba(2, 132, 199, 0.25);
                    border-color: #38BDF8;
                    color: #38BDF8;
                }
            """)
            wm_btn.clicked.connect(lambda _, code=m_code: WeatherModeConfigDialog(code, self).exec())
            hl.addWidget(wm_btn)
            self.weather_mode_buttons.append(wm_btn)

        hl.addStretch()

        # Quick Operating Mode Buttons
        self.auto_btn = QPushButton("⚡ Auto Track")
        self.auto_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #06B6D4);
                color: #FFFFFF;
                font-weight: 800;
                font-size: 11px;
                border: none;
                border-radius: 7px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369A1, stop:1 #0891B2);
            }
        """)
        self.auto_btn.clicked.connect(lambda: signals.tracker_command_sent.emit("auto", 0.0))
        hl.addWidget(self.auto_btn)

        self.stow_btn = QPushButton("🛡️ Stow (0°)")
        self.stow_btn.setStyleSheet("""
            QPushButton {
                background-color: rgba(30, 41, 59, 0.70);
                border: 1px solid rgba(255, 255, 255, 0.18);
                color: #F1F5F9;
                font-weight: 700;
                font-size: 11px;
                border-radius: 7px;
                padding: 6px 14px;
            }
            QPushButton:hover {
                background-color: rgba(245, 158, 11, 0.25);
                border-color: #F59E0B;
                color: #F59E0B;
            }
        """)
        self.stow_btn.clicked.connect(lambda: signals.tracker_command_sent.emit("stow", 0.0))
        hl.addWidget(self.stow_btn)

        main_vl.addLayout(hl)
        return bar

    def _create_visualizer_card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("vizCardFrame")
        card.setStyleSheet(self._get_glass_style(0.45, 14))
        vl = QVBoxLayout(card)
        vl.setContentsMargins(14, 12, 14, 14)
        vl.setSpacing(10)

        # Header Strip
        top_h = QHBoxLayout()
        self.v_title = QLabel("TRACKER & MOTOR VISUALIZATION")
        self.v_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #38BDF8; letter-spacing: 0.8px;")
        top_h.addWidget(self.v_title)

        top_h.addStretch()

        self.badge_sub = QLabel("DRIVE MOTOR & GEAR SYSTEM")
        self.badge_sub.setStyleSheet("font-size: 10px; font-weight: 700; color: #94A3B8;")
        top_h.addWidget(self.badge_sub)
        vl.addLayout(top_h)

        # Canvas: The precision-engineered RealSolarPanelTracker
        self.visualizer = RealSolarPanelTracker(self)
        self.visualizer.setMinimumHeight(420)
        vl.addWidget(self.visualizer, 1)

        # Clean Compact Footer Strip: Measured | Target | Tracking Error
        self.footer_frame = QFrame()
        self.footer_frame.setObjectName("footerFrame")
        self.footer_frame.setFixedHeight(58)
        self.footer_frame.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        fl = QHBoxLayout(self.footer_frame)
        fl.setContentsMargins(16, 6, 16, 6)
        fl.setSpacing(12)

        self._foot_captions = []
        self._foot_seps = []

        def _make_foot_metric(caption_text: str, init_val: str, val_color: str):
            box = QVBoxLayout()
            box.setContentsMargins(0, 0, 0, 0)
            box.setSpacing(2)
            cap = QLabel(caption_text)
            cap.setAlignment(Qt.AlignCenter)
            cap.setStyleSheet("font-size: 9px; font-weight: 800; color: #94A3B8; letter-spacing: 0.7px; background: transparent; border: none;")
            val_lbl = QLabel(init_val)
            val_lbl.setAlignment(Qt.AlignCenter)
            val_lbl.setStyleSheet(f"font-size: 16px; font-weight: 800; color: {val_color}; background: transparent; border: none;")
            box.addWidget(cap)
            box.addWidget(val_lbl)
            self._foot_captions.append(cap)
            return box, val_lbl

        m_box, self.foot_angle = _make_foot_metric("MEASURED ANGLE", "+0.0°", "#00F0FF")
        fl.addLayout(m_box, 1)

        sep1 = QFrame()
        sep1.setFrameShape(QFrame.VLine)
        sep1.setFixedHeight(32)
        fl.addWidget(sep1)
        self._foot_seps.append(sep1)

        t_box, self.foot_tgt = _make_foot_metric("TARGET ANGLE", "0.0°", "#F8FAFC")
        fl.addLayout(t_box, 1)

        sep2 = QFrame()
        sep2.setFrameShape(QFrame.VLine)
        sep2.setFixedHeight(32)
        fl.addWidget(sep2)
        self._foot_seps.append(sep2)

        e_box, self.foot_err = _make_foot_metric("TRACKING ERROR", "0.00°", "#10B981")
        fl.addLayout(e_box, 1)

        vl.addWidget(self.footer_frame, 0)

        return card

    def _create_control_deck(self) -> QFrame:
        card = QFrame()
        card.setObjectName("ctrlDeckFrame")
        card.setStyleSheet(self._get_glass_style(0.55, 14))
        cl = QVBoxLayout(card)
        cl.setContentsMargins(18, 14, 18, 14)
        cl.setSpacing(10)

        # Header
        h_box = QHBoxLayout()
        self.cl_title = QLabel("POSITIONING & OPERATING MODE CONTROL")
        self.cl_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #F59E0B; letter-spacing: 0.8px;")
        h_box.addWidget(self.cl_title)
        h_box.addStretch()
        cl.addLayout(h_box)

        # -------------------------------------------------------------
        # Security Status & Gatekeeper Banner
        # -------------------------------------------------------------
        self.auth_banner = QFrame()
        self.auth_banner.setObjectName("authBanner")
        ab_layout = QHBoxLayout(self.auth_banner)
        ab_layout.setContentsMargins(10, 6, 10, 6)
        ab_layout.setSpacing(8)

        self.auth_icon = QLabel("🔒")
        self.auth_icon.setStyleSheet("font-size: 15px; background: transparent;")
        ab_layout.addWidget(self.auth_icon)

        ab_text_box = QVBoxLayout()
        ab_text_box.setSpacing(1)
        self.auth_title = QLabel("View-Only Mode")
        self.auth_sub = QLabel("Admin authorization required for position & mode controls")
        ab_text_box.addWidget(self.auth_title)
        ab_text_box.addWidget(self.auth_sub)
        ab_layout.addLayout(ab_text_box, 1)

        self.auth_action_btn = QPushButton("🔑 Unlock Admin")
        self.auth_action_btn.setStyleSheet("""
            QPushButton {
                background: rgba(2, 132, 199, 0.25);
                border: 1px solid #38BDF8;
                border-radius: 6px;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 10px;
                padding: 4px 10px;
            }
            QPushButton:hover {
                background: #0284C7;
            }
        """)
        self.auth_action_btn.clicked.connect(self._on_auth_banner_action)
        ab_layout.addWidget(self.auth_action_btn)
        cl.addWidget(self.auth_banner)

        # -------------------------------------------------------------
        # Section 1: General Operating Modes (V1 Protocol: LP-0,1 / LP-1,0)
        # -------------------------------------------------------------
        self.gen_mode_box = QFrame()
        self.gen_mode_box.setObjectName("genModeBox")
        self.gen_mode_box.setStyleSheet(f"QFrame#genModeBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }}")
        gmb_layout = QVBoxLayout(self.gen_mode_box)
        gmb_layout.setContentsMargins(6, 4, 6, 4)
        gmb_layout.setSpacing(6)

        self.gmb_lbl = QLabel("General Modes (Hardware Command):")
        self.gmb_lbl.setStyleSheet("font-size: 10px; font-weight: 700; color: #CBD5E1;")
        gmb_layout.addWidget(self.gmb_lbl)

        gm_row = QHBoxLayout()
        gm_row.setSpacing(6)

        gm_btn_style = """
            QPushButton {
                background-color: #1E293B;
                border: 1px solid rgba(255, 255, 255, 0.15);
                border-radius: 6px;
                color: #F1F5F9;
                font-weight: 700;
                font-size: 10px;
                padding: 6px 6px;
            }
            QPushButton:hover {
                background-color: rgba(2, 132, 199, 0.30);
                border-color: #38BDF8;
                color: #38BDF8;
            }
            QPushButton:disabled {
                background-color: #0F172A;
                color: #64748B;
                border-color: #334155;
            }
        """

        self.btn_track = QPushButton("☀️ TRACK (LP-0,1)")
        self.btn_track.setStyleSheet(gm_btn_style)
        self.btn_track.setToolTip("Transmit LP-0,1 (Auto Sun Tracking)")
        self.btn_track.clicked.connect(lambda: weather_mode_service.send_tx_command("LP-0,1"))
        gm_row.addWidget(self.btn_track)

        self.btn_test = QPushButton("🔄 TEST (LP-1,0)")
        self.btn_test.setStyleSheet(gm_btn_style)
        self.btn_test.setToolTip("Transmit LP-1,0 (Continuous Loop Test Mode)")
        self.btn_test.clicked.connect(lambda: weather_mode_service.send_tx_command("LP-1,0"))
        gm_row.addWidget(self.btn_test)

        self.btn_stow_cmd = QPushButton("🛑 STOW (LP-0,0)")
        self.btn_stow_cmd.setStyleSheet(gm_btn_style)
        self.btn_stow_cmd.setToolTip("Transmit LP-0,0 (Hold & Stow Safe)")
        self.btn_stow_cmd.clicked.connect(lambda: weather_mode_service.send_tx_command("LP-0,0"))
        gm_row.addWidget(self.btn_stow_cmd)

        gmb_layout.addLayout(gm_row)
        cl.addWidget(self.gen_mode_box)

        # -------------------------------------------------------------
        # Section 2: Position Modes (EAST, WEST, FLAT with configurable TX)
        # -------------------------------------------------------------
        self.pos_mode_box = QFrame()
        self.pos_mode_box.setObjectName("posModeBox")
        self.pos_mode_box.setStyleSheet(f"QFrame#posModeBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }}")
        pmb_layout = QVBoxLayout(self.pos_mode_box)
        pmb_layout.setContentsMargins(6, 4, 6, 4)
        pmb_layout.setSpacing(6)

        pm_header = QHBoxLayout()
        self.pm_lbl = QLabel("Calibrated Position Modes:")
        self.pm_lbl.setStyleSheet("font-size: 10px; font-weight: 700; color: #CBD5E1;")
        pm_header.addWidget(self.pm_lbl)
        pm_header.addStretch()

        self.btn_pos_cfg = QPushButton("⚙️ Edit TX")
        self.btn_pos_cfg.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: 1px solid #38BDF860;
                border-radius: 4px;
                color: #38BDF8;
                font-size: 9px;
                font-weight: 700;
                padding: 2px 6px;
            }
            QPushButton:hover {
                background: #0284C720;
            }
            QPushButton:disabled {
                color: #64748B;
                border-color: #334155;
            }
        """)
        self.btn_pos_cfg.clicked.connect(self._open_position_config)
        pm_header.addWidget(self.btn_pos_cfg)
        pmb_layout.addLayout(pm_header)

        pm_row = QHBoxLayout()
        pm_row.setSpacing(6)

        self.btn_east = QPushButton("🌅 EAST (-45°)")
        self.btn_east.setStyleSheet(gm_btn_style)
        self.btn_east.setToolTip("Transmit Configured East Command (default SETANG-50)")
        self.btn_east.clicked.connect(self._send_east_cmd)
        pm_row.addWidget(self.btn_east)

        self.btn_flat = QPushButton("☀️ FLAT (0°)")
        self.btn_flat.setStyleSheet(gm_btn_style)
        self.btn_flat.setToolTip("Transmit Configured Flat Command (default SETANG-95)")
        self.btn_flat.clicked.connect(self._send_flat_cmd)
        pm_row.addWidget(self.btn_flat)

        self.btn_west = QPushButton("🌇 WEST (+45°)")
        self.btn_west.setStyleSheet(gm_btn_style)
        self.btn_west.setToolTip("Transmit Configured West Command (default SETANG-140)")
        self.btn_west.clicked.connect(self._send_west_cmd)
        pm_row.addWidget(self.btn_west)

        pmb_layout.addLayout(pm_row)
        cl.addWidget(self.pos_mode_box)

        # -------------------------------------------------------------
        # Section A: Target Angle Setpoint Slider & Spinbox
        # -------------------------------------------------------------
        self.setpoint_box = QFrame()
        self.setpoint_box.setObjectName("setpointBox")
        self.setpoint_box.setStyleSheet(f"QFrame#setpointBox {{ {self._get_glass_style(0.40, 10)} padding: 8px; }}")
        sp_layout = QVBoxLayout(self.setpoint_box)
        sp_layout.setContentsMargins(6, 4, 6, 4)
        sp_layout.setSpacing(6)

        sp_header = QHBoxLayout()
        self.sp_lbl = QLabel("Target Angle Setpoint (-60° to +60°):")
        self.sp_lbl.setStyleSheet("font-size: 11px; font-weight: 700; color: #E2E8F0;")
        sp_header.addWidget(self.sp_lbl)

        self.target_value_display = QLabel("0.0°")
        self.target_value_display.setStyleSheet("font-size: 13px; font-weight: 800; color: #00F0FF;")
        sp_header.addStretch()
        sp_header.addWidget(self.target_value_display)
        sp_layout.addLayout(sp_header)

        # Angle Slider (-60 to +60)
        self.target_slider = QSlider(Qt.Horizontal)
        self.target_slider.setRange(-60, 60)
        self.target_slider.setValue(0)
        self.target_slider.setTickPosition(QSlider.TicksBelow)
        self.target_slider.setTickInterval(15)
        self.target_slider.setStyleSheet("""
            QSlider::groove:horizontal {
                height: 8px;
                background: #1E293B;
                border-radius: 4px;
            }
            QSlider::sub-page:horizontal {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #06B6D4);
                border-radius: 4px;
            }
            QSlider::handle:horizontal {
                background: #00F0FF;
                border: 2px solid #FFFFFF;
                width: 18px;
                margin-top: -5px;
                margin-bottom: -5px;
                border-radius: 9px;
            }
            QSlider::handle:horizontal:hover {
                background: #38BDF8;
            }
        """)
        self.target_slider.valueChanged.connect(self._on_slider_changed)
        sp_layout.addWidget(self.target_slider)

        # Numerical Input & Apply Button
        num_layout = QHBoxLayout()
        self.target_spin = QDoubleSpinBox()
        self.target_spin.setRange(-60.0, 60.0)
        self.target_spin.setSingleStep(0.5)
        self.target_spin.setValue(0.0)
        self.target_spin.setStyleSheet("""
            QDoubleSpinBox {
                background-color: #0F172A;
                border: 1px solid rgba(255, 255, 255, 0.20);
                border-radius: 6px;
                color: #FFFFFF;
                font-size: 12px;
                font-weight: 700;
                padding: 5px 8px;
            }
            QDoubleSpinBox:disabled {
                background-color: #0F172A;
                color: #64748B;
                border-color: #334155;
            }
        """)
        self.target_spin.valueChanged.connect(self._on_spin_changed)
        num_layout.addWidget(self.target_spin, 1)

        self.set_tgt_btn = QPushButton("Apply Setpoint")
        self.set_tgt_btn.setStyleSheet("""
            QPushButton {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #06B6D4);
                color: #FFFFFF;
                font-weight: 800;
                font-size: 11px;
                border: none;
                border-radius: 6px;
                padding: 7px 16px;
            }
            QPushButton:hover {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0369A1, stop:1 #0891B2);
            }
            QPushButton:disabled {
                background-color: #334155;
                color: #64748B;
            }
        """)
        self.set_tgt_btn.clicked.connect(self._on_set_target)
        num_layout.addWidget(self.set_tgt_btn)
        sp_layout.addLayout(num_layout)

        cl.addWidget(self.setpoint_box)

        # -------------------------------------------------------------
        # Section B: Position & Drive Telemetry Rows (Data Frame Synced)
        # -------------------------------------------------------------
        self.row_box = QFrame()
        self.row_box.setObjectName("rowBox")
        self.row_box.setStyleSheet(f"QFrame#rowBox {{ {self._get_glass_style(0.40, 10)} padding: 6px; }}")
        rb_layout = QVBoxLayout(self.row_box)
        rb_layout.setContentsMargins(6, 4, 6, 4)
        rb_layout.setSpacing(6)

        self.cur_angle_lbl = self._create_row("Actual Measured Position", "0.0°")
        self.tgt_angle_lbl = self._create_row("Target Setpoint", "0.0°")
        self.err_lbl = self._create_row("Positioning Error", "0.0°")
        self.motor_i_lbl = self._create_row("Motor Current Draw", "0.00 A")
        self.motor_v_lbl = self._create_row("Motor Terminal Voltage", "0.0 V")

        self.rows = [
            self.cur_angle_lbl,
            self.tgt_angle_lbl,
            self.err_lbl,
            self.motor_i_lbl,
            self.motor_v_lbl,
        ]

        for r in self.rows:
            rb_layout.addWidget(r)

        cl.addWidget(self.row_box)
        cl.addStretch()

        # Register all admin-only control buttons
        self._admin_controls = [
            getattr(self, "auto_btn", None),
            getattr(self, "stow_btn", None),
            self.btn_track,
            self.btn_test,
            self.btn_stow_cmd,
            self.btn_east,
            self.btn_flat,
            self.btn_west,
            self.btn_pos_cfg,
            self.target_slider,
            self.target_spin,
            self.set_tgt_btn,
        ]

        return card

    @Slot(str)
    def _update_auth_ui(self, role: str):
        is_admin = auth_service.is_admin()
        if hasattr(self, "_admin_controls"):
            for ctrl in self._admin_controls:
                if ctrl:
                    ctrl.setEnabled(is_admin)

        if hasattr(self, "auth_banner"):
            if is_admin:
                self.auth_icon.setText("🛡️")
                self.auth_title.setText("ADMIN MODE ACTIVE")
                self.auth_sub.setText("Position & operating mode controls unlocked")
                self.auth_action_btn.setText("🚪 Logout")
                self.auth_banner.setStyleSheet("""
                    QFrame#authBanner {
                        background-color: rgba(2, 132, 199, 0.18);
                        border: 1px solid #0284C7;
                        border-radius: 8px;
                    }
                """)
                self.auth_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #38BDF8;")
                self.auth_sub.setStyleSheet("font-size: 10px; color: #94A3B8;")
            else:
                self.auth_icon.setText("🔒")
                self.auth_title.setText("VIEW-ONLY MODE")
                self.auth_sub.setText("Admin authorization required for position & mode controls")
                self.auth_action_btn.setText("🔑 Unlock Admin")
                self.auth_banner.setStyleSheet("""
                    QFrame#authBanner {
                        background-color: rgba(245, 158, 11, 0.14);
                        border: 1px solid rgba(245, 158, 11, 0.50);
                        border-radius: 8px;
                    }
                """)
                self.auth_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #F59E0B;")
                self.auth_sub.setStyleSheet("font-size: 10px; color: #E2E8F0;")

    def _on_auth_banner_action(self):
        if auth_service.is_admin():
            auth_service.logout()
        else:
            dlg = AdminLoginDialog(self)
            dlg.exec()

    def _open_position_config(self):
        dlg = PositionModesConfigDialog(self)
        dlg.exec()

    def _send_east_cmd(self):
        cmd = weather_mode_service.get_position_modes().get("east_tx", "SETANG-50")
        weather_mode_service.send_tx_command(cmd)

    def _send_flat_cmd(self):
        cmd = weather_mode_service.get_position_modes().get("flat_tx", "SETANG-95")
        weather_mode_service.send_tx_command(cmd)

    def _send_west_cmd(self):
        cmd = weather_mode_service.get_position_modes().get("west_tx", "SETANG-140")
        weather_mode_service.send_tx_command(cmd)

    def _create_diagnostics_grid(self) -> QFrame:
        card = QFrame()
        card.setObjectName("diagCardFrame")
        card.setStyleSheet("""
            QFrame#diagCardFrame {
                background-color: rgba(15, 23, 42, 0.65);
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 14px;
            }
        """)
        vl = QVBoxLayout(card)
        vl.setContentsMargins(16, 12, 16, 16)
        vl.setSpacing(12)

        # Section Header
        hdr = QHBoxLayout()
        self.sec_title = QLabel("TRACKER POSITIONING & HARDWARE DIAGNOSTICS")
        self.sec_title.setStyleSheet("font-size: 11px; font-weight: 800; color: #10B981; letter-spacing: 0.8px;")
        hdr.addWidget(self.sec_title)
        hdr.addStretch()
        vl.addLayout(hdr)

        grid = QGridLayout()
        grid.setSpacing(12)

        self.kpi_pos = AutomotiveKpiTile(
            title="ACTUAL POSITION",
            icon_symbol="📐",
            main_value="0.0°",
            sub_status="Measured Tracker Angle",
            accent_color="#00F0FF",
        )
        grid.addWidget(self.kpi_pos, 0, 0)

        self.kpi_target_diag = AutomotiveKpiTile(
            title="TARGET SETPOINT",
            icon_symbol="🎯",
            main_value="0.0°",
            sub_status="Hardware Raw Reference",
            accent_color="#38BDF8",
        )
        grid.addWidget(self.kpi_target_diag, 0, 1)

        self.kpi_err = AutomotiveKpiTile(
            title="TRACKING ERROR",
            icon_symbol="📏",
            main_value="0.00°",
            sub_status="Deadband: ±0.50°",
            accent_color="#10B981",
        )
        grid.addWidget(self.kpi_err, 0, 2)

        self.kpi_current = AutomotiveKpiTile(
            title="MOTOR DRAW",
            icon_symbol="⚡",
            main_value="0.00 A",
            sub_status="Limit: 2.50A • Nominal",
            accent_color="#06B6D4",
        )
        grid.addWidget(self.kpi_current, 1, 0)

        self.kpi_voltage = AutomotiveKpiTile(
            title="MOTOR VOLTAGE",
            icon_symbol="🔋",
            main_value="0.0 V",
            sub_status="DC Drive Bus",
            accent_color="#8B5CF6",
        )
        grid.addWidget(self.kpi_voltage, 1, 1)

        self.kpi_safety = AutomotiveKpiTile(
            title="SAFETY LIMITS",
            icon_symbol="🛡️",
            main_value="CLEAR",
            sub_status="East: OK • West: OK",
            accent_color="#10B981",
        )
        grid.addWidget(self.kpi_safety, 1, 2)

        vl.addLayout(grid)
        return card

    def _create_row(self, title: str, val: str) -> QFrame:
        f = QFrame()
        f.setStyleSheet("background-color: rgba(15, 23, 42, 0.45); border: 1px solid rgba(255, 255, 255, 0.08); border-radius: 6px; padding: 4px 8px;")
        h = QHBoxLayout(f)
        h.setContentsMargins(0, 0, 0, 0)
        t = QLabel(title)
        t.setStyleSheet("font-size: 11px; color: #94A3B8; font-weight: 600;")
        v = QLabel(val)
        v.setStyleSheet("font-size: 11px; color: #F1F5F9; font-weight: 700;")
        f.t = t
        f.v = v
        h.addWidget(t)
        h.addStretch()
        h.addWidget(v)
        return f

    # -------------------------------------------------------------
    # CONTROL HANDLERS
    # -------------------------------------------------------------
    def _on_slider_changed(self, val: int):
        f_val = float(val)
        if abs(self.target_spin.value() - f_val) > 0.1:
            self.target_spin.setValue(f_val)
        self.target_value_display.setText(f"{f_val:+.1f}°")

    def _on_spin_changed(self, val: float):
        i_val = int(round(val))
        if self.target_slider.value() != i_val:
            self.target_slider.setValue(i_val)
        self.target_value_display.setText(f"{val:+.1f}°")

    def _on_set_target(self):
        val = self.target_spin.value()
        signals.tracker_command_sent.emit("set_target_angle", val)

    def _set_target_direct(self, val: float):
        self.target_spin.setValue(val)
        signals.tracker_command_sent.emit("set_target_angle", val)

    def _jog_by(self, delta: float):
        new_val = max(-60.0, min(60.0, self.target_spin.value() + delta))
        self.target_spin.setValue(new_val)
        signals.tracker_command_sent.emit("set_target_angle", new_val)

    def _on_jog_east(self):
        self._jog_by(-1.0)

    def _on_jog_west(self):
        self._jog_by(1.0)

    # -------------------------------------------------------------
    # TELEMETRY UPDATE
    # -------------------------------------------------------------
    @Slot(object)
    def update_data(self, data: TrackerData):
        self._current_angle = data.current_angle
        self._target_angle = data.target_angle
        self._motor_state = data.motor_state

        # 1. Update the Precision RealSolarPanelTracker Canvas
        self.visualizer.set_tracker_data(
            current_angle=data.current_angle,
            target_angle=data.target_angle,
            motor_state=data.motor_state,
            pv_power=data.pv_power,
            motor_current=data.motor_current,
            motor_voltage=data.motor_voltage,
        )

        # 2. Update Compact Footer Strip (Measured | Target | Error)
        self.foot_angle.setText(f"{data.current_angle:+.1f}°")
        self.foot_tgt.setText(f"{data.target_angle:+.1f}°")
        self.foot_err.setText(f"{data.tracking_error:.2f}°")
        is_moving = "MOVING" in data.motor_state or abs(data.tracking_error) > 0.5

        # 3. Update Telemetry Rows
        self.cur_angle_lbl.v.setText(f"{data.current_angle:+.2f}°")
        self.tgt_angle_lbl.v.setText(f"{data.target_angle:+.2f}°")
        self.err_lbl.v.setText(f"{data.tracking_error:.2f}°")
        self.motor_i_lbl.v.setText(f"{data.motor_current:.2f} A")
        self.motor_v_lbl.v.setText(f"{data.motor_voltage:.1f} V")

        # 4. Update Automotive KPI Diagnostic Tiles
        self.kpi_pos.set_data(
            value=f"{data.current_angle:+.1f}°",
            sub_text=f"Raw Sensor: {data.raw_current_angle:.1f}°",
            accent_color="#00F0FF",
        )

        self.kpi_target_diag.set_data(
            value=f"{data.target_angle:+.1f}°",
            sub_text=f"Raw Target: {data.raw_target_angle:.1f}°",
            accent_color="#38BDF8",
        )

        err_color = "#10B981" if data.tracking_error <= 0.5 else ("#F59E0B" if data.tracking_error <= 1.5 else "#EF4444")
        self.kpi_err.set_data(
            value=f"{data.tracking_error:.2f}°",
            sub_text="Alignment Nominal" if data.tracking_error <= 0.5 else "Correcting Position",
            accent_color=err_color,
        )

        curr_color = "#EF4444" if data.motor_current > 2.5 else ("#F59E0B" if data.motor_current > 1.5 else "#06B6D4")
        curr_sub = "OVERCURRENT ALERT" if data.motor_current > 2.5 else ("Motor Running" if is_moving else "Idle Holding")
        self.kpi_current.set_data(
            value=f"{data.motor_current:.2f} A",
            sub_text=curr_sub,
            accent_color=curr_color,
        )

        self.kpi_voltage.set_data(
            value=f"{data.motor_voltage:.1f} V",
            sub_text="DC Drive Bus",
            accent_color="#8B5CF6",
        )

        # Mode badge update
        if str(data.mode) != self._mode_str:
            self._mode_str = str(data.mode)
            self.mode_badge.setText(f"● MODE: {self._mode_str.replace('TrackerMode.', '')}")
