@echo off
cls
echo ================================================
echo    AgriShield Weather Updater
echo    (Enhanced with Detection Data)
echo ================================================
echo.
echo Fetching latest weather data...
echo Analyzing pest detection history...
echo.

python update_weather_with_detections.py

echo.
echo ================================================
echo Update Complete!
echo.
echo View dashboard at:
echo http://localhost/Proto1/pest_forecast_dashboard.php
echo ================================================
echo.
pause


