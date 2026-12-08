@echo off
chcp 65001 >nul
title YouTube Uploader
cd /d "%~dp0"
.venv\Scripts\python.exe main.py
pause