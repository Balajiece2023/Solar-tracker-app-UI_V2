# -*- mode: python ; coding: utf-8 -*-
from pathlib import Path

block_cipher = None
BASE_DIR = Path.cwd()

a = Analysis(
    ['main.py'],
    pathex=[str(BASE_DIR)],
    binaries=[],
    datas=[
        ('assets', 'assets'),
        ('.env.example', '.'),
    ],
    hiddenimports=[
        'PySide6.QtCore',
        'PySide6.QtGui',
        'PySide6.QtWidgets',
        'pyqtgraph',
        'sqlalchemy',
        'sqlalchemy.sql.default_comparator',
        'pydantic',
        'loguru',
        'httpx',
        'pandas',
        'numpy',
        'sqlite3',
        'scenario_engine',
        'scenario_engine.scenario_state',
        'scenario_engine.scenario_priority',
        'scenario_engine.scenario_rules',
        'scenario_engine.scenario_manager',
        'ui.themes',
        'ui.themes.theme_definition',
        'ui.themes.theme_manager',
        'ui.themes.theme_gallery',
        'ui.customization',
        'ui.customization.widget_registry',
        'ui.customization.layout_manager',
        'ui.customization.dashboard_editor',
        'ui.dialogs.scenario_simulator_dialog',
        'ui.components.full_screen_scenario_background',
        'ui.components.real_solar_panel_tracker',
        'ui.components.automotive_arc_gauge',
        'ui.components.automotive_kpi_tile',
        'ui.components.automotive_status_bar',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[
        'PySide6.QtWebEngine',
        'PySide6.QtWebEngineWidgets',
        'PySide6.QtWebEngineCore',
        'tkinter',
        'matplotlib',
        'scipy',
    ],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,
    name='SolarTracker',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=str(BASE_DIR / 'assets' / 'icons' / 'app_icon.ico'),
)

coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='SolarTracker',
)
