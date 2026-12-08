@echo off
chcp 65001 >nul
title YTExporter
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
    echo [YTExporter] Creating virtual environment...
    python -m venv .venv
    if errorlevel 1 (
        echo [ERROR] Python 3.11+ not found in PATH.
        pause
        exit /b 1
    )
    echo [YTExporter] Installing dependencies...
    .venv\Scripts\pip.exe install -r requirements.txt
)

.venv\Scripts\python.exe run.py
pause
