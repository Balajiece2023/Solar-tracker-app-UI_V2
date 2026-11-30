"""Database session and engine management using SQLAlchemy."""

from datetime import datetime, timedelta
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker, scoped_session
from app.config import config
from core.logger import app_logger

Base = declarative_base()

class DatabaseManager:
    def __init__(self, db_url: str = None):
        self.db_url = db_url or config.database_url
        self.engine = create_engine(
            self.db_url,
            echo=False,
            connect_args={"check_same_thread": False} if "sqlite" in self.db_url else {}
        )
        self.session_factory = sessionmaker(bind=self.engine)
        self.Session = scoped_session(self.session_factory)

    def init_db(self):
        """Create all tables if they do not exist."""
        try:
            Base.metadata.create_all(self.engine)
            app_logger.info(f"Database initialized at {self.db_url}")
        except Exception as e:
            app_logger.error(f"Error creating database tables: {e}")
            raise

    def get_session(self):
        """Provide a scoped transactional session."""
        return self.Session()

    def purge_old_data(self, retention_days: int = None):
        """Purge data older than retention limit."""
        days = retention_days or config.data_retention_days
        cutoff = datetime.now() - timedelta(days=days)
        session = self.get_session()
        try:
            from database.entities.tracker_entity import TrackerReading
            from database.entities.weather_entity import WeatherReading
            from database.entities.event_entity import EventLogRecord

            session.query(TrackerReading).filter(TrackerReading.timestamp < cutoff).delete()
            session.query(WeatherReading).filter(WeatherReading.timestamp < cutoff).delete()
            session.query(EventLogRecord).filter(EventLogRecord.timestamp < cutoff).delete()
            session.commit()
            app_logger.info(f"Purged records older than {days} days (before {cutoff})")
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to purge old database records: {e}")
        finally:
            session.close()

db_manager = DatabaseManager()
