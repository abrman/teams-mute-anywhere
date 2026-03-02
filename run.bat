@echo off
cd /d "%~dp0"

:: Create venv if it doesn't exist yet
if not exist ".venv" (
    echo Creating virtual environment...
    python -m venv .venv
)

:: Install dependencies into the venv if not already installed
.venv\Scripts\pip show pystray >nul 2>&1
if errorlevel 1 (
    echo Installing dependencies...
    .venv\Scripts\pip install websocket-client pystray pillow pynput
)

:: Run the app using the venv's pythonw (no console window)
start "" ".venv\Scripts\pythonw.exe" teams_mute_tray.py