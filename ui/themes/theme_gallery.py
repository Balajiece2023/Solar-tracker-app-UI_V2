"""Theme Gallery Dialog with rich visual preview cards for theme switching."""

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QColor, QPen
from PySide6.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QFrame,
    QLabel,
    QPushButton,
)
from ui.themes.theme_definition import ThemeId, ThemeDefinition, THEMES
from ui.themes.theme_manager import theme_manager


class ThemeCardWidget(QFrame):
    """Clickable card displaying palette swatches and theme personality."""

    def __init__(self, theme: ThemeDefinition, is_active: bool, on_select, parent=None):
        super().__init__(parent)
        self.theme = theme
        self.on_select = on_select
        self.is_active = is_active

        self.setObjectName("themeCard")
        self.setFixedSize(220, 240)
        self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 14, 14, 14)
        layout.setSpacing(8)

        # Swatch bar preview
        swatch_frame = QFrame()
        swatch_frame.setFixedHeight(64)
        sh = QHBoxLayout(swatch_frame)
        sh.setContentsMargins(0, 0, 0, 0)
        sh.setSpacing(4)
        for col in theme.preview_colors:
            sw = QFrame()
            sw.setStyleSheet(f"background-color: {col}; border-radius: 6px; border: 1px solid rgba(0,0,0,0.1);")
            sh.addWidget(sw)
        layout.addWidget(swatch_frame)

        # Theme Name & Tagline
        name_lbl = QLabel(theme.name)
        name_lbl.setStyleSheet(f"font-size: 15px; font-weight: 800; color: {theme.text_primary};")
        layout.addWidget(name_lbl)

        tagline_lbl = QLabel(theme.tagline)
        tagline_lbl.setStyleSheet(f"font-size: 11px; font-weight: 600; color: {theme.primary_accent};")
        layout.addWidget(tagline_lbl)

        desc_lbl = QLabel(theme.description)
        desc_lbl.setWordWrap(True)
        desc_lbl.setStyleSheet(f"font-size: 10px; color: {theme.text_secondary};")
        layout.addWidget(desc_lbl, 1)

        # Apply / Active Button
        self.btn = QPushButton("Active" if is_active else "Apply Theme")
        self.btn.setFixedHeight(30)
        self.btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {theme.primary_accent if not is_active else "#16A34A"};
                color: #FFFFFF;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 700;
            }}
        """)
        self.btn.clicked.connect(self._on_clicked)
        layout.addWidget(self.btn)

        self._update_border()

    def mousePressEvent(self, event):
        self._on_clicked()

    def _on_clicked(self):
        self.on_select(self.theme.id)

    def _update_border(self):
        border_col = "#16A34A" if self.is_active else self.theme.card_border
        border_w = 2.5 if self.is_active else 1.0
        self.setStyleSheet(f"""
            QFrame#themeCard {{
                background-color: {self.theme.card_bg};
                border: {border_w}px solid {border_col};
                border-radius: 12px;
            }}
        """)


class ThemeGalleryDialog(QDialog):
    """Theme Studio Dialog presenting the 5 selectable visual themes."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("SolarTracker Theme Studio • Visual Experiences")
        self.setFixedSize(760, 560)

        theme = theme_manager.current_theme
        self.setStyleSheet(f"""
            QDialog {{
                background-color: {theme.bg_main};
            }}
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 20)
        layout.setSpacing(16)

        # Header
        hdr = QVBoxLayout()
        title = QLabel("🎨 Theme Studio & Environmental Aesthetics")
        title.setStyleSheet(f"font-size: 20px; font-weight: 800; color: {theme.text_primary};")
        sub = QLabel("Select an ambient theme to transform your SolarTracker platform in real-time.")
        sub.setStyleSheet(f"font-size: 13px; color: {theme.text_secondary};")
        hdr.addWidget(title)
        hdr.addWidget(sub)
        layout.addLayout(hdr)

        # Grid of Themes
        self.grid = QGridLayout()
        self.grid.setSpacing(14)
        self._populate_themes()
        layout.addLayout(self.grid)

        # Footer
        footer = QHBoxLayout()
        footer.addStretch()
        close_btn = QPushButton("Done")
        close_btn.setFixedSize(100, 36)
        close_btn.clicked.connect(self.accept)
        footer.addWidget(close_btn)
        layout.addLayout(footer)

    def _populate_themes(self):
        # Clear grid
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        current_id = theme_manager.current_theme.id
        row, col = 0, 0
        for tid, tdef in THEMES.items():
            card = ThemeCardWidget(tdef, tid == current_id, self._on_theme_selected, self)
            self.grid.addWidget(card, row, col)
            col += 1
            if col >= 3:
                col = 0
                row += 1

    def _on_theme_selected(self, theme_id: ThemeId):
        theme_manager.set_theme(theme_id)
        # Update cards
        self._populate_themes()
        cur = theme_manager.current_theme
        self.setStyleSheet(f"QDialog {{ background-color: {cur.bg_main}; }}")
