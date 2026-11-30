"""Application logging setup using loguru."""

import os
import sys
from pathlib import Path
from loguru import logger

LOGS_DIR = Path("logs")
LOGS_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOGS_DIR / "solartracker.log"

def setup_logger(debug: bool = True, log_level: str = "INFO"):
    """Configure loguru formatters and output sinks."""
    logger.remove()
    
    # Console sink
    logger.add(
        sys.stdout,
        colorize=True,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level="DEBUG" if debug else log_level,
    )
    
    # Rotating file sink
    logger.add(
        str(LOG_FILE),
        rotation="10 MB",
        retention="30 days",
        compression="zip",
        format="{time:YYYY-MM-DD HH:mm:ss.SSS} | {level: <8} | {name}:{function}:{line} - {message}",
        level="DEBUG",
        enqueue=True,
    )
    
    return logger

app_logger = setup_logger()
