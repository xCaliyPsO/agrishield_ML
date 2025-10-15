@echo off
REM Start Django Development Server

echo ========================================
echo  AgriShield Django Development Server
echo ========================================
echo.
echo Starting server at http://localhost:8000/
echo Press Ctrl+C to stop the server
echo.

python manage.py runserver 0.0.0.0:8000

pause

