@echo off
title CrewGage - Crew Performance Tracker
cd /d "%~dp0"
.venv\Scripts\python -m app.main
if %errorlevel% neq 0 (
    echo.
    echo [ERROR] Application exited with error code %errorlevel%.
    echo Press any key to close...
    pause > nul
)
