"""Battery storage detailed data model."""

from datetime import datetime
from pydantic import BaseModel, Field


class BatteryData(BaseModel):
    voltage: float = Field(12.6, description="Terminal voltage in Volts")
    current: float = Field(2.4, description="Current in Amps (+ charging, - discharging)")
    soc: float = Field(85.0, description="State of Charge (0-100%)")
    soh: float = Field(98.5, description="State of Health (0-100%)")
    design_capacity_ah: float = Field(100.0, description="Rated design capacity in Ah")
    remaining_capacity_ah: float = Field(85.0, description="Estimated remaining capacity in Ah")
    temperature: float = Field(28.5, description="Battery internal temperature in Celsius")
    cycle_count: int = Field(142, description="Lifetime full charge cycles")
    internal_resistance_mohm: float = Field(12.4, description="Internal resistance in mOhm")
    charging_state: str = Field("BULK", description="BULK, ABSORPTION, FLOAT, DISCHARGING, IDLE")
    timestamp: datetime = Field(default_factory=datetime.now)

    @property
    def power_watts(self) -> float:
        return round(self.voltage * self.current, 2)

    @property
    def time_to_full_hours(self) -> float:
        if self.current > 0.5:
            remaining_ah = max(0.0, self.design_capacity_ah - self.remaining_capacity_ah)
            return round(remaining_ah / self.current, 1)
        return 0.0

    @property
    def time_to_empty_hours(self) -> float:
        if self.current < -0.5:
            return round(self.remaining_capacity_ah / abs(self.current), 1)
        return 999.0
