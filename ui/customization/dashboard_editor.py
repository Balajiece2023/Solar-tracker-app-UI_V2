"""Dashboard Customization Studio Dialog for enabling, disabling, and rearranging widgets."""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QTableWidget,
    QTableWidgetItem,
    QHeaderView,
    QPushButton,
    QLabel,
    QCheckBox,
    QComboBox,
    QMessageBox,
)
from ui.customization.layout_manager import layout_manager
from ui.customization.widget_registry import DASHBOARD_WIDGET_CATALOG
from ui.themes.theme_manager import theme_manager


class DashboardEditorDialog(QDialog):
    """
    Dashboard Customization Studio:
    - Enable / disable individual components
    - Move Up / Down to reorder layout flow
    - Change display size
    - Reset to factory default layout
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SolarTracker • Dashboard Customization Studio")
        self.setFixedSize(700, 520)

        theme = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {theme.bg_main}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(14)

        # Header
        hdr = QVBoxLayout()
        title = QLabel("🛠️ Dashboard Customization Studio")
        title.setStyleSheet(f"font-size: 19px; font-weight: 800; color: {theme.text_primary};")
        sub = QLabel("Personalize your monitoring platform by toggling, ordering, and sizing dashboard modules.")
        sub.setStyleSheet(f"font-size: 12px; color: {theme.text_secondary};")
        hdr.addWidget(title)
        hdr.addWidget(sub)
        layout.addLayout(hdr)

        # Widget Table
        self.table = QTableWidget()
        self.table.setColumnCount(5)
        self.table.setHorizontalHeaderLabels(["# Order", "Enabled", "Component Name", "Category", "Size"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(4, QHeaderView.ResizeToContents)
        self.table.setSelectionBehavior(QTableWidget.SelectRows)
        self.table.setSelectionMode(QTableWidget.SingleSelection)
        layout.addWidget(self.table)

        # Reorder Buttons
        btn_box = QHBoxLayout()
        self.move_up_btn = QPushButton("▲ Move Up")
        self.move_up_btn.setObjectName("secondaryButton")
        self.move_up_btn.clicked.connect(self._move_up)

        self.move_down_btn = QPushButton("▼ Move Down")
        self.move_down_btn.setObjectName("secondaryButton")
        self.move_down_btn.clicked.connect(self._move_down)

        self.reset_btn = QPushButton("🔄 Reset to Default Layout")
        self.reset_btn.setObjectName("secondaryButton")
        self.reset_btn.clicked.connect(self._reset_defaults)

        btn_box.addWidget(self.move_up_btn)
        btn_box.addWidget(self.move_down_btn)
        btn_box.addStretch()
        btn_box.addWidget(self.reset_btn)
        layout.addLayout(btn_box)

        # Footer Actions
        footer = QHBoxLayout()
        footer.addStretch()
        cancel_btn = QPushButton("Cancel")
        cancel_btn.setObjectName("secondaryButton")
        cancel_btn.clicked.connect(self.reject)

        save_btn = QPushButton("💾 Save & Apply Layout")
        save_btn.clicked.connect(self._save_and_apply)

        footer.addWidget(cancel_btn)
        footer.addWidget(save_btn)
        layout.addLayout(footer)

        self._current_items = list(layout_manager.get_layout())
        self._populate_table()

    def _populate_table(self):
        self.table.setRowCount(len(self._current_items))

        for row, item in enumerate(self._current_items):
            wid = item["id"]
            meta = DASHBOARD_WIDGET_CATALOG.get(wid)
            name = meta.name if meta else wid
            cat = meta.category if meta else "Custom"

            # 0. Order number
            order_item = QTableWidgetItem(f" {row + 1} ")
            order_item.setTextAlignment(Qt.AlignCenter)
            order_item.setFlags(order_item.flags() ^ Qt.ItemIsEditable)
            self.table.setItem(row, 0, order_item)

            # 1. Checkbox
            chk = QCheckBox()
            chk.setChecked(item.get("enabled", True))
            self.table.setCellWidget(row, 1, chk)

            # 2. Name
            name_item = QTableWidgetItem(name)
            name_item.setFlags(name_item.flags() ^ Qt.ItemIsEditable)
            self.table.setItem(row, 2, name_item)

            # 3. Category
            cat_item = QTableWidgetItem(cat)
            cat_item.setFlags(cat_item.flags() ^ Qt.ItemIsEditable)
            self.table.setItem(row, 3, cat_item)

            # 4. Size ComboBox
            cb = QComboBox()
            cb.addItems(["Medium", "Large", "Full"])
            cb.setCurrentText(item.get("size", "Medium"))
            self.table.setCellWidget(row, 4, cb)

        if len(self._current_items) > 0 and self.table.currentRow() == -1:
            self.table.selectRow(0)

    def _move_up(self):
        row = self.table.currentRow()
        if row == -1 and len(self._current_items) > 1:
            row = 1
        if row > 0:
            self._sync_table_to_state()
            self._current_items[row], self._current_items[row - 1] = self._current_items[row - 1], self._current_items[row]
            self._sync_table_to_state()
            self._populate_table()
            self.table.selectRow(row - 1)

    def _move_down(self):
        row = self.table.currentRow()
        if row == -1 and len(self._current_items) > 0:
            row = 0
        if 0 <= row < len(self._current_items) - 1:
            self._sync_table_to_state()
            self._current_items[row], self._current_items[row + 1] = self._current_items[row + 1], self._current_items[row]
            self._sync_table_to_state()
            self._populate_table()
            self.table.selectRow(row + 1)

    def _sync_table_to_state(self):
        for row in range(self.table.rowCount()):
            chk = self.table.cellWidget(row, 1)
            cb = self.table.cellWidget(row, 4)
            if row < len(self._current_items):
                self._current_items[row]["enabled"] = chk.isChecked() if chk else True
                self._current_items[row]["size"] = cb.currentText() if cb else "Medium"
                self._current_items[row]["order"] = row

    def _reset_defaults(self):
        reply = QMessageBox.question(self, "Reset Layout", "Reset dashboard to original factory arrangement?", QMessageBox.Yes | QMessageBox.No)
        if reply == QMessageBox.Yes:
            layout_manager.reset_to_default()
            self._current_items = list(layout_manager.get_layout())
            self._populate_table()

    def _save_and_apply(self):
        self._sync_table_to_state()
        layout_manager.save_layout(self._current_items)
        self.accept()
