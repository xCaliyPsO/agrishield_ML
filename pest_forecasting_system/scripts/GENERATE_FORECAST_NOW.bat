@echo off
REM AgriShield - Generate Pest Forecast Now
REM Quick command to generate 7-day pest forecast

echo ============================================
echo   AGRISHIELD PEST FORECAST GENERATOR
echo ============================================
echo.

cd /d "%~dp0"

echo Generating 7-day pest forecast...
echo.

REM Try python command first
python generate_real_forecast.py 2>nul
if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo   SUCCESS! Forecast generated!
    echo ============================================
    echo.
    echo Open your browser and go to:
    echo http://localhost/Proto1/pest_forecast_dashboard.php
    echo.
    pause
    exit /b 0
)

REM Try py command if python failed
py generate_real_forecast.py 2>nul
if %errorlevel% equ 0 (
    echo.
    echo ============================================
    echo   SUCCESS! Forecast generated!
    echo ============================================
    echo.
    echo Open your browser and go to:
    echo http://localhost/Proto1/pest_forecast_dashboard.php
    echo.
    pause
    exit /b 0
)

REM Both failed - show error
echo.
echo ============================================
echo   ERROR: Could not run Python script
echo ============================================
echo.
echo Possible causes:
echo   1. Python not installed
echo   2. Missing dependencies (pymysql)
echo   3. Database not accessible
echo.
echo Solutions:
echo   1. Install Python from python.org
echo   2. Install dependencies: pip install pymysql
echo   3. Make sure XAMPP MySQL is running
echo.
echo Alternative: Use sample data generator
echo   Open browser: http://localhost/Proto1/pest_forecast_dashboard.php
echo   Click: Troubleshoot button
echo   Click: Generate Sample Forecast Data
echo.
pause




