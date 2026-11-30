# ☀️ SolarTracker V2 — Advanced Industrial Solar Tracking & Meteorological Platform

[![Python 3.12+](https://img.shields.io/badge/Python-3.12%2B-blue.svg)](https://www.python.org/)
[![Qt 6 / PySide6](https://img.shields.io/badge/GUI-PySide6%20(Qt%206)-green.svg)](https://wiki.qt.io/Qt_for_Python)
[![Communication](https://img.shields.io/badge/Protocol-Ethernet%20TCP%2FIP-orange.svg)](https://en.wikipedia.org/wiki/Internet_protocol_suite)
[![Security](https://img.shields.io/badge/Security-RBAC%20Admin%20Protection-red.svg)](https://en.wikipedia.org/wiki/Role-based_access_control)
[![Tests](https://img.shields.io/badge/Tests-51%20Passed-brightgreen.svg)](tests/)

A modern, high-reliability industrial desktop application developed with **Python 3.12+** and **PySide6 (Qt 6)** for monitoring and controlling single-axis solar tracking installations and real-time meteorological weather stations over **Ethernet TCP/IP**.

---

## 📸 Visual Showcase & UI Gallery

### 1. Solar Dashboard & Real-Time Overview
| Dark Command Glassmorphism Theme | Light Crystal Atmosphere Theme |
| :---: | :---: |
| ![Dark Command](screenshots/overview_dark_command_glass.png) | ![Light Crystal](screenshots/overview_light_crystal_glass.png) |

### 2. High-Fidelity Solar Tracker Canvas (Pedestal, Torque Tube, Gear System & Motor)
| Gear System & Drive Motor Details | Motor Overcurrent / Smoke Alert Visualizer |
| :---: | :---: |
| ![Motor & Gear Details](screenshots/tracker_light_motor_gear.png) | ![Motor Overcurrent](screenshots/tracker_motor_overcurrent_smoke_fixed.png) |

### 3. Role-Based Access Control (RBAC) & Security Gatekeeper
| 🔒 View-Only Mode (Operator Locked) | 🛡️ Admin Mode Active (Unlocked Controls) |
| :---: | :---: |
| ![View Only Locked](screenshots/tracker_page_view_only_locked.png) | ![Admin Unlocked](screenshots/tracker_page_admin_unlocked_controls.png) |

| 🛡️ Admin Console (Gatekeeper Authentication) | 📡 Live Bidirectional Ethernet Packet Inspector |
| :---: | :---: |
| ![Admin Gatekeeper](screenshots/admin_console_gatekeeper_locked.png) | ![Admin Telemetry Inspector](screenshots/admin_console_unlocked_telemetry.png) |

### 4. 3-Tier Weather Modes Automation (Except Flood Mode)
| 💨 WIND Mode (3 Threshold Tiers) | 🌧️ RAIN Mode (3 Threshold Tiers) |
| :---: | :---: |
| ![WIND 3 Tiers](screenshots/weather_mode_3tier_wind.png) | ![RAIN 3 Tiers](screenshots/weather_mode_3tier_rain.png) |

| ❄️ SNOW Mode (3 Threshold Tiers) | 🌊 FLOOD Mode (11th Float Hardware Probe) |
| :---: | :---: |
| ![SNOW 3 Tiers](screenshots/weather_mode_3tier_snow.png) | ![FLOOD Single Probe](screenshots/weather_mode_3tier_flood.png) |

| ⚔️ Simultaneous Thresholds Collision Matrix | 🚨 Emergency Physical Flood Water Alert Modal |
| :---: | :---: |
| ![Collision Matrix](screenshots/weather_mode_fixed_collision_matrix.png) | ![Flood Alert Popup](screenshots/flood_alert_emergency_popup.png) |

---

## 🚀 Key V2 Capabilities & Architectural Upgrades

### 1. Bidirectional Ethernet TCP/IP Hardware Communication
Replaced legacy USB COM communication with industrial high-speed Ethernet socket streaming (`192.168.1.120:5020`):
- **Incoming Live Data Frame Parsing**:
  ```text
  DATA-DD/MM/YYYY HH:MM:SS,current_angle,target_angle,rep_soc,vcell_mv,current_ma,design_cap,rem_cap,motor_current,input_pv_voltage,<float>
  ```
- **11th Float Hardware Probe Detection**:
  - Automatically reads the 11th field (`aux_float`).
  - When `aux_float == 1.0`, immediately triggers physical flood alarm, elevates tracker to safe flat stow (`SETANG-95`), and opens high-priority emergency modal alert.
- **Meteorological Broadcast**:
  - Automatically packages and dispatches live weather station observations (`WXDATA-...` or JSON) over Ethernet TCP.

### 2. Multi-Tier Meteorological Protection (3 Threshold Tiers per Mode)
Except for Flood Mode, every meteorological mode monitors 3 configurable tiers with dedicated Ethernet TX commands dispatched upon crossing:
- **💨 WIND**:
  - **Level 1 (35 km/h)**: Transmits `SETANG-65` (Precautionary Tilt Warning)
  - **Level 2 (55 km/h)**: Transmits `SETANG-80` (Deflection Defense Angle)
  - **Level 3 (75 km/h)**: Transmits `SETANG-95` (Critical Stow Flat 0°)
- **🌧️ RAIN**:
  - **Level 1 (5 mm/h / 10 mm daily)**: Transmits `SETANG-110` (Panel Surface Wash)
  - **Level 2 (20 mm/h / 30 mm daily)**: Transmits `SETANG-125` (Drain Runoff Tilt)
  - **Level 3 (45 mm/h / 60 mm daily)**: Transmits `SETANG-140` (Torrential Storm Shed)
- **❄️ SNOW**:
  - **Level 1 (≤ +3.0°C)**: Transmits `SETANG-115` (Frost Hazard Tilt)
  - **Level 2 (≤ 0.0°C)**: Transmits `SETANG-135` (Freezing / Snow Risk)
  - **Level 3 (≤ -5.0°C)**: Transmits `SETANG-150` (Deep Blizzard Shed)
- **🌊 FLOOD**:
  - Single hardware telemetry bit (`aux_float == 1.0` on pedestal).
  - Transmits `SETANG-95` and pops modal notification.

### 3. Simultaneous Threshold Collision Matrix
When multiple severe meteorological events hit simultaneously (e.g. `WIND+RAIN` or `RAIN+SNOW`), the system resolves the conflict by looking up user-configured priority overrides and immediately dispatches the designated composite command.

### 4. General & Position Control Modes
- **TRACK Mode**: Dispatches `LP-0,1` (Engage automated astronomical tracking loop)
- **TEST / LOOP MODE**: Dispatches `LP-1,0` (Engage continuous sweep test loop)
- **STOW Mode**: Dispatches `LP-0,0` (Safe hold lock)
- **Position Modes**: Configurable single-click buttons for `EAST`, `WEST`, and `FLAT` orientations.

### 5. Role-Based Access Control (RBAC) Security
- **Normal Operators**: View-Only access across all telemetry dashboards, gauges, and historical trends. Actuator controls and configuration parameters are locked.
- **Admin Authentication**: Passphrase-protected (`Universal123` / `admin`). Unlocks the dedicated **🛡️ Admin Console**, bidirectional telemetry stream inspector, manual position sliders, weather thresholds, and configuration persistence.

---

## 📂 Project Structure

```
SolarTracker_V2/
├── app/                      # Application initialization & config loader
├── assets/                   # Photorealistic solar panel wafer & gear assets
├── communication/            # Ethernet TCP client, packet parser, and simulated telemetry
│   ├── ethernet_client.py    # Industrial TCP client with auto-reconnect
│   ├── tcp_receiver.py       # DATA- 11-field frame parser with aux_float flood probe
│   └── simulated_provider.py # Realistic celestial physics simulation engine
├── core/                     # Constants, event bus signals, and structured logging
├── database/                 # SQLite local telemetry history and retention
├── models/                   # Dataclasses (TrackerData, WeatherData, AlarmModel)
├── scenario_engine/          # 18 Atmospheric environmental scenarios & priority resolution
├── screenshots/              # High-resolution UI screenshots & documentation art
├── services/                 # Business logic services
│   ├── auth_service.py       # RBAC authentication & permission enforcement
│   ├── tracker_service.py    # Tracker kinematics & hardware bridge
│   ├── weather_service.py    # WeatherCloud, Wunderground, Open-Meteo & Ethernet sync
│   └── weather_mode_service.py # 3-tier threshold evaluation & collision resolution
├── tests/                    # Comprehensive unit tests (51 test cases)
├── ui/                       # Modern PySide6 (Qt 6) UI components
│   ├── canvas/               # 2D/3D animated solar panel, pedestal, gear & motor
│   ├── components/           # Liquid battery vessel, motor visualizer, weather gauges
│   ├── dialogs/              # Weather mode dialog (3 tiers), flood alert popup, admin login
│   ├── pages/                # Overview, Tracker, Weather, Analytics, Alarms, Admin Console
│   └── themes/               # 5 selectable Glassmorphism themes
├── main.py                   # Application entry point
├── tracker_config.json       # Persisted thresholds, collision matrix & position commands
└── requirements.txt          # Python dependencies
```

---

## ⚙️ Installation & Quick Start

### 1. Prerequisites
- Python 3.12+ (64-bit recommended)
- Git

### 2. Setup Virtual Environment
```bash
# Clone the repository
git clone https://github.com/Balajiece2023/Solar-tracker-app-UI_V2.git
cd Solar-tracker-app-UI_V2

# Create virtual environment
python -m venv .venv

# Activate virtual environment
# Windows (PowerShell):
.\.venv\Scripts\Activate.ps1
# Windows (CMD):
.\.venv\Scripts\activate.bat
# Linux/macOS:
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 3. Launch the Application
```bash
python main.py
```

### 4. Run Automated Test Suite
```bash
python -m unittest discover tests
```

---

## 🔐 Default Credentials
- **Admin Password**: `Universal123` or `admin`
- *(Can be changed from Admin Console or `.env` configuration).*

---

## 📄 License
This project is proprietary and confidential. Developed for industrial solar tracking automation installations.
