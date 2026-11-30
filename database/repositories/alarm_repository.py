"""Repository for storing and querying Alarms and Events."""

from datetime import datetime
from typing import List, Optional
from sqlalchemy import desc
from database.database import db_manager
from database.entities.alarm_entity import AlarmRecord
from database.entities.event_entity import EventLogRecord
from models.alarm_model import AlarmModel
from core.events import LogEvent
from core.logger import app_logger


class AlarmRepository:
    def record_alarm(self, alarm: AlarmModel) -> Optional[int]:
        session = db_manager.get_session()
        try:
            # Check if active alarm already exists
            existing = session.query(AlarmRecord).filter(
                AlarmRecord.code == alarm.code,
                AlarmRecord.cleared == False
            ).first()

            if existing:
                existing.value = alarm.value
                existing.timestamp = alarm.timestamp
                session.commit()
                return existing.id

            record = AlarmRecord(
                alarm_id=alarm.id,
                code=alarm.code,
                severity=str(alarm.severity.value if hasattr(alarm.severity, "value") else alarm.severity),
                title=alarm.title,
                description=alarm.description,
                value=alarm.value,
                threshold=alarm.threshold,
                unit=alarm.unit,
                acknowledged=alarm.acknowledged,
                cleared=alarm.cleared,
                timestamp=alarm.timestamp,
            )
            session.add(record)
            session.commit()
            return record.id
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to save alarm record: {e}")
            return None
        finally:
            session.close()

    def acknowledge_alarm(self, alarm_id: str):
        session = db_manager.get_session()
        try:
            rec = session.query(AlarmRecord).filter(AlarmRecord.alarm_id == alarm_id).first()
            if rec:
                rec.acknowledged = True
                rec.acknowledged_at = datetime.now()
                session.commit()
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to acknowledge alarm: {e}")
        finally:
            session.close()

    def clear_alarm(self, code: str):
        session = db_manager.get_session()
        try:
            recs = session.query(AlarmRecord).filter(AlarmRecord.code == code, AlarmRecord.cleared == False).all()
            for r in recs:
                r.cleared = True
                r.cleared_at = datetime.now()
            session.commit()
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to clear alarm {code}: {e}")
        finally:
            session.close()

    def get_active_alarms(self) -> List[AlarmRecord]:
        session = db_manager.get_session()
        try:
            return session.query(AlarmRecord).filter(AlarmRecord.cleared == False).order_by(desc(AlarmRecord.timestamp)).all()
        finally:
            session.close()

    def get_all_alarms(self, limit: int = 200) -> List[AlarmRecord]:
        session = db_manager.get_session()
        try:
            return session.query(AlarmRecord).order_by(desc(AlarmRecord.timestamp)).limit(limit).all()
        finally:
            session.close()

    def log_event(self, event: LogEvent):
        session = db_manager.get_session()
        try:
            rec = EventLogRecord(
                timestamp=event.timestamp,
                level=event.level,
                category=event.category,
                message=event.message,
                details=event.details,
            )
            session.add(rec)
            session.commit()
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to log event: {e}")
        finally:
            session.close()

    def get_events(self, limit: int = 200) -> List[EventLogRecord]:
        session = db_manager.get_session()
        try:
            return session.query(EventLogRecord).order_by(desc(EventLogRecord.timestamp)).limit(limit).all()
        finally:
            session.close()

alarm_repo = AlarmRepository()
