"""Repository for storing and querying Tracker telemetry readings."""

from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
from sqlalchemy import desc
from database.database import db_manager
from database.entities.tracker_entity import TrackerReading
from models.tracker_model import TrackerData
from core.logger import app_logger


class TrackerRepository:
    def add_reading(self, data: TrackerData) -> Optional[int]:
        """Persist a new tracker reading."""
        session = db_manager.get_session()
        try:
            record = TrackerReading(
                timestamp=data.timestamp,
                current_angle=data.current_angle,
                target_angle=data.target_angle,
                battery_voltage=data.battery_voltage,
                battery_current=data.battery_current,
                pv_cell_voltage=data.pv_cell_voltage,
                motor_current=data.motor_current,
                design_capacity=data.design_capacity,
                battery_soc=data.battery_soc,
                pv_cell_current=data.pv_cell_current,
                pv_power=data.pv_power,
                motor_voltage=data.motor_voltage,
                motor_state=data.motor_state,
                mode=str(data.mode),
                daily_energy_wh=data.daily_energy_wh,
                is_simulated=data.is_simulated,
                comm_latency_ms=data.comm_latency_ms,
            )
            session.add(record)
            session.commit()
            return record.id
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to save tracker reading: {e}")
            return None
        finally:
            session.close()

    def get_latest_readings(self, limit: int = 100) -> List[TrackerReading]:
        """Fetch the most recent readings."""
        session = db_manager.get_session()
        try:
            return session.query(TrackerReading).order_by(desc(TrackerReading.timestamp)).limit(limit).all()
        finally:
            session.close()

    def get_history(self, hours: float = 24.0, max_points: int = 1000) -> pd.DataFrame:
        """Fetch historical tracker telemetry as a pandas DataFrame."""
        cutoff = datetime.now() - timedelta(hours=hours)
        session = db_manager.get_session()
        try:
            query = session.query(TrackerReading).filter(TrackerReading.timestamp >= cutoff).order_by(TrackerReading.timestamp.asc())
            records = query.all()
            if not records:
                return pd.DataFrame()
            
            data = [{
                "timestamp": r.timestamp,
                "current_angle": r.current_angle,
                "target_angle": r.target_angle,
                "battery_voltage": r.battery_voltage,
                "battery_current": r.battery_current,
                "pv_cell_voltage": r.pv_cell_voltage,
                "motor_current": r.motor_current,
                "battery_soc": r.battery_soc,
                "pv_power": r.pv_power,
                "comm_latency_ms": r.comm_latency_ms,
            } for r in records]
            
            df = pd.DataFrame(data)
            # Downsample if record count exceeds max_points
            if len(df) > max_points:
                step = len(df) // max_points
                df = df.iloc[::step].copy()
            return df
        except Exception as e:
            app_logger.error(f"Failed to query tracker history: {e}")
            return pd.DataFrame()
        finally:
            session.close()

tracker_repo = TrackerRepository()
