@echo off
REM Generate Pest Forecast using Django Management Command

echo ========================================
echo  Generating Pest Forecast
echo ========================================
echo.

python manage.py generate_pest_forecast --days 7

echo.
echo ========================================
echo  Forecast Generation Complete!
echo ========================================
echo.

pause

