"""Layout Manager handling persistence and configuration of dashboard components."""

import json
from pathlib import Path
from typing import List, Dict, Any
from PySide6.QtCore import QObject, Signal
from ui.customization.widget_registry import DASHBOARD_WIDGET_CATALOG, WidgetMetadata
from core.logger import app_logger

LAYOUT_FILE = Path("dashboard_layout.json")


class LayoutManager(QObject):
    layout_changed = Signal()

    def __init__(self):
        super().__init__()
        self._items: List[Dict[str, Any]] = []
        self._load_layout()

    def get_layout(self) -> List[Dict[str, Any]]:
        return list(self._items)

    def is_widget_enabled(self, widget_id: str) -> bool:
        for it in self._items:
            if it["id"] == widget_id:
                return it.get("enabled", True)
        return True

    def save_layout(self, items: List[Dict[str, Any]]):
        self._items = items
        try:
            with open(LAYOUT_FILE, "w", encoding="utf-8") as f:
                json.dump(self._items, f, indent=2)
            app_logger.info("Dashboard custom layout successfully persisted.")
        except Exception as e:
            app_logger.error(f"Failed to save dashboard layout: {e}")
        self.layout_changed.emit()

    def reset_to_default(self):
        self._items = [
            {
                "id": meta.id,
                "enabled": meta.default_enabled,
                "order": meta.default_order,
                "size": meta.default_size,
            }
            for meta in sorted(DASHBOARD_WIDGET_CATALOG.values(), key=lambda m: m.default_order)
        ]
        self.save_layout(self._items)

    def _load_layout(self):
        if LAYOUT_FILE.exists():
            try:
                with open(LAYOUT_FILE, "r", encoding="utf-8") as f:
                    self._items = json.load(f)
                return
            except Exception as e:
                app_logger.warning(f"Could not load custom layout, using defaults: {e}")
        self.reset_to_default()


layout_manager = LayoutManager()
