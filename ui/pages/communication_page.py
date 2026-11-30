"""Communication Page for Ethernet TCP/IP hardware interface and Simulation diagnostics."""

import os
from datetime import datetime
from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
    QLineEdit,
    QSpinBox,
    QSlider,
    QTextEdit,
    QScrollArea,
    QCheckBox,
    QFileDialog,
    QMessageBox,
)
from models.tracker_model import TrackerData
from core.constants import (
    COLOR_PRIMARY_BLUE,
    COLOR_CYAN,
    COLOR_SUCCESS,
    COLOR_WARNING,
    COLOR_CRITICAL,
    COLOR_MAIN_TEXT,
    COLOR_SECONDARY_TEXT,
)
from core.signals import signals
from services.tracker_service import tracker_service
from app.config import config


class CommunicationPage(QWidget):
    """
    Communication Monitoring & Packet Diagnostics Page:
    - Ethernet TCP/IP Socket configuration and connection state
    - Live bidirectional TX/RX raw frame terminal stream inspector with comments
    - Stream filtering (ALL, TX ONLY, RX ONLY), auto-scroll, and log export
    - Hardware Quick Action buttons (SETRTC, LP-0/TR-1, LP-0/TR-0, Jog East/West)
    - Network packet counters (Rx packets, error count, latency ms)
    - Simulation Engine dynamics (speed slider, mode toggle)
    - Weather Station Ethernet record push
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self._current_filter: str = "ALL"  # "ALL", "TX", "RX"

        scroll = QScrollArea(self)
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setStyleSheet("background: transparent;")

        container = QWidget()
        layout = QVBoxLayout(container)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(18)

        # 1. Top Status Cards Row
        top_row = QHBoxLayout()
        top_row.setSpacing(14)

        init_status = "SIMULATING" if config.simulation_mode else "DISCONNECTED"
        init_color = COLOR_PRIMARY_BLUE if config.simulation_mode else COLOR_CRITICAL
        self.card_state = self._create_card("COMMUNICATION STATUS", init_status, init_color)
        self.card_latency = self._create_card("ROUND-TRIP LATENCY", "12.0 ms", COLOR_CYAN)
        self.card_packets = self._create_card("PACKETS RECEIVED", "0", COLOR_SUCCESS)
        self.card_errors = self._create_card("PACKET ERRORS / DROPS", "0", COLOR_CRITICAL)

        top_row.addWidget(self.card_state)
        top_row.addWidget(self.card_latency)
        top_row.addWidget(self.card_packets)
        top_row.addWidget(self.card_errors)
        layout.addLayout(top_row)

        # 2. Main Row: Left (Hardware & Sim Controls), Right (Live Terminal Inspector)
        main_row = QHBoxLayout()
        main_row.setSpacing(18)

        # Left Controls Card
        ctrl_card = QFrame()
        ctrl_card.setObjectName("cardFrame")
        ctrl_card.setFixedWidth(360)
        cl = QVBoxLayout(ctrl_card)
        cl.setContentsMargins(16, 14, 16, 14)
        cl.setSpacing(10)

        cl.addWidget(QLabel("ETHERNET HARDWARE CONFIGURATION"))

        # Hardware IP & Port
        ip_row = QHBoxLayout()
        self.ip_input = QLineEdit(config.tracker_hardware_ip)
        self.port_input = QSpinBox()
        self.port_input.setRange(1, 65535)
        self.port_input.setValue(config.tracker_hardware_port)
        ip_row.addWidget(QLabel("IP:"))
        ip_row.addWidget(self.ip_input, 2)
        ip_row.addWidget(QLabel("Port:"))
        ip_row.addWidget(self.port_input, 1)
        cl.addLayout(ip_row)

        # Switch Provider Buttons
        btn_row = QHBoxLayout()
        btn_row.setSpacing(6)
        self.btn_ethernet = QPushButton("Connect Ethernet TCP")
        self.btn_ethernet.setStyleSheet("""
            QPushButton {
                background-color: #10B981;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 11px;
                border-radius: 6px;
                padding: 6px 8px;
            }
            QPushButton:hover { background-color: #059669; }
        """)
        self.btn_ethernet.clicked.connect(self._on_connect_ethernet)

        self.btn_simulation = QPushButton("Switch Simulation")
        self.btn_simulation.setObjectName("secondaryButton")
        self.btn_simulation.setStyleSheet("font-size: 11px; padding: 6px 8px;")
        self.btn_simulation.clicked.connect(self._on_switch_simulation)
        btn_row.addWidget(self.btn_ethernet)
        btn_row.addWidget(self.btn_simulation)
        cl.addLayout(btn_row)

        # Quick Hardware Command Actions
        cl.addSpacing(10)
        cl.addWidget(QLabel("HARDWARE COMMAND ACTIONS (TX)"))
        hw_actions_grid = QGridLayout()
        hw_actions_grid.setSpacing(6)

        action_btn_style = """
            QPushButton {
                background-color: #1E293B;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 6px;
                color: #F1F5F9;
                font-weight: 700;
                font-size: 11px;
                padding: 6px 8px;
            }
            QPushButton:hover {
                background-color: rgba(6, 182, 212, 0.25);
                border-color: #06B6D4;
                color: #00F0FF;
            }
        """

        self.btn_sync_rtc = QPushButton("🕒 Sync RTC (SETRTC)")
        self.btn_sync_rtc.setStyleSheet(action_btn_style)
        self.btn_sync_rtc.setToolTip("Transmit SETRTC YY,MM,DD,HH,MM,SS with local computer time")
        self.btn_sync_rtc.clicked.connect(self._on_sync_rtc)
        hw_actions_grid.addWidget(self.btn_sync_rtc, 0, 0)

        self.btn_auto_track = QPushButton("☀️ Auto Track (LP-0,TR-1)")
        self.btn_auto_track.setStyleSheet(action_btn_style)
        self.btn_auto_track.setToolTip("Transmit LP-0,TR-1 to engage autonomous solar zenith tracking")
        self.btn_auto_track.clicked.connect(lambda: signals.tracker_command_sent.emit("auto", 0.0))
        hw_actions_grid.addWidget(self.btn_auto_track, 0, 1)

        self.btn_stow = QPushButton("⏸️ Stow / Hold (LP-0,TR-0)")
        self.btn_stow.setStyleSheet(action_btn_style)
        self.btn_stow.setToolTip("Transmit LP-0,TR-0 to hold actuator and cease motion")
        self.btn_stow.clicked.connect(lambda: signals.tracker_command_sent.emit("stow", 0.0))
        hw_actions_grid.addWidget(self.btn_stow, 1, 0)

        self.btn_loop = QPushButton("🔄 Slew Loop (LP-1,TR-0)")
        self.btn_loop.setStyleSheet(action_btn_style)
        self.btn_loop.setToolTip("Transmit LP-1,TR-0 to enter continuous diagnostic movement loop")
        self.btn_loop.clicked.connect(lambda: signals.tracker_command_sent.emit("loop", 0.0))
        hw_actions_grid.addWidget(self.btn_loop, 1, 1)

        self.btn_jog_east = QPushButton("◀ Jog East (-1°)")
        self.btn_jog_east.setStyleSheet(action_btn_style)
        self.btn_jog_east.clicked.connect(lambda: self._on_jog(-1.0))
        hw_actions_grid.addWidget(self.btn_jog_east, 2, 0)

        self.btn_jog_west = QPushButton("Jog West (+1°) ▶")
        self.btn_jog_west.setStyleSheet(action_btn_style)
        self.btn_jog_west.clicked.connect(lambda: self._on_jog(1.0))
        hw_actions_grid.addWidget(self.btn_jog_west, 2, 1)

        cl.addLayout(hw_actions_grid)

        # Send raw test command packet
        cl.addSpacing(10)
        cl.addWidget(QLabel("MANUAL COMMAND / PACKET INJECTION"))
        self.cmd_input = QLineEdit("SETANG-95")
        self.cmd_input.setPlaceholderText("e.g. SETANG-95, LP-0,TR-1, CFG-35,155,13.08,80.27")
        self.btn_send_cmd = QPushButton("Send Raw Command (TX)")
        self.btn_send_cmd.setObjectName("secondaryButton")
        self.btn_send_cmd.clicked.connect(self._on_send_cmd)
        cl.addWidget(self.cmd_input)
        cl.addWidget(self.btn_send_cmd)

        # Weather Station Ethernet Data Transfer Section
        cl.addSpacing(10)
        cl.addWidget(QLabel("WEATHER STATION ETHERNET TRANSFER"))
        wx_btn_row = QHBoxLayout()
        self.btn_tx_wx = QPushButton("📡 Push Weather (TCP)")
        self.btn_tx_wx.setStyleSheet("""
            QPushButton {
                background-color: #0284C7;
                color: #FFFFFF;
                font-weight: 700;
                font-size: 11px;
                border-radius: 6px;
                padding: 6px 10px;
            }
            QPushButton:hover { background-color: #0369A1; }
        """)
        self.btn_tx_wx.clicked.connect(self._on_push_weather)

        self.btn_tx_dump = QPushButton("📦 24h Dump (TCP)")
        self.btn_tx_dump.setObjectName("secondaryButton")
        self.btn_tx_dump.setStyleSheet("font-size: 11px; padding: 6px 10px;")
        self.btn_tx_dump.clicked.connect(self._on_push_weather_dump)

        wx_btn_row.addWidget(self.btn_tx_wx)
        wx_btn_row.addWidget(self.btn_tx_dump)
        cl.addLayout(wx_btn_row)

        self.wx_status_lbl = QLabel("Weather Ethernet: Ready")
        self.wx_status_lbl.setStyleSheet("font-size: 11px; color: #64748B; font-weight: 600;")
        cl.addWidget(self.wx_status_lbl)

        # Simulation Dynamics Controls
        cl.addSpacing(10)
        cl.addWidget(QLabel("SIMULATION DYNAMICS CONTROLS"))
        speed_box = QVBoxLayout()
        self.speed_lbl = QLabel(f"Simulation Speed: {config.simulation_speed:.1f}x")
        self.speed_slider = QSlider(Qt.Horizontal)
        self.speed_slider.setRange(1, 20)  # 0.5x to 10x
        self.speed_slider.setValue(int(config.simulation_speed * 2))
        self.speed_slider.valueChanged.connect(self._on_speed_changed)
        speed_box.addWidget(self.speed_lbl)
        speed_box.addWidget(self.speed_slider)
        cl.addLayout(speed_box)

        cl.addStretch()
        main_row.addWidget(ctrl_card)

        # Right Live Packet Terminal
        term_card = QFrame()
        term_card.setObjectName("cardFrame")
        tl = QVBoxLayout(term_card)
        tl.setContentsMargins(18, 16, 18, 16)
        tl.setSpacing(10)

        # Terminal Header Bar with Filter Buttons, Auto-Scroll, and Export
        term_hdr = QHBoxLayout()
        term_title = QLabel("LIVE TELEMETRY STREAM & PACKET INSPECTOR")
        term_title.setStyleSheet(f"font-size: 13px; font-weight: 700; color: {COLOR_SECONDARY_TEXT};")
        term_hdr.addWidget(term_title)
        term_hdr.addStretch()

        # Stream Filter Pills: [ ALL ] [ TX ONLY ] [ RX ONLY ]
        filter_box = QHBoxLayout()
        filter_box.setSpacing(4)
        self.btn_filter_all = QPushButton("ALL")
        self.btn_filter_tx = QPushButton("TX ONLY")
        self.btn_filter_rx = QPushButton("RX ONLY")

        for b in (self.btn_filter_all, self.btn_filter_tx, self.btn_filter_rx):
            b.setFixedHeight(24)
            b.setStyleSheet("""
                QPushButton {
                    background-color: #1E293B;
                    border: 1px solid #334155;
                    border-radius: 4px;
                    color: #94A3B8;
                    font-size: 10px;
                    font-weight: 700;
                    padding: 0 8px;
                }
                QPushButton:hover { background-color: #334155; color: #FFFFFF; }
            """)

        self.btn_filter_all.clicked.connect(lambda: self._set_filter("ALL"))
        self.btn_filter_tx.clicked.connect(lambda: self._set_filter("TX"))
        self.btn_filter_rx.clicked.connect(lambda: self._set_filter("RX"))

        self._update_filter_button_styles()

        filter_box.addWidget(self.btn_filter_all)
        filter_box.addWidget(self.btn_filter_tx)
        filter_box.addWidget(self.btn_filter_rx)
        term_hdr.addLayout(filter_box)

        # Auto-scroll checkbox
        self.autoscroll_check = QCheckBox("Auto-scroll")
        self.autoscroll_check.setChecked(True)
        self.autoscroll_check.setStyleSheet("font-size: 11px; font-weight: 600; color: #94A3B8; margin-left: 8px;")
        term_hdr.addWidget(self.autoscroll_check)

        # Save to File button
        self.save_btn = QPushButton("💾 Save")
        self.save_btn.setObjectName("secondaryButton")
        self.save_btn.setFixedHeight(24)
        self.save_btn.setToolTip("Export entire communication log to file")
        self.save_btn.clicked.connect(self._save_log_to_file)
        term_hdr.addWidget(self.save_btn)

        # Clear button
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.setObjectName("secondaryButton")
        self.clear_btn.setFixedHeight(24)
        self.clear_btn.setToolTip("Clear terminal screen")
        self.clear_btn.clicked.connect(lambda: self.terminal.clear())
        term_hdr.addWidget(self.clear_btn)
        tl.addLayout(term_hdr)

        self.terminal = QTextEdit()
        self.terminal.setReadOnly(True)
        self.terminal.setStyleSheet("""
            QTextEdit {
                background-color: #0B1120;
                color: #38BDF8;
                font-family: 'Consolas', 'Courier New', monospace;
                font-size: 11px;
                line-height: 1.4;
                border: 1px solid #1E293B;
                border-radius: 8px;
                padding: 12px;
            }
        """)
        tl.addWidget(self.terminal)

        # Add initial greeting in log
        self.log_terminal_frame("SYS", "Solar Tracker V2 Telemetry Inspector Active", "Listening for Ethernet TCP / Simulation frames")

        main_row.addWidget(term_card, 1)
        layout.addLayout(main_row)

        scroll.setWidget(container)
        page_layout = QVBoxLayout(self)
        page_layout.setContentsMargins(0, 0, 0, 0)
        page_layout.addWidget(scroll)

        # Connect signals
        signals.comm_frame_logged.connect(self.log_terminal_frame)
        signals.tracker_data_updated.connect(self.update_metrics)
        signals.tracker_connection_changed.connect(self.update_connection_state)
        signals.weather_ethernet_transferred.connect(self.update_weather_transfer_status)

    def _create_card(self, title: str, val: str, color: str) -> QFrame:
        f = QFrame()
        f.setObjectName("cardFrame")
        vl = QVBoxLayout(f)
        vl.setContentsMargins(16, 14, 16, 14)
        vl.setSpacing(4)
        t = QLabel(title)
        t.setStyleSheet(f"font-size: 10px; font-weight: 700; color: {COLOR_SECONDARY_TEXT}; text-transform: uppercase;")
        v = QLabel(val)
        v.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {color};")
        f.v = v
        vl.addWidget(t)
        vl.addWidget(v)
        return f

    def _set_filter(self, filter_name: str):
        self._current_filter = filter_name
        self._update_filter_button_styles()

    def _update_filter_button_styles(self):
        active_style = """
            QPushButton {
                background-color: #0284C7;
                border: 1px solid #38BDF8;
                border-radius: 4px;
                color: #FFFFFF;
                font-size: 10px;
                font-weight: 800;
                padding: 0 8px;
            }
        """
        inactive_style = """
            QPushButton {
                background-color: #1E293B;
                border: 1px solid #334155;
                border-radius: 4px;
                color: #94A3B8;
                font-size: 10px;
                font-weight: 700;
                padding: 0 8px;
            }
            QPushButton:hover { background-color: #334155; color: #FFFFFF; }
        """
        self.btn_filter_all.setStyleSheet(active_style if self._current_filter == "ALL" else inactive_style)
        self.btn_filter_tx.setStyleSheet(active_style if self._current_filter == "TX" else inactive_style)
        self.btn_filter_rx.setStyleSheet(active_style if self._current_filter == "RX" else inactive_style)

    def _on_connect_ethernet(self):
        config.tracker_hardware_ip = self.ip_input.text().strip()
        config.tracker_hardware_port = self.port_input.value()
        config.simulation_mode = False
        self.card_state.v.setText("CONNECTING")
        self.card_state.v.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {COLOR_WARNING};")
        signals.simulation_mode_toggled.emit(False)

    def _on_switch_simulation(self):
        config.simulation_mode = True
        signals.simulation_mode_toggled.emit(True)

    def _on_speed_changed(self, val: int):
        speed = val / 2.0
        self.speed_lbl.setText(f"Simulation Speed: {speed:.1f}x")
        signals.simulation_speed_changed.emit(speed)

    def _on_send_cmd(self):
        text = self.cmd_input.text().strip()
        if not text:
            return
        signals.tracker_command_sent.emit(text, 0.0)
        self.cmd_input.clear()

    def _on_sync_rtc(self):
        now = datetime.now()
        rtc_str = now.strftime("%y,%m,%d,%H,%M,%S")
        signals.tracker_command_sent.emit(f"SETRTC {rtc_str}", 0.0)

    def _on_jog(self, delta_deg: float):
        cur_ang = 0.0
        latest = tracker_service.provider.get_latest_data() if tracker_service.provider else None
        if latest:
            cur_ang = latest.target_angle
        new_ang = max(-60.0, min(60.0, cur_ang + delta_deg))
        signals.tracker_command_sent.emit("set_target_angle", new_ang)

    def _on_push_weather(self):
        from services.weather_service import weather_service
        weather_service.transfer_now()

    def _on_push_weather_dump(self):
        from services.weather_service import weather_service
        weather_service.transfer_history(hours=24.0)

    def _save_log_to_file(self):
        default_filename = f"SolarTracker_EthernetCommLog_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt"
        file_path, _ = QFileDialog.getSaveFileName(self, "Save Communication Stream Log", default_filename, "Text Files (*.txt);;All Files (*)")
        if file_path:
            try:
                with open(file_path, "w", encoding="utf-8") as f:
                    f.write(self.terminal.toPlainText())
                QMessageBox.information(self, "Log Saved", f"Communication log exported successfully to:\n{file_path}")
                self.log_terminal_frame("SYS", f"Exported log file to {os.path.basename(file_path)}", "File Saved")
            except Exception as e:
                QMessageBox.critical(self, "Save Error", f"Failed to save log file: {e}")

    @Slot(str, str, str)
    def log_terminal_frame(self, direction: str, frame: str, comment: str = ""):
        """
        Appends a bidirectional frame record to the live packet inspector terminal:
        - [TCP-TX >>] or [SIM-TX >>] in Electric Cyan
        - [TCP-RX <<] or [SIM-RX <<] in Emerald Green
        - [TCP-SYS i] in Amber
        - [TCP-ERR !] in Red
        """
        # Apply filter
        if self._current_filter == "TX" and direction != "TX":
            return
        if self._current_filter == "RX" and direction != "RX":
            return

        now_ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        prefix = "TCP" if not config.simulation_mode else "SIM"

        if direction == "TX":
            badge_color = "#00F0FF"
            text_color = "#38BDF8"
            badge = f"[{prefix}-TX &gt;&gt;]"
        elif direction == "RX":
            badge_color = "#10B981"
            text_color = "#34D399"
            badge = f"[{prefix}-RX &lt;&lt;]"
        elif direction == "ERR":
            badge_color = "#EF4444"
            text_color = "#F87171"
            badge = f"[{prefix}-ERR !]"
        else:  # SYS / INFO
            badge_color = "#F59E0B"
            text_color = "#FBBF24"
            badge = f"[{prefix}-SYS i]"

        comment_html = f" <span style='color: #94A3B8; font-style: italic;'>({comment})</span>" if comment else ""
        html_line = (
            f"<span style='color: #64748B;'>[{now_ts}]</span> "
            f"<span style='color: {badge_color}; font-weight: 800;'>{badge}</span> "
            f"<span style='color: {text_color}; font-weight: 600;'>{frame}</span>"
            f"{comment_html}"
        )
        self.terminal.append(html_line)

        # Autoscroll
        if self.autoscroll_check.isChecked():
            sb = self.terminal.verticalScrollBar()
            sb.setValue(sb.maximum())

        # Cap lines to 600
        if self.terminal.document().blockCount() > 600:
            cursor = self.terminal.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            cursor.select(cursor.SelectionType.BlockUnderCursor)
            cursor.removeSelectedText()
            cursor.deleteChar()

    @Slot(bool, str)
    def update_weather_transfer_status(self, success: bool, payload_or_msg: str):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        if success:
            self.wx_status_lbl.setText(f"Weather Ethernet: Transferred ({ts[:8]})")
            self.wx_status_lbl.setStyleSheet("font-size: 11px; color: #10B981; font-weight: 700;")
        else:
            self.wx_status_lbl.setText(f"Weather Ethernet: Failed ({ts[:8]})")
            self.wx_status_lbl.setStyleSheet("font-size: 11px; color: #EF4444; font-weight: 700;")

    @Slot(str, str)
    def update_connection_state(self, state: str, detail: str):
        color_map = {
            "SIMULATING": COLOR_PRIMARY_BLUE,
            "CONNECTED": COLOR_SUCCESS,
            "CONNECTING": COLOR_WARNING,
            "ERROR": COLOR_CRITICAL,
            "DISCONNECTED": COLOR_CRITICAL,
        }
        self.card_state.v.setText(state)
        self.card_state.v.setStyleSheet(f"font-size: 18px; font-weight: 800; color: {color_map.get(state, COLOR_MAIN_TEXT)};")

    @Slot(object)
    def update_metrics(self, data: TrackerData):
        """Updates round-trip latency, packets received, and error counters from live data."""
        if not data:
            return
        self.card_latency.v.setText(f"{data.comm_latency_ms:.1f} ms")
        self.card_packets.v.setText(str(data.packet_count))
        self.card_errors.v.setText(str(data.packet_error_count))
