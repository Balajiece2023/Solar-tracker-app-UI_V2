"""SQLAlchemy entity for Alarm records."""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Index
from database.database import Base


class AlarmRecord(Base):
    __tablename__ = "alarm_records"

    id = Column(Integer, primary_key=True, autoincrement=True)
    alarm_id = Column(String(64), unique=True, nullable=False)
    code = Column(String(64), nullable=False)
    severity = Column(String(16), nullable=False)
    title = Column(String(128), nullable=False)
    description = Column(String(256), nullable=False)
    value = Column(Float, default=0.0)
    threshold = Column(Float, default=0.0)
    unit = Column(String(16), default="")
    acknowledged = Column(Boolean, default=False)
    acknowledged_at = Column(DateTime, nullable=True)
    cleared = Column(Boolean, default=False)
    cleared_at = Column(DateTime, nullable=True)
    timestamp = Column(DateTime, default=datetime.now, index=True, nullable=False)

    __table_args__ = (
        Index("idx_alarm_timestamp", "timestamp"),
        Index("idx_alarm_cleared", "cleared"),
    )
