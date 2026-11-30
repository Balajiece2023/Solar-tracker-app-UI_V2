"""SQLAlchemy entity for Weather Station readings."""

from datetime import datetime
from sqlalchemy import Column, Integer, Float, String, Boolean, DateTime, Index
from database.database import Base


class WeatherReading(Base):
    __tablename__ = "weather_readings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    timestamp = Column(DateTime, default=datetime.now, index=True, nullable=False)

    # Temperature
    temperature = Column(Float, nullable=False)
    temp_min = Column(Float, nullable=True)
    temp_max = Column(Float, nullable=True)
    feels_like = Column(Float, nullable=True)
    dew_point = Column(Float, nullable=True)

    # Wind
    wind_speed = Column(Float, nullable=False)
    wind_gust = Column(Float, nullable=True)
    wind_direction = Column(Float, nullable=False)
    wind_direction_cardinal = Column(String(8), nullable=True)
    wind_speed_avg = Column(Float, nullable=True)

    # Rain
    rain_rate = Column(Float, default=0.0)
    rain_daily = Column(Float, default=0.0)
    rain_monthly = Column(Float, nullable=True)

    # Pressure & Humidity
    pressure = Column(Float, nullable=False)
    humidity = Column(Float, nullable=False)

    # Solar Radiation & UV
    solar_radiation = Column(Float, nullable=True)
    uv_index = Column(Float, nullable=True)
    cloud_cover = Column(Float, nullable=True)

    # Condition & Metadata
    condition = Column(String(64), default="Clear")
    source_name = Column(String(64), nullable=False)
    station_id = Column(String(64), nullable=False)
    is_live = Column(Boolean, default=True)

    __table_args__ = (
        Index("idx_weather_timestamp", "timestamp"),
    )
