"""Repository for storing and querying Weather readings."""

from datetime import datetime, timedelta
from typing import List, Optional
import pandas as pd
from sqlalchemy import desc
from database.database import db_manager
from database.entities.weather_entity import WeatherReading
from models.weather_model import WeatherData
from core.logger import app_logger


class WeatherRepository:
    def add_reading(self, data: WeatherData) -> Optional[int]:
        """Persist a new weather station reading."""
        session = db_manager.get_session()
        try:
            record = WeatherReading(
                timestamp=data.timestamp,
                temperature=data.temperature,
                temp_min=data.temp_min,
                temp_max=data.temp_max,
                feels_like=data.feels_like,
                dew_point=data.dew_point,
                wind_speed=data.wind_speed,
                wind_gust=data.wind_gust,
                wind_direction=data.wind_direction,
                wind_direction_cardinal=data.wind_direction_cardinal,
                wind_speed_avg=data.wind_speed_avg,
                rain_rate=data.rain_rate,
                rain_daily=data.rain_daily,
                rain_monthly=data.rain_monthly,
                pressure=data.pressure,
                humidity=data.humidity,
                solar_radiation=data.solar_radiation,
                uv_index=data.uv_index,
                cloud_cover=data.cloud_cover,
                condition=data.condition,
                source_name=data.source_name,
                station_id=data.station_id,
                is_live=data.is_live,
            )
            session.add(record)
            session.commit()
            return record.id
        except Exception as e:
            session.rollback()
            app_logger.error(f"Failed to save weather reading: {e}")
            return None
        finally:
            session.close()

    def get_history(self, hours: float = 24.0, max_points: int = 1000) -> pd.DataFrame:
        """Fetch historical weather telemetry as a pandas DataFrame."""
        cutoff = datetime.now() - timedelta(hours=hours)
        session = db_manager.get_session()
        try:
            records = session.query(WeatherReading).filter(WeatherReading.timestamp >= cutoff).order_by(WeatherReading.timestamp.asc()).all()
            if not records:
                return pd.DataFrame()
            
            data = [{
                "timestamp": r.timestamp,
                "temperature": r.temperature,
                "wind_speed": r.wind_speed,
                "wind_gust": r.wind_gust,
                "wind_direction": r.wind_direction,
                "rain_daily": r.rain_daily,
                "pressure": r.pressure,
                "humidity": r.humidity,
                "solar_radiation": r.solar_radiation or 0.0,
                "uv_index": r.uv_index or 0.0,
            } for r in records]
            
            df = pd.DataFrame(data)
            if len(df) > max_points:
                step = len(df) // max_points
                df = df.iloc[::step].copy()
            return df
        except Exception as e:
            app_logger.error(f"Failed to query weather history: {e}")
            return pd.DataFrame()
        finally:
            session.close()

weather_repo = WeatherRepository()
