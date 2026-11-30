"""Application bootstrap initialization logic."""

from database.database import db_manager
from core.logger import app_logger
from app.config import config


def bootstrap():
    """Perform pre-startup checks, database table verification, and subsystem init."""
    app_logger.info("=" * 60)
    app_logger.info("Initializing SolarTracker Desktop Monitoring System...")
    app_logger.info(f"Environment: {config.app_env} | Log Level: {config.log_level}")
    app_logger.info(f"Simulation Mode: {config.simulation_mode}")
    app_logger.info("=" * 60)

    # 1. Initialize SQLite Database & Tables
    try:
        db_manager.init_db()
        # Clean retention if needed
        db_manager.purge_old_data(config.data_retention_days)
    except Exception as e:
        app_logger.error(f"Failed to bootstrap database: {e}")
        raise

    app_logger.info("System bootstrap completed successfully.")
