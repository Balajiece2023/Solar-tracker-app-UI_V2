"""Analytics and Historical Data Service."""

import pandas as pd
from typing import Dict, Any
from database.repositories.tracker_repository import tracker_repo
from database.repositories.weather_repository import weather_repo
from core.logger import app_logger


class AnalyticsService:
    @staticmethod
    def get_tracker_history(hours: float = 24.0) -> pd.DataFrame:
        return tracker_repo.get_history(hours=hours)

    @staticmethod
    def get_weather_history(hours: float = 24.0) -> pd.DataFrame:
        return weather_repo.get_history(hours=hours)

    @staticmethod
    def calculate_summary_metrics(hours: float = 24.0) -> Dict[str, Any]:
        """Compute key aggregate performance indicators."""
        df_tracker = tracker_repo.get_history(hours=hours)
        df_weather = weather_repo.get_history(hours=hours)

        metrics = {
            "peak_pv_power": 0.0,
            "avg_battery_voltage": 0.0,
            "min_soc": 0.0,
            "max_soc": 0.0,
            "total_energy_wh": 0.0,
            "avg_wind_speed": 0.0,
            "max_wind_gust": 0.0,
            "avg_temp": 0.0,
            "max_temp": 0.0,
        }

        if not df_tracker.empty:
            metrics["peak_pv_power"] = round(df_tracker["pv_power"].max() if "pv_power" in df_tracker else 0.0, 1)
            metrics["avg_battery_voltage"] = round(df_tracker["battery_voltage"].mean(), 2)
            metrics["min_soc"] = round(df_tracker["battery_soc"].min(), 1)
            metrics["max_soc"] = round(df_tracker["battery_soc"].max(), 1)

        if not df_weather.empty:
            metrics["avg_wind_speed"] = round(df_weather["wind_speed"].mean(), 1)
            metrics["max_wind_gust"] = round(df_weather["wind_gust"].max(), 1)
            metrics["avg_temp"] = round(df_weather["temperature"].mean(), 1)
            metrics["max_temp"] = round(df_weather["temperature"].max(), 1)

        return metrics

analytics_service = AnalyticsService()
