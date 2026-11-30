@echo off
rem Launcher for GODMODE (used when running directly from the project dir on Windows)
setlocal
set "PROJECT_DIR=%~dp0"
set "VENV_DIR=%PROJECT_DIR%.venv"

if not exist "%VENV_DIR%\Scripts\python.exe" (
    echo Virtual environment not found. Run install.ps1 first.
    exit /b 1
)

"%VENV_DIR%\Scripts\python.exe" "%PROJECT_DIR%godmode\main.py" %*
