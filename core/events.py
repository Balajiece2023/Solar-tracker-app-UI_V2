"""Event schemas and lightweight data transfer objects."""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
from core.constants import AlarmSeverity

@dataclass
class AlarmEvent:
    id: str
    code: str
    severity: AlarmSeverity
    title: str
    description: str
    value: float
    threshold: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.now)
    acknowledged: bool = False
    cleared: bool = False

@dataclass
class LogEvent:
    timestamp: datetime
    level: str
    category: str
    message: str
    details: Optional[str] = None
