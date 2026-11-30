"""Theme definitions and color palettes for the 5 Selectable UI Themes."""

from dataclasses import dataclass, field
from enum import Enum
from typing import List, Any, Optional


class ThemeId(str, Enum):
    SOLAR_HORIZON = "solar_horizon"       # Theme 1: Default White & Electric Blue
    CINEMATIC_NATURE = "cinematic_nature" # Theme 2: Environmental Storytelling
    DARK_COMMAND = "dark_command"         # Theme 3: Deep Navy & Neon Cyan
    MINIMAL_ANALYTICS = "minimal_analytics" # Theme 4: Compact Monochrome Engineering
    AURORA_ENERGY = "aurora_energy"       # Theme 5: Deep Violet & Neon Emerald/Cyan


@dataclass
class ThemeDefinition:
    id: ThemeId
    name: str
    tagline: str
    description: str
    bg_main: str
    card_bg: str
    card_border: str
    text_primary: str
    text_secondary: str
    primary_accent: str
    secondary_accent: str
    glow_color: str
    is_dark: bool
    preview_colors: List[str]

    def get_glass_style(
        self,
        opacity: float = 0.60,
        border_radius: int = 16,
        scenario_state: Any = None,
    ) -> str:
        """Produce dynamic frosted glassmorphism stylesheet adapting to light vs dark themes and environmental scenarios."""
        # Check scenario ambiance if provided
        is_night_or_storm = False
        accent_tint = None
        if scenario_state is not None:
            primary = getattr(scenario_state, "primary_scenario", None)
            if primary:
                name = getattr(primary, "name", str(primary))
                if name in ("NIGHT", "CYCLONE", "EXTREME_WIND"):
                    is_night_or_storm = True
                elif name in ("RAINY", "HEAVY_RAIN", "FLOODING"):
                    accent_tint = "rgba(14, 165, 233, 0.40)"
                elif name in ("HIGH_TEMP", "HIGH_SOLAR"):
                    accent_tint = "rgba(245, 158, 11, 0.35)"

        if not self.is_dark and not is_night_or_storm:
            # Crystal Frosted Light Glass (Solar Horizon / Minimal Analytics)
            alpha = min(0.92, max(0.55, opacity + 0.18))
            bg = f"rgba(255, 255, 255, {alpha:.2f})"
            border = accent_tint or "rgba(203, 213, 225, 0.85)"
        else:
            # Luminous Smoked Obsidian Glass (Dark Command / Night / Storms)
            alpha = min(0.85, max(0.40, opacity))
            bg = f"rgba(15, 23, 42, {alpha:.2f})"
            border = accent_tint or "rgba(255, 255, 255, 0.14)"

        return f"background-color: {bg}; border: 1px solid {border}; border-radius: {border_radius}px;"

    def generate_qss(self) -> str:
        """Produce fully styled Qt QSS stylesheet tailored for this theme."""
        return f"""
        QWidget {{
            font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, sans-serif;
            color: {self.text_primary};
            background-color: transparent;
            font-size: 13px;
        }}

        QMainWindow, QDialog {{
            background-color: {self.bg_main};
        }}

        /* Scrollbars */
        QScrollBar:vertical {{
            border: none;
            background: transparent;
            width: 6px;
            margin: 0px;
        }}
        QScrollBar::handle:vertical {{
            background: {self.card_border};
            min-height: 24px;
            border-radius: 3px;
        }}
        QScrollBar::handle:vertical:hover {{
            background: {self.primary_accent};
        }}
        QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
            height: 0px;
        }}

        /* Cards */
        QFrame#cardFrame {{
            background-color: {self.card_bg};
            border: 1px solid {self.card_border};
            border-radius: 12px;
        }}
        QFrame#cardFrame:hover {{
            border: 1px solid {self.primary_accent}80;
        }}

        /* Buttons */
        QPushButton {{
            background-color: {self.primary_accent};
            color: #FFFFFF;
            border: none;
            border-radius: 8px;
            padding: 8px 16px;
            font-weight: 600;
        }}
        QPushButton:hover {{
            background-color: {self.secondary_accent};
        }}
        QPushButton#secondaryButton {{
            background-color: {self.card_bg};
            color: {self.text_primary};
            border: 1px solid {self.card_border};
        }}
        QPushButton#secondaryButton:hover {{
            background-color: {self.card_border}60;
        }}

        /* Inputs */
        QLineEdit, QSpinBox, QDoubleSpinBox, QComboBox {{
            background-color: {self.card_bg};
            border: 1px solid {self.card_border};
            border-radius: 6px;
            padding: 6px 10px;
            color: {self.text_primary};
        }}
        QLineEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {{
            border: 1.5px solid {self.primary_accent};
        }}

        /* Tables */
        QTableWidget, QTableView {{
            background-color: {self.card_bg};
            border: 1px solid {self.card_border};
            border-radius: 8px;
            gridline-color: {self.card_border};
            selection-background-color: {self.primary_accent}25;
            selection-color: {self.primary_accent};
        }}
        QHeaderView::section {{
            background-color: {self.bg_main};
            color: {self.text_secondary};
            padding: 8px 12px;
            border: none;
            border-bottom: 1px solid {self.card_border};
            font-weight: 700;
            font-size: 11px;
        }}

        /* Danger Button */
        QPushButton#dangerButton {{
            background-color: #DC2626;
            color: #FFFFFF;
        }}
        QPushButton#dangerButton:hover {{
            background-color: #B91C1C;
        }}

        /* Tabs */
        QTabWidget::pane {{
            border: 1px solid {self.card_border};
            background-color: {self.card_bg};
            border-radius: 8px;
        }}
        QTabBar::tab {{
            background-color: {self.bg_main};
            color: {self.text_secondary};
            padding: 8px 16px;
            border-top-left-radius: 6px;
            border-top-right-radius: 6px;
            font-weight: 600;
        }}
        QTabBar::tab:selected {{
            background-color: {self.card_bg};
            color: {self.primary_accent};
            font-weight: 700;
            border-bottom: 2px solid {self.primary_accent};
        }}

        /* Group Boxes */
        QGroupBox {{
            border: 1px solid {self.card_border};
            border-radius: 8px;
            margin-top: 12px;
            padding-top: 14px;
            font-weight: 700;
            color: {self.primary_accent};
        }}
        QGroupBox::title {{
            subcontrol-origin: margin;
            subcontrol-position: top left;
            left: 12px;
            padding: 0 4px;
        }}

        /* Progress Bars */
        QProgressBar {{
            background-color: {self.card_border};
            border-radius: 4px;
            text-align: center;
            color: {self.text_primary};
            font-size: 10px;
            font-weight: 700;
        }}
        QProgressBar::chunk {{
            background-color: {self.primary_accent};
            border-radius: 4px;
        }}

        /* Checkboxes & Radios */
        QCheckBox, QRadioButton {{
            color: {self.text_primary};
            spacing: 8px;
        }}
        """


