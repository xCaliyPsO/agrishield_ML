# AgriShield Django Setup Guide

## Overview
Your ML pest detection and forecasting systems have been successfully converted to Django framework!

## What Was Converted

### 1. **Pest Detection API** (Flask → Django REST)
- `pest_detection_ml/api/pest_detection_api.py` → `pest_detection/views.py`
- Endpoints:
  - `GET /api/pest-detection/health/` - Health check
  - `POST /api/pest-detection/detect/` - Detect pests in images

### 2. **Pest Forecasting API** (PHP → Django REST)
- `pest_forecasting_system/api/pest_forecast_api.php` → `forecasting/views.py`
- Endpoints:
  - `GET /api/forecast/current/` - Get current forecast
  - `GET /api/forecast/history/` - Get forecast history
  - `GET|POST /api/forecast/generate/` - Generate new forecast
  - `GET /api/forecast/risk-assessment/` - Get risk assessment
  - `GET /api/forecast/recommendations/` - Get recommendations

### 3. **Dashboard** (PHP → Django Templates)
- `pest_forecasting_system/dashboard/` → `dashboard/templates/`
- URLs:
  - `/` - Home/Dashboard
  - `/forecast/` - Weekly forecast dashboard
  - `/infestation-levels/` - Pest infestation levels

### 4. **Management Commands**
- `python manage.py generate_pest_forecast` - Generate pest forecasts
- `python manage.py update_weather` - Update weather data

## Installation Steps

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Configure Database
The system uses MySQL database `asdb` (as configured in your existing PHP system).

Edit `agrischield_django/settings.py` if needed:
```python
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.mysql',
        'NAME': 'asdb',
        'USER': 'root',
        'PASSWORD': '',
        'HOST': 'localhost',
        'PORT': '3306',
    }
}
```

### 3. Run Migrations
```bash
python manage.py makemigrations
python manage.py migrate
```

### 4. Create Superuser (Optional)
```bash
python manage.py createsuperuser
```

### 5. Collect Static Files
```bash
python manage.py collectstatic --noinput
```

## Running the Application

### Development Server
```bash
python manage.py runserver 0.0.0.0:8000
```

Access the application at:
- Dashboard: http://localhost:8000/
- Admin Panel: http://localhost:8000/admin/
- API Root: http://localhost:8000/api/

### Production Server (using Gunicorn)
```bash
gunicorn agrischield_django.wsgi:application --bind 0.0.0.0:8000
```

## Testing the APIs

### Test Pest Detection API
```bash
curl -X POST http://localhost:8000/api/pest-detection/detect/ \
  -F "image=@path/to/image.jpg"
```

### Test Forecast API
```bash
# Get current forecast
curl http://localhost:8000/api/forecast/current/?days=7

# Generate new forecast
curl http://localhost:8000/api/forecast/generate/
```

## Management Commands

### Generate Pest Forecast
```bash
python manage.py generate_pest_forecast --days 7
```

### Update Weather Data
```bash
python manage.py update_weather
```

## Project Structure

```
C:\xampp2\ML\
├── agrischield_django/          # Django project settings
│   ├── settings.py
│   ├── urls.py
│   └── wsgi.py
├── pest_detection/              # Pest detection app
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   └── admin.py
├── forecasting/                 # Forecasting app
│   ├── models.py
│   ├── views.py
│   ├── urls.py
│   ├── admin.py
│   └── management/
│       └── commands/
│           ├── generate_pest_forecast.py
│           └── update_weather.py
├── dashboard/                   # Dashboard app
│   ├── views.py
│   ├── urls.py
│   └── templates/
│       └── dashboard/
├── pest_detection_ml/           # Original ML models (preserved)
│   └── models/
│       └── best.pt
├── pest_forecasting_system/     # Original forecasting engines (preserved)
│   ├── engines/
│   └── weather/
├── manage.py
└── requirements.txt
```

## Key Features

### ✅ Unified Django Framework
- All Python code in one framework
- No more mixing PHP and Flask

### ✅ Django REST Framework
- Modern RESTful APIs
- Built-in API browsing interface
- CORS support for mobile apps

### ✅ Django ORM
- Database models for all tables
- Easy querying and relationships
- Admin interface for data management

### ✅ Django Templates
- Modern, responsive dashboard
- Bootstrap 5 styling
- Mobile-friendly design

### ✅ Management Commands
- Easy scheduling with cron
- Integrated forecasting engines
- Weather data updates

### ✅ Django Admin
- Manage forecasts, weather, detections
- User-friendly interface
- Built-in authentication

## Migration Notes

### From Flask API
- All endpoints remain compatible
- Same request/response format
- Better error handling

### From PHP API
- All endpoints converted to Python
- Same functionality
- Better performance

### From PHP Dashboard
- All features preserved
- Modern responsive design
- Same database integration

## Next Steps

1. **Run the development server** and test all features
2. **Update any mobile apps** to use new API endpoints (if needed)
3. **Set up scheduled tasks** for weather updates and forecasting
4. **Configure production settings** (SECRET_KEY, DEBUG=False, etc.)
5. **Set up HTTPS** with a reverse proxy (nginx/apache)

## Troubleshooting

### Issue: Model not found
**Solution**: Make sure the YOLO model exists at `pest_detection_ml/models/best.pt`

### Issue: Database connection error
**Solution**: Verify MySQL is running and credentials are correct

### Issue: Import errors in management commands
**Solution**: Ensure `pest_forecasting_system` directory exists with original Python scripts

## Support

For issues or questions, refer to:
- Django Documentation: https://docs.djangoproject.com/
- Django REST Framework: https://www.django-rest-framework.org/
- Your original documentation in `pest_detection_ml/docs/` and `pest_forecasting_system/docs/`

