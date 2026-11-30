"""Alarm and Event data models."""

from datetime import datetime
from typing import Optional
from pydantic import BaseModel, Field
from core.constants import AlarmSeverity


class AlarmModel(BaseModel):
    id: str = Field(..., description="Unique alarm instance identifier")
    code: str = Field(..., description="Alarm code, e.g. ALM_BAT_VOLT_LOW")
    severity: AlarmSeverity = Field(AlarmSeverity.WARNING)
    title: str = Field(..., description="Alarm headline")
    description: str = Field(..., description="Detailed explanation of the alarm condition")
    value: float = Field(0.0, description="Triggering measured value")
    threshold: float = Field(0.0, description="Configured limit threshold")
    unit: str = Field("", description="Measurement unit (V, A, km/h, etc.)")
    acknowledged: bool = Field(False, description="Whether operator acknowledged the alarm")
    acknowledged_at: Optional[datetime] = None
    cleared: bool = Field(False, description="Whether condition has returned to normal")
    cleared_at: Optional[datetime] = None
    timestamp: datetime = Field(default_factory=datetime.now)
