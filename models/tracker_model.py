"""Solar Tracker data model."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from core.constants import TrackerMode, ConnectionState


class TrackerData(BaseModel):
    # Core 8 KPI parameters
    current_angle: float = Field(0.0, description="Current tracker angle in degrees (-60 to +60)")
    target_angle: float = Field(0.0, description="Target tracking angle in degrees")
    battery_voltage: float = Field(12.6, description="Battery terminal voltage in Volts")
    battery_current: float = Field(0.0, description="Battery current in Amps (+ charging, - discharging)")
    pv_cell_voltage: float = Field(0.0, description="PV open-circuit/operating voltage in Volts")
    motor_current: float = Field(0.0, description="Drive motor current draw in Amps")
    design_capacity: float = Field(100.0, description="Nominal battery design capacity in Ah")
    battery_soc: float = Field(85.0, description="Battery State of Charge in percentage")

    # Hardware Raw Protocol & Calibration Fields (V1 Parity)
    raw_current_angle: float = Field(95.0, description="Raw hardware angle (+95° offset)")
    raw_target_angle: float = Field(95.0, description="Raw hardware target angle (+95° offset)")
    rssi: Optional[int] = Field(None, description="Signal strength in dBm if available")
    raw_frame_str: str = Field("", description="Raw received hardware frame")
    battery_current_ma: int = Field(0, description="Battery current in milliamperes")
    battery_voltage_mv: int = Field(12600, description="Battery voltage in millivolts")
    motor_current_ma: int = Field(0, description="Motor current in milliamperes")
    pv_voltage_mv: int = Field(0, description="PV cell voltage in millivolts")
    remaining_capacity_ah: float = Field(85.0, description="Remaining battery capacity in Ah")
    hardware_timestamp_str: str = Field("", description="Timestamp reported by hardware RTC")
    aux_float: Optional[float] = Field(None, description="11th field in DATA- frame; 1.0 indicates flood probe active")

    # Additional electrical & telemetry
    pv_cell_current: float = Field(0.0, description="PV generation current in Amps")
    pv_power: float = Field(0.0, description="PV output power in Watts")
    motor_voltage: float = Field(12.0, description="Motor supply voltage")
    motor_state: str = Field("IDLE", description="IDLE, MOVING_EAST, MOVING_WEST, STALLED")
    mode: TrackerMode = Field(TrackerMode.AUTO_TRACKING, description="Operating mode")
    daily_energy_wh: float = Field(0.0, description="Accumulated energy today in Wh")
    
    # Communication telemetry
    is_simulated: bool = Field(True, description="True if generated from simulated provider")
    connection_state: ConnectionState = Field(ConnectionState.SIMULATING)
    source_name: str = Field("Simulation Engine", description="Data provider name")
    comm_latency_ms: float = Field(12.0, description="Round-trip network latency in ms")
    packet_count: int = Field(0, description="Total packets received")
    packet_error_count: int = Field(0, description="Total packet CRC/parity errors")
    timestamp: datetime = Field(default_factory=datetime.now)

    @property
    def tracking_error(self) -> float:
        """Difference between target angle and actual position."""
        return round(abs(self.target_angle - self.current_angle), 2)

    @property
    def pv_voltage(self) -> float:
        return self.pv_cell_voltage

    @property
    def pv_current(self) -> float:
        return self.pv_cell_current

    @property
    def is_moving(self) -> bool:
        return "MOVING" in self.motor_state or self.motor_current > 0.3

    @property
    def is_flood_detected(self) -> bool:
        """True if the 11th data frame float indicates active flood probe (1.0)."""
        return self.aux_float is not None and abs(self.aux_float - 1.0) < 0.05

    @property
    def battery_power(self) -> float:
        """Positive = net charging into battery, Negative = discharging."""
        return round(self.battery_voltage * self.battery_current, 2)
