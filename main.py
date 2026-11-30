"""Entry point for SolarTracker Desktop Application."""

import sys
from app.bootstrap import bootstrap
from app.application import SolarTrackerApplication
from core.logger import app_logger


def main():
    try:
        bootstrap()
        app = SolarTrackerApplication()
        sys.exit(app.run())
    except Exception as e:
        app_logger.critical(f"Fatal application error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
