"""Theme Manager handling theme switching, stylesheet distribution, and persistence."""

import json
from pathlib import Path
from PySide6.QtCore import QObject, Signal
from PySide6.QtWidgets import QApplication
from ui.themes.theme_definition import ThemeId, ThemeDefinition, THEMES
from core.logger import app_logger

THEME_CONFIG_FILE = Path("theme_config.json")


class ThemeManager(QObject):
    theme_changed = Signal(object)  # Emits ThemeDefinition

    def __init__(self):
        super().__init__()
        self._current_theme_id: ThemeId = ThemeId.SOLAR_HORIZON
        self._load_saved_theme()

    @property
    def current_theme(self) -> ThemeDefinition:
        return THEMES.get(self._current_theme_id, THEMES[ThemeId.SOLAR_HORIZON])

    def set_theme(self, theme_id: ThemeId):
        if theme_id not in THEMES:
            return

        self._current_theme_id = theme_id
        theme = self.current_theme
        self._save_theme(theme_id)

        # Apply QSS globally to QApplication if initialized
        app = QApplication.instance()
        if app:
            app.setStyleSheet(theme.generate_qss())

        self.theme_changed.emit(theme)
        app_logger.info(f"Theme switched to: {theme.name} ({theme_id.value})")

    def _save_theme(self, theme_id: ThemeId):
        try:
            with open(THEME_CONFIG_FILE, "w", encoding="utf-8") as f:
                json.dump({"theme_id": theme_id.value}, f)
        except Exception as e:
            app_logger.warning(f"Failed to persist theme preference: {e}")

    def _load_saved_theme(self):
        if THEME_CONFIG_FILE.exists():
            try:
                with open(THEME_CONFIG_FILE, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    tid_str = data.get("theme_id", "")
                    for tid in ThemeId:
                        if tid.value == tid_str:
                            self._current_theme_id = tid
                            break
            except Exception as e:
                app_logger.warning(f"Could not load theme config: {e}")


# Global theme manager singleton
theme_manager = ThemeManager()
