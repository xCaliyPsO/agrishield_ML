@echo off
REM Update Weather Data using Django Management Command

echo ========================================
echo  Updating Weather Data
echo ========================================
echo.

python manage.py update_weather

echo.
echo ========================================
echo  Weather Update Complete!
echo ========================================
echo.

pause