THEMES: dict[ThemeId, ThemeDefinition] = {
    # 1. Solar Horizon (Default)
    ThemeId.SOLAR_HORIZON: ThemeDefinition(
        id=ThemeId.SOLAR_HORIZON,
        name="Solar Horizon",
        tagline="Bright Industrial Clarity",
        description="Clean white and electric blue palette with subtle atmospheric sky highlights.",
        bg_main="#F5F8FC",
        card_bg="#FFFFFF",
        card_border="#E2E8F0",
        text_primary="#172B4D",
        text_secondary="#718096",
        primary_accent="#2563EB",
        secondary_accent="#1D4ED8",
        glow_color="#06B6D4",
        is_dark=False,
        preview_colors=["#F5F8FC", "#FFFFFF", "#2563EB", "#06B6D4"],
    ),

    # 2. Cinematic Nature
    ThemeId.CINEMATIC_NATURE: ThemeDefinition(
        id=ThemeId.CINEMATIC_NATURE,
        name="Cinematic Nature",
        tagline="Living Environmental Storytelling",
        description="Rich sky tones, golden sunlight radiance, and immersive weather-driven horizons.",
        bg_main="#0C1B2A",
        card_bg="#142B42EE",
        card_border="#1E3E5F",
        text_primary="#F8FAFC",
        text_secondary="#94A3B8",
        primary_accent="#0284C7",
        secondary_accent="#0369A1",
        glow_color="#F59E0B",
        is_dark=True,
        preview_colors=["#0C1B2A", "#142B42", "#0284C7", "#F59E0B"],
    ),

    # 3. Dark Command Center
    ThemeId.DARK_COMMAND: ThemeDefinition(
        id=ThemeId.DARK_COMMAND,
        name="Dark Command",
        tagline="Industrial Mission Control",
        description="Deep pitch obsidian and neon cyan accents designed for high-contrast operations.",
        bg_main="#0B1120",
        card_bg="#111827",
        card_border="#1F2937",
        text_primary="#F9FAFB",
        text_secondary="#9CA3AF",
        primary_accent="#06B6D4",
        secondary_accent="#0891B2",
        glow_color="#06B6D4",
        is_dark=True,
        preview_colors=["#0B1120", "#111827", "#06B6D4", "#38BDF8"],
    ),

    # 4. Minimal Analytics
    ThemeId.MINIMAL_ANALYTICS: ThemeDefinition(
        id=ThemeId.MINIMAL_ANALYTICS,
        name="Minimal Analytics",
        tagline="Precision Swiss Engineering",
        description="Monochrome precision, architectural typography, and ultra-crisp telemetry charts.",
        bg_main="#FAFAFA",
        card_bg="#FFFFFF",
        card_border="#E5E5E5",
        text_primary="#18181B",
        text_secondary="#71717A",
        primary_accent="#18181B",
        secondary_accent="#27272A",
        glow_color="#71717A",
        is_dark=False,
        preview_colors=["#FAFAFA", "#FFFFFF", "#18181B", "#71717A"],
    ),

    # 5. Aurora Energy
    ThemeId.AURORA_ENERGY: ThemeDefinition(
        id=ThemeId.AURORA_ENERGY,
        name="Aurora Energy",
        tagline="Bioluminescent Clean Power",
        description="Deep cosmic indigo and vibrant emerald aurora gradients showcasing dynamic power flow.",
        bg_main="#0F172A",
        card_bg="#1E1B4B",
        card_border="#312E81",
        text_primary="#F8FAFC",
        text_secondary="#A5B4FC",
        primary_accent="#10B981",
        secondary_accent="#059669",
        glow_color="#34D399",
        is_dark=True,
        preview_colors=["#0F172A", "#1E1B4B", "#10B981", "#34D399"],
    ),
}
