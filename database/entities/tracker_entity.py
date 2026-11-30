"""SQLAlchemy entities for Tracker readings and historical records."""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Index
from database.database import Base


class TrackerReading(Base):
    __tablename__ = "tracker_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now, index=True, nullable=False)
    
    # 8 KPI parameters
    current_angle = Column(Float, nullable=False)
    target_angle = Column(Float, nullable=False)
    battery_voltage = Column(Float, nullable=False)
    battery_current = Column(Float, nullable=False)
    pv_cell_voltage = Column(Float, nullable=False)
    motor_current = Column(Float, nullable=False)
    design_capacity = Column(Float, nullable=False)
    battery_soc = Column(Float, nullable=False)

    # Secondary telemetry
    pv_cell_current = Column(Float, default=0.0)
    pv_power = Column(Float, default=0.0)
    motor_voltage = Column(Float, default=12.0)
    motor_state = Column(String(32), default="IDLE")
    mode = Column(String(32), default="AUTO_TRACKING")
    daily_energy_wh = Column(Float, default=0.0)
    is_simulated = Column(Boolean, default=True)
    comm_latency_ms = Column(Float, default=0.0)

    __table_args__ = (
        Index("idx_tracker_timestamp", "timestamp"),
    )
