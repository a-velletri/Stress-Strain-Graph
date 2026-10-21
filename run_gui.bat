@echo off
echo ===============================================
echo Stress-Strain Analysis GUI
echo ===============================================
echo.
echo Starting application...
echo.

python stress_strain_gui.py

if %ERRORLEVEL% NEQ 0 (
    echo.
    echo ===============================================
    echo ERROR: Failed to start the application
    echo ===============================================
    echo.
    echo Possible causes:
    echo 1. Python is not installed or not in PATH
    echo 2. Required packages are not installed
    echo.
    echo To install required packages, run:
    echo    pip install -r requirements_gui.txt
    echo.
    pause
)
