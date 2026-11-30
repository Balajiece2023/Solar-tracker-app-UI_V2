"""SQLAlchemy entity for Event Log records."""

from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, Index
from database.database import Base


class EventLogRecord(Base):
    __tablename__ = "event_logs"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now, index=True, nullable=False)
    level = Column(String(16), nullable=False)
    category = Column(String(64), nullable=False)
    message = Column(String(512), nullable=False)
    details = Column(String(1024), nullable=True)

    __table_args__ = (
        Index("idx_event_timestamp", "timestamp"),
    )
