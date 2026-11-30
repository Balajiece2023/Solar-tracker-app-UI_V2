"""Test script verifying the complete dashboard customization workflow."""

import os
import sys
import unittest
from pathlib import Path

# Add project root to sys.path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from PySide6.QtWidgets import QApplication
if not QApplication.instance():
    app = QApplication(sys.argv)

from ui.customization.layout_manager import layout_manager
from ui.customization.dashboard_editor import DashboardEditorDialog
from ui.pages.overview_page import OverviewPage


class TestCustomizeWorkflow(unittest.TestCase):
    def setUp(self):
        layout_manager.reset_to_default()

    def test_customizer_dialog_reorder_and_save(self):
        page = OverviewPage()
        dialog = DashboardEditorDialog()

        # Initial order: 0 is hero_tracker, 1 is battery_storage
        initial_layout = layout_manager.get_layout()
        self.assertEqual(initial_layout[0]["id"], "hero_tracker")
        self.assertEqual(initial_layout[1]["id"], "battery_storage")

        # Select row 0 and click Move Down
        dialog.table.selectRow(0)
        dialog._move_down()

        # Verify swapped in dialog items
        self.assertEqual(dialog._current_items[0]["id"], "battery_storage")
        self.assertEqual(dialog._current_items[1]["id"], "hero_tracker")

        # Save and apply
        dialog._save_and_apply()

        # Verify layout manager persisted swapped order
        new_layout = layout_manager.get_layout()
        self.assertEqual(new_layout[0]["id"], "battery_storage")
        self.assertEqual(new_layout[1]["id"], "hero_tracker")

        # Verify OverviewPage layout order updated live
        # Item 0 is narrative bar, Item 1 should now be battery_section, Item 2 hero_card
        self.assertEqual(page.content_layout.itemAt(1).widget(), page._modules["battery_storage"])
        self.assertEqual(page.content_layout.itemAt(2).widget(), page._modules["hero_tracker"])

    def test_customizer_toggle_and_size(self):
        page = OverviewPage()
        page.show()
        dialog = DashboardEditorDialog()

        # Disable hero_tracker and change size via table widgets
        chk = dialog.table.cellWidget(0, 1)
        chk.setChecked(False)
        cb = dialog.table.cellWidget(0, 4)
        cb.setCurrentText("Medium")
        dialog._save_and_apply()

        # Check hidden and size applied
        self.assertTrue(page._modules["hero_tracker"].isHidden())
        self.assertEqual(page._modules["hero_tracker"].maximumHeight(), 360)

        # Reset to defaults
        layout_manager.reset_to_default()
        page._apply_custom_layout()
        self.assertFalse(page._modules["hero_tracker"].isHidden())


if __name__ == "__main__":
    unittest.main()
