@echo off
echo ========================================================
echo Building SolarTracker Desktop Application for Windows...
echo ========================================================

if exist ".venv\Scripts\activate.bat" (
    call .venv\Scripts\activate.bat
)

echo [1/3] Verifying dependencies...
python -m pip install -r requirements.txt

echo [2/3] Generating application icons...
python create_icons.py

echo [3/3] Compiling standalone Windows distribution via PyInstaller...
pyinstaller --clean solartracker.spec

echo ========================================================
echo Build complete! Executable is located in dist\SolarTracker\
echo Run: dist\SolarTracker\SolarTracker.exe
echo ========================================================
pause
