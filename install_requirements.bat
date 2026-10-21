@echo off
echo ===============================================
echo Installing Required Packages
echo ===============================================
echo.
echo This will install the following packages:
echo - pandas (Excel file handling)
echo - numpy (Numerical operations)
echo - matplotlib (Plotting)
echo - scipy (Statistics)
echo - openpyxl (Excel writing)
echo - PyQt5 (GUI framework)
echo.
echo ===============================================
echo.

pause

echo Installing packages...
echo.

pip install -r requirements_gui.txt

if %ERRORLEVEL% EQU 0 (
    echo.
    echo ===============================================
    echo SUCCESS! All packages installed successfully
    echo ===============================================
    echo.
    echo You can now run the application by:
    echo 1. Double-clicking run_gui.bat
    echo 2. Or running: python stress_strain_gui.py
    echo.
) else (
    echo.
    echo ===============================================
    echo ERROR: Installation failed
    echo ===============================================
    echo.
    echo Please check:
    echo 1. Python is properly installed
    echo 2. pip is available
    echo 3. You have internet connection
    echo.
)

pause
