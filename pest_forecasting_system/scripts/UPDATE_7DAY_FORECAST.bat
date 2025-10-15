@echo off
cls
echo ================================================
echo    AgriShield 7-Day Pest Forecast Generator
echo ================================================
echo.
echo Fetching 7-day weather forecast...
echo Generating pest predictions for next week...
echo.

python generate_7day_forecast.py

echo.
echo ================================================
echo 7-Day Forecast Complete!
echo.
echo View dashboard at:
echo http://localhost/Proto1/pest_forecast_dashboard.php
echo ================================================
echo.
pause



