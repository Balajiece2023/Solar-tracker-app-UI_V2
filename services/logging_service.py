"""Dedicated CSV Logging and Automated Email Dispatch Service for SolarTracker V2.

Maintains two dedicated daily CSV log files:
1. logs/CommLog_YYYY-MM-DD.csv:
   Contains dedicated columns for RX and TX commands:
   [Timestamp, Direction, CommandType, CurrentAngle, TargetAngle, MotorCurrent_mA, BatteryCurrent_mA, Voltage_mV, RSSI_dBm, Status]
2. logs/MotorThresholdLog_YYYY-MM-DD.csv:
   Recorded specifically when Motor Current > Motor Current Threshold set in Admin configuration:
   [Timestamp, MotorCurrent_A, ConfiguredThreshold_A, ExceededBy_A, Voltage_V, Angle_Deg, MinAngle, MaxAngle, Latitude, Longitude, Status]

Includes EmailService for automated daily 7:00 PM email dispatch with daytime-filtered CSVs (06:00 to 18:59).
"""

import os
import sys
import csv
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email.mime.text import MIMEText
from email import encoders
from typing import Optional, Dict, Any, Protocol, runtime_checkable
from datetime import datetime, time, timedelta
import threading

from PySide6.QtCore import QObject, QTimer, Signal

from services.config_service import TrackerConfiguration, config_service


