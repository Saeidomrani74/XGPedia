@echo off
chcp 65001 >nul
setlocal
cd /d "%~dp0"

set "PY_CMD=python"
if exist ".venv\Scripts\python.exe" set "PY_CMD=.venv\Scripts\python.exe"
if exist "venv\Scripts\python.exe" set "PY_CMD=venv\Scripts\python.exe"

echo ==================================================
echo   XGPedia - Building Versioned Handoff ZIP...
echo ==================================================

"%PY_CMD%" tools\build_handoff_zip.py

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to build versioned handoff zip. Make sure Python is installed.
) else (
    echo.
    echo Done! Versioned XGPedia handoff ZIP is ready in project root.
)
echo.
pause
