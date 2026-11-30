"""Visual snapshot verification of V2 with V1 ported features:
- Overview Dashboard with living telemetry
- Communication Page with DATA- hardware stream
- Settings Page with 7:00 PM Email & Firebase Cloud sections
- Admin Login & Configuration dialogs
"""

import sys
import os
import time

# Ensure workspace root is in sys.path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QTimer
from ui.main_window import MainWindow
from ui.dialogs.admin_config_dialog import AdminConfigDialog
from ui.dialogs.admin_login_dialog import AdminLoginDialog


def main():
    app = QApplication.instance()
    if not app:
        app = QApplication(sys.argv)

    window = MainWindow()
    window.resize(1340, 840)
    window.show()

    # Step 1: Capture Overview page
    app.processEvents()
    time.sleep(0.3)
    app.processEvents()
    window.grab().save("mainwindow_v2_migrated_overview.png")
    print("Saved mainwindow_v2_migrated_overview.png")

    # Step 2: Switch to Communication Page (Index 6)
    window.page_stack.setCurrentIndex(6)
    window.sidebar.set_active_index(6)
    window.header.set_title_from_index(6)
    app.processEvents()
    time.sleep(0.5)
    app.processEvents()
    window.grab().save("mainwindow_v2_migrated_communication.png")
    print("Saved mainwindow_v2_migrated_communication.png")

    # Step 3: Switch to Settings Page (Index 8)
    window.page_stack.setCurrentIndex(8)
    window.sidebar.set_active_index(8)
    window.header.set_title_from_index(8)
    app.processEvents()
    time.sleep(0.5)
    app.processEvents()
    window.grab().save("mainwindow_v2_migrated_settings.png")
    print("Saved mainwindow_v2_migrated_settings.png")

    # Step 4: Capture Admin Config Dialog
    dialog = AdminConfigDialog(window)
    dialog.show()
    app.processEvents()
    time.sleep(0.3)
    app.processEvents()
    dialog.grab().save("dialog_admin_config.png")
    print("Saved dialog_admin_config.png")
    dialog.close()

    window.close()
    print("All migration UI screenshots successfully captured!")


if __name__ == "__main__":
    main()