def filter_csv_by_time_window(
    input_csv_path: str,
    output_csv_path: str,
    start_time: time = time(6, 0, 0),
    end_time: time = time(18, 59, 59)
) -> bool:
    """
    Reads input CSV file, extracts rows whose Timestamp falls between start_time and end_time,
    and writes them to output_csv_path.
    Returns True if output CSV was successfully created, False otherwise.
    """
    if not os.path.exists(input_csv_path) or os.path.getsize(input_csv_path) == 0:
        return False

    try:
        filtered_rows = []
        header = None

        with open(input_csv_path, mode="r", newline="", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            for i, row in enumerate(reader):
                if not row:
                    continue
                if i == 0:
                    header = row
                    continue

                ts_str = row[0].strip()
                row_time = None
                for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%H:%M:%S", "%H:%M"):
                    try:
                        dt = datetime.strptime(ts_str, fmt)
                        row_time = dt.time()
                        break
                    except ValueError:
                        continue

                if row_time is not None:
                    if start_time <= row_time <= end_time:
                        filtered_rows.append(row)
                else:
                    filtered_rows.append(row)

        with open(output_csv_path, mode="w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            if header:
                writer.writerow(header)
            writer.writerows(filtered_rows)

        return True
    except Exception as e:
        print(f"[ERROR] Failed filtering CSV {input_csv_path} for 06:00-18:59 window: {e}")
        return False


# ==============================================================================
# 1. Dedicated Comm Log Writer (RX & TX Commands with separated columns)
# ==============================================================================
class CommLogWriter:
    """
    Appends RX and TX communication entries to a daily CSV file:
    CommLog_YYYY-MM-DD.csv
    Has separate, dedicated columns for RX and TX to enable seamless Excel/BI visualization.
    """
    CSV_COLUMNS = [
        "Timestamp",
        "Direction",          # RX or TX
        "CommandType",        # DATA, SETANG, LP, CFG, etc.
        "CurrentAngle",       # Parsed current angle (if RX DATA)
        "TargetAngle",        # Parsed target angle (if RX DATA)
        "MotorCurrent_mA",    # Parsed motor current mA (if RX DATA)
        "BatteryCurrent_mA",  # Parsed battery current mA (if RX DATA)
        "Voltage_mV",         # Parsed voltage mV (if RX DATA)
        "RSSI_dBm",           # Parsed RSSI (if available)
        "Status"              # OK, ERROR, INTERRUPT
    ]

    def __init__(self, log_dir: Optional[str] = None):
        if log_dir:
            self.log_dir = log_dir
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.log_dir = os.path.join(base_dir, "logs")
        os.makedirs(self.log_dir, exist_ok=True)

    def get_current_log_path(self) -> str:
        date_str = datetime.now().strftime("%Y-%m-%d")
        return os.path.join(self.log_dir, f"CommLog_{date_str}.csv")

    def write_rx_entry(
        self,
        raw_frame: str = "",
        cmd_type: str = "DATA",
        current_angle: Optional[float] = None,
        target_angle: Optional[float] = None,
        motor_current_ma: Optional[int] = None,
        battery_current_ma: Optional[int] = None,
        voltage_mv: Optional[int] = None,
        rssi: Optional[int] = None,
        status: str = "OK"
    ) -> bool:
        """Writes an incoming RX telemetry record without raw string clutter."""
        file_path = self.get_current_log_path()
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            file_exists = os.path.exists(file_path) and os.path.getsize(file_path) > 0

            with open(file_path, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(self.CSV_COLUMNS)

                row = [
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "RX",
                    cmd_type,
                    f"{current_angle:.1f}" if current_angle is not None else "",
                    f"{target_angle:.1f}" if target_angle is not None else "",
                    f"{motor_current_ma}" if motor_current_ma is not None else "",
                    f"{battery_current_ma}" if battery_current_ma is not None else "",
                    f"{voltage_mv}" if voltage_mv is not None else "",
                    f"{rssi}" if rssi is not None else "",
                    status
                ]
                writer.writerow(row)
                f.flush()
            return True
        except Exception as e:
            print(f"[ERROR] Failed writing RX comm log entry to {file_path}: {e}")
            return False

    def write_tx_entry(self, tx_command: str, cmd_type: str = "CMD", status: str = "SENT") -> bool:
        """Writes an outgoing TX command record."""
        file_path = self.get_current_log_path()
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            file_exists = os.path.exists(file_path) and os.path.getsize(file_path) > 0

            with open(file_path, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(self.CSV_COLUMNS)

                actual_cmd_type = cmd_type
                if actual_cmd_type == "CMD" and tx_command:
                    actual_cmd_type = tx_command.split("-")[0].split(" ")[0].strip()

                row = [
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "TX",
                    actual_cmd_type,
                    "", "", "", "", "", "",  # Telemetry columns empty for TX
                    status
                ]
                writer.writerow(row)
                f.flush()
            return True
        except Exception as e:
            print(f"[ERROR] Failed writing TX comm log entry to {file_path}: {e}")
            return False


# ==============================================================================
# 2. Dedicated Motor Threshold CSV Writer (Motor Current > Threshold)
# ==============================================================================
class MotorThresholdCsvWriter:
    """
    Appends records exclusively when Motor Current > Motor Current Threshold.
    File naming: MotorThresholdLog_YYYY-MM-DD.csv
    """
    CSV_COLUMNS = [
        "Timestamp",
        "MotorCurrent_A",
        "ConfiguredThreshold_A",
        "ExceededBy_A",
        "Voltage_V",
        "Angle_Deg",
        "MinAngle",
        "MaxAngle",
        "Latitude",
        "Longitude",
        "Status"
    ]

    def __init__(self, log_dir: Optional[str] = None):
        if log_dir:
            self.log_dir = log_dir
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.log_dir = os.path.join(base_dir, "logs")
        os.makedirs(self.log_dir, exist_ok=True)

    def get_current_log_path(self) -> str:
        date_str = datetime.now().strftime("%Y-%m-%d")
        return os.path.join(self.log_dir, f"MotorThresholdLog_{date_str}.csv")

    def write_record(self, record: Dict[str, Any]) -> bool:
        """Appends a threshold violation record to the dedicated Motor Threshold CSV."""
        file_path = self.get_current_log_path()
        try:
            os.makedirs(self.log_dir, exist_ok=True)
            file_exists = os.path.exists(file_path) and os.path.getsize(file_path) > 0

            with open(file_path, mode="a", newline="", encoding="utf-8") as f:
                writer = csv.writer(f)
                if not file_exists:
                    writer.writerow(self.CSV_COLUMNS)

                row = [
                    record.get("Timestamp", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                    f"{record.get('MotorCurrent_A', 0.0):.3f}",
                    f"{record.get('ConfiguredThreshold_A', 0.0):.2f}",
                    f"{record.get('ExceededBy_A', 0.0):.3f}",
                    f"{record.get('Voltage_V', 0.0):.2f}",
                    f"{record.get('Angle_Deg', 0.0):.1f}",
                    f"{record.get('MinAngle', 0.0):.1f}",
                    f"{record.get('MaxAngle', 0.0):.1f}",
                    f"{record.get('Latitude', 0.0):.4f}",
                    f"{record.get('Longitude', 0.0):.4f}",
                    record.get("Status", "THRESHOLD_EXCEEDED")
                ]
                writer.writerow(row)
                f.flush()
            return True
        except Exception as e:
            print(f"[ERROR] Failed writing Motor Threshold log to {file_path}: {e}")
            return False


# ==============================================================================
# 3. Automated Daily 7:00 PM Email Dispatch Service
# ==============================================================================
class EmailService(QObject):
    """
    Automated Email Service scheduled to dispatch daily at 7:00 PM (19:00:00).
    Filters the day's CommLog and MotorThresholdLog for the daytime window (06:00:00 to 18:59:59),
    attaches the filtered CSVs, and sends them via SMTP.
    """
    countdown_tick = Signal(int, str)           # (remaining_seconds, formatted_string)
    email_status_changed = Signal(bool, str)     # (success, status_message)

    TARGET_HOUR = 19
    TARGET_MINUTE = 0

    def __init__(self, config: TrackerConfiguration, log_dir: Optional[str] = None):
        super().__init__()
        self.config: TrackerConfiguration = config
        if log_dir:
            self.log_dir = log_dir
        else:
            base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
            self.log_dir = os.path.join(base_dir, "logs")

        self.remaining_seconds = self.calculate_seconds_until_target(self.TARGET_HOUR, self.TARGET_MINUTE)

        self._timer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start()

    @staticmethod
    def calculate_seconds_until_target(target_hour: int = 19, target_minute: int = 0) -> int:
        now = datetime.now()
        target_today = now.replace(hour=target_hour, minute=target_minute, second=0, microsecond=0)
        if now >= target_today:
            target_time = target_today + timedelta(days=1)
        else:
            target_time = target_today
        secs = int((target_time - now).total_seconds())
        return max(1, secs)

    def update_configuration(self, config: TrackerConfiguration):
        self.config = config

    def _on_tick(self):
        if not self.config.email_enabled:
            self.countdown_tick.emit(0, "DISABLED")
            return

        self.remaining_seconds -= 1
        if self.remaining_seconds <= 0:
            self.remaining_seconds = self.calculate_seconds_until_target(self.TARGET_HOUR, self.TARGET_MINUTE)
            self.send_email_async(trigger="Daily 7:00 PM Scheduled")

        hours = self.remaining_seconds // 3600
        mins = (self.remaining_seconds % 3600) // 60
        secs = self.remaining_seconds % 60
        time_str = f"{hours:02d}:{mins:02d}:{secs:02d}"
        self.countdown_tick.emit(self.remaining_seconds, time_str)

    def send_email_async(self, trigger: str = "Manual"):
        thread = threading.Thread(target=self._send_email_worker, args=(trigger,), daemon=True)
        thread.start()

    def _send_email_worker(self, trigger: str):
        if not self.config.email_sender or not self.config.email_recipients:
            msg = "Email dispatch failed: Sender or Recipient email not configured."
            self.email_status_changed.emit(False, msg)
            return

        recipients = [r.strip() for r in self.config.email_recipients.replace(";", ",").split(",") if r.strip()]
        if not recipients:
            msg = "Email dispatch failed: No valid recipient addresses."
            self.email_status_changed.emit(False, msg)
            return

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        date_str = datetime.now().strftime("%Y-%m-%d")
        comm_file = os.path.join(self.log_dir, f"CommLog_{date_str}.csv")
        thresh_file = os.path.join(self.log_dir, f"MotorThresholdLog_{date_str}.csv")

        attachments_to_send = []
        filtered_comm = os.path.join(self.log_dir, f"CommLog_{date_str}_0600_1859.csv")
        filtered_thresh = os.path.join(self.log_dir, f"MotorThresholdLog_{date_str}_0600_1859.csv")

        if os.path.exists(comm_file):
            if filter_csv_by_time_window(comm_file, filtered_comm, time(6, 0, 0), time(18, 59, 59)):
                attachments_to_send.append((filtered_comm, f"CommLog_{date_str}_0600_1859.csv"))
            else:
                attachments_to_send.append((comm_file, os.path.basename(comm_file)))

        if os.path.exists(thresh_file):
            if filter_csv_by_time_window(thresh_file, filtered_thresh, time(6, 0, 0), time(18, 59, 59)):
                attachments_to_send.append((filtered_thresh, f"MotorThresholdLog_{date_str}_0600_1859.csv"))
            else:
                attachments_to_send.append((thresh_file, os.path.basename(thresh_file)))

        msg = MIMEMultipart()
        msg["From"] = self.config.email_sender
        msg["To"] = ", ".join(recipients)
        msg["Subject"] = f"Solar Tracker Daily Log Report (6:00 AM - 7:00 PM) - {date_str} [{trigger}]"

        body = (
            f"Solar Tracker Automated Daily Log Report\n"
            f"Trigger: {trigger}\n"
            f"Generated: {now_str}\n"
            f"Log Window: 06:00:00 AM to 06:59:59 PM ({date_str})\n\n"
            f"Active Operating Configuration:\n"
            f"- Min Angle: {self.config.min_angle}°\n"
            f"- Max Angle: {self.config.max_angle}°\n"
            f"- Motor Threshold Current: {self.config.threshold_current:.2f} A\n"
            f"- Coordinates: {self.config.latitude:.4f}°, {self.config.longitude:.4f}°\n\n"
            f"Attached CSV Logs:\n"
            f"1. CommLog (06:00-18:59 daytime frames)\n"
            f"2. MotorThresholdLog (Overcurrent events during daytime)\n\n"
            f"Automated message from Solar Tracker Control V2."
        )
        msg.attach(MIMEText(body, "plain"))

        attached_count = 0
        for fpath, attach_name in attachments_to_send:
            if os.path.exists(fpath):
                try:
                    with open(fpath, "rb") as af:
                        part = MIMEBase("application", "octet-stream")
                        part.set_payload(af.read())
                    encoders.encode_base64(part)
                    part.add_header("Content-Disposition", f"attachment; filename={attach_name}")
                    msg.attach(part)
                    attached_count += 1
                except Exception as e:
                    print(f"[WARN] Error attaching {fpath}: {e}")

        try:
            server = smtplib.SMTP(self.config.smtp_server, self.config.smtp_port, timeout=20)
            if self.config.smtp_use_tls:
                server.starttls()
            if self.config.email_sender and self.config.email_password:
                server.login(self.config.email_sender, self.config.email_password)

            server.send_message(msg)
            server.quit()

            success_msg = f"Email sent successfully with {attached_count} attachment(s) to {len(recipients)} recipient(s)."
            self.email_status_changed.emit(True, success_msg)
        except Exception as e:
            err_msg = f"SMTP Error: {str(e)}"
            self.email_status_changed.emit(False, err_msg)


# ==============================================================================
# 4. Threshold Logging Service
# ==============================================================================
class ThresholdLoggingService(QObject):
    """
    Monitors motor current against ThresholdCurrent (configured in Admin page).
    Maintains:
      1. CommLogWriter for all RX and TX commands.
      2. MotorThresholdCsvWriter strictly for Motor Current > Threshold events.
      3. Continuous 1-minute countdown ticks for status display.
    """
    status_changed = Signal(bool, str)        # (is_active, status_str: "ACTIVE" | "INACTIVE")
    countdown_tick = Signal(int, str)         # (remaining_seconds, "MM:SS")
    log_entry_written = Signal(str, dict)     # (file_path, record_dict)
    error_occurred = Signal(str)              # (error_message)

    DEFAULT_INTERVAL_SECONDS = 60  # 1 minute

    def __init__(
        self,
        config: Optional[TrackerConfiguration] = None,
        writer: Optional[MotorThresholdCsvWriter] = None,
        comm_writer: Optional[CommLogWriter] = None,
        interval_seconds: int = DEFAULT_INTERVAL_SECONDS
    ):
        super().__init__()
        self.config: TrackerConfiguration = config if config else config_service.get_config()
        self.writer: MotorThresholdCsvWriter = writer if writer else MotorThresholdCsvWriter()
        self.comm_writer: CommLogWriter = comm_writer if comm_writer else CommLogWriter()
        self.interval_seconds: int = interval_seconds

        self.is_active: bool = False
        self.remaining_seconds: int = self.interval_seconds
        self.latest_telemetry: Dict[str, float] = {
            "current": 0.0,
            "voltage": 0.0,
            "angle": 0.0
        }
        self.latest_raw_rx: str = ""

        # Master countdown timer for 1-minute interval checks
        self._timer: QTimer = QTimer(self)
        self._timer.setInterval(1000)
        self._timer.timeout.connect(self._on_timer_tick)
        self._timer.start()

    def update_configuration(self, config: TrackerConfiguration):
        self.config = config
        cur = self.latest_telemetry.get("current", 0.0)
        if self.is_active and cur < self.config.threshold_current:
            self._deactivate_logging()

    def process_telemetry(self, current_amps: float, voltage_volts: float, angle_deg: float, raw_frame: Optional[str] = None):
        self.latest_telemetry["current"] = current_amps
        self.latest_telemetry["voltage"] = voltage_volts
        self.latest_telemetry["angle"] = angle_deg
        if raw_frame:
            self.latest_raw_rx = raw_frame

        th = float(self.config.threshold_current)
        is_above_threshold = (current_amps >= th)

        if is_above_threshold:
            if not self.is_active:
                self._activate_logging()
        else:
            if self.is_active:
                self._deactivate_logging()

    def log_rx_frame(
        self,
        raw_frame: str,
        cmd_type: str = "DATA",
        current_angle: Optional[float] = None,
        target_angle: Optional[float] = None,
        motor_current_ma: Optional[int] = None,
        battery_current_ma: Optional[int] = None,
        voltage_mv: Optional[int] = None,
        rssi: Optional[int] = None,
        status: str = "OK"
    ):
        self.comm_writer.write_rx_entry(
            raw_frame=raw_frame,
            cmd_type=cmd_type,
            current_angle=current_angle,
            target_angle=target_angle,
            motor_current_ma=motor_current_ma,
            battery_current_ma=battery_current_ma,
            voltage_mv=voltage_mv,
            rssi=rssi,
            status=status
        )

    def log_tx_command(self, tx_command: str, cmd_type: str = "CMD", status: str = "SENT"):
        self.comm_writer.write_tx_entry(tx_command=tx_command, cmd_type=cmd_type, status=status)

    def log_interrupt(self, reason: str, details: Optional[Dict[str, Any]] = None):
        detail_str = f" | Details: {details}" if details else ""
        self.comm_writer.write_rx_entry(
            raw_frame=f"INTERRUPT: {reason}{detail_str}",
            cmd_type="INTERRUPT",
            status="WARNING"
        )

    def _activate_logging(self):
        self.is_active = True
        self.remaining_seconds = self.interval_seconds
        self.status_changed.emit(True, "ACTIVE")
        # Trigger immediate record at T0
        self._write_threshold_entry()

    def _deactivate_logging(self):
        self.is_active = False
        self.remaining_seconds = self.interval_seconds
        self.status_changed.emit(False, "INACTIVE")
        mins = self.interval_seconds // 60
        secs = self.interval_seconds % 60
        self.countdown_tick.emit(self.interval_seconds, f"{mins:02d}:{secs:02d}")

    def _on_timer_tick(self):
        if not self.is_active:
            mins = self.interval_seconds // 60
            secs = self.interval_seconds % 60
            self.countdown_tick.emit(self.interval_seconds, f"{mins:02d}:{secs:02d}")
            return

        self.remaining_seconds -= 1
        if self.remaining_seconds <= 0:
            self.remaining_seconds = self.interval_seconds
            self._write_threshold_entry()

        mins = self.remaining_seconds // 60
        secs = self.remaining_seconds % 60
        self.countdown_tick.emit(self.remaining_seconds, f"{mins:02d}:{secs:02d}")

    def _write_threshold_entry(self):
        cur = self.latest_telemetry.get("current", 0.0)
        th = float(self.config.threshold_current)
        volt = self.latest_telemetry.get("voltage", 0.0)
        ang = self.latest_telemetry.get("angle", 0.0)
        exceeded_by = max(0.0, cur - th)

        record = {
            "Timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "MotorCurrent_A": cur,
            "ConfiguredThreshold_A": th,
            "ExceededBy_A": exceeded_by,
            "Voltage_V": volt,
            "Angle_Deg": ang,
            "MinAngle": self.config.min_angle,
            "MaxAngle": self.config.max_angle,
            "Latitude": self.config.latitude,
            "Longitude": self.config.longitude,
            "Status": "THRESHOLD_EXCEEDED"
        }
        written = self.writer.write_record(record)
        if written:
            self.log_entry_written.emit(self.writer.get_current_log_path(), record)
        else:
            self.error_occurred.emit("Failed writing Motor Threshold CSV log.")

    def stop(self):
        if self._timer and self._timer.isActive():
            self._timer.stop()


logging_service = ThresholdLoggingService()
email_service = EmailService(config_service.get_config())
