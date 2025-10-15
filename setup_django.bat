@echo off
REM Setup Django Application

echo ========================================
echo  AgriShield Django Setup
echo ========================================
echo.

echo [1/5] Installing dependencies...
pip install -r requirements.txt
echo.

echo [2/5] Making migrations...
python manage.py makemigrations
echo.

echo [3/5] Running migrations...
python manage.py migrate
echo.

echo [4/5] Collecting static files...
python manage.py collectstatic --noinput
echo.

echo [5/5] Setup complete!
echo.
echo ========================================
echo  Setup Successful!
echo ========================================
echo.
echo Next steps:
echo 1. Create a superuser: python manage.py createsuperuser
echo 2. Run the server: run_django_server.bat
echo.

pause

