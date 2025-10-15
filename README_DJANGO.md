# 🌾 AgriShield - Django ML Pest Management System

## 🎉 Successfully Converted to Django!

Your complete ML pest detection and forecasting system has been converted to Django framework, providing a unified, modern, and scalable application.

## 📋 What's New

### ✅ **Before** vs **After**

| Component | Before | After |
|-----------|--------|-------|
| Detection API | Flask | Django REST Framework |
| Forecast API | PHP | Django REST Framework |
| Dashboard | PHP | Django Templates |
| Database | Direct SQL | Django ORM |
| Management | Batch scripts | Django Commands |

## 🚀 Quick Start

### 1. **Install Dependencies**
```bash
pip install -r requirements.txt
```

### 2. **Setup Database**
```bash
# Run this once
setup_django.bat

# Or manually:
python manage.py makemigrations
python manage.py migrate
python manage.py collectstatic --noinput
```

### 3. **Create Admin User** (Optional)
```bash
python manage.py createsuperuser
```

### 4. **Start the Server**
```bash
# Easy way:
run_django_server.bat

# Or manually:
python manage.py runserver 0.0.0.0:8000
```

### 5. **Access the Application**
- **Dashboard**: http://localhost:8000/
- **Admin Panel**: http://localhost:8000/admin/
- **API Docs**: http://localhost:8000/api/

## 🔌 API Endpoints

### Pest Detection API
```
GET  /api/pest-detection/health/
POST /api/pest-detection/detect/
```

**Example: Detect Pests**
```bash
curl -X POST http://localhost:8000/api/pest-detection/detect/ \
  -F "image=@rice_field.jpg"
```

### Pest Forecasting API
```
GET  /api/forecast/current/?days=7
GET  /api/forecast/history/?days=30
GET  /api/forecast/generate/
POST /api/forecast/generate/
GET  /api/forecast/risk-assessment/
GET  /api/forecast/recommendations/
```

**Example: Get Current Forecast**
```bash
curl http://localhost:8000/api/forecast/current/?days=7
```

## 🎯 Management Commands

### Generate Pest Forecast
```bash
# Easy way:
generate_forecast.bat

# Or manually:
python manage.py generate_pest_forecast --days 7
```

### Update Weather Data
```bash
# Easy way:
update_weather.bat

# Or manually:
python manage.py update_weather
```

## 📁 Project Structure

```
C:\xampp2\ML\
│
├── agrischield_django/          # Main Django project
│   ├── settings.py              # Configuration
│   ├── urls.py                  # URL routing
│   └── wsgi.py                  # WSGI application
│
├── pest_detection/              # Pest Detection App
│   ├── models.py                # Database models
│   ├── views.py                 # API views (Flask → Django)
│   ├── urls.py                  # URL patterns
│   └── admin.py                 # Admin interface
│
├── forecasting/                 # Forecasting App
│   ├── models.py                # Weather & forecast models
│   ├── views.py                 # API views (PHP → Django)
│   ├── urls.py                  # URL patterns
│   ├── admin.py                 # Admin interface
│   └── management/
│       └── commands/
│           ├── generate_pest_forecast.py
│           └── update_weather.py
│
├── dashboard/                   # Dashboard App
│   ├── views.py                 # Dashboard views (PHP → Django)
│   ├── urls.py                  # URL patterns
│   └── templates/
│       └── dashboard/
│           ├── base.html
│           └── pest_forecast_dashboard.html
│
├── pest_detection_ml/           # Original ML models (preserved)
│   └── models/
│       └── best.pt              # YOLO model
│
├── pest_forecasting_system/     # Original engines (preserved)
│   ├── engines/
│   │   └── pest_forecasting_engine.py
│   └── weather/
│       └── update_weather_now.py
│
├── manage.py                    # Django management script
├── requirements.txt             # Python dependencies
│
├── run_django_server.bat        # Start development server
├── setup_django.bat             # Initial setup
├── generate_forecast.bat        # Generate forecasts
├── update_weather.bat           # Update weather
│
├── test_django_api.py           # API testing script
├── DJANGO_SETUP.md              # Detailed setup guide
└── README_DJANGO.md             # This file
```

## 🔧 Configuration

### Database Settings
Edit `agrischield_django/settings.py`:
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

### ML Model Path
```python
ML_MODEL_PATH = BASE_DIR / 'pest_detection_ml' / 'models' / 'best.pt'
```

## 🧪 Testing

### Test the APIs
```bash
python test_django_api.py
```

### Test Individual Endpoints
```python
import requests

# Health check
response = requests.get('http://localhost:8000/api/pest-detection/health/')
print(response.json())

# Get forecast
response = requests.get('http://localhost:8000/api/forecast/current/?days=7')
print(response.json())
```

## 📊 Django Admin

Access the admin interface at http://localhost:8000/admin/

**Features:**
- View and manage pest forecasts
- View weather data (current & forecast)
- View pest detections
- Manage users and permissions
- View system logs

## 🎨 Dashboard Features

### Weekly Pest Forecast Dashboard
- Real-time weather conditions
- Today's pest risk levels
- 7-day forecast timeline
- Weekly risk summary
- Actionable recommendations

**Access**: http://localhost:8000/ or http://localhost:8000/forecast/

### Pest Infestation Levels
- Historical pest data
- Infestation statistics
- Trend analysis

**Access**: http://localhost:8000/infestation-levels/

## 🔐 Security Notes

### For Production:
1. Change `SECRET_KEY` in settings.py
2. Set `DEBUG = False`
3. Update `ALLOWED_HOSTS`
4. Use environment variables for sensitive data
5. Enable HTTPS
6. Use a production database (not SQLite)
7. Set up proper authentication

## 🌐 Production Deployment

### Using Gunicorn
```bash
pip install gunicorn
gunicorn agrischield_django.wsgi:application --bind 0.0.0.0:8000
```

### With Nginx (Recommended)
```nginx
server {
    listen 80;
    server_name your-domain.com;

    location / {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
    }

    location /static/ {
        alias /path/to/staticfiles/;
    }

    location /media/ {
        alias /path/to/media/;
    }
}
```

## 📅 Scheduled Tasks

### Setup Cron Jobs (Linux) or Task Scheduler (Windows)

**Update Weather Every Hour:**
```bash
# Cron: 0 * * * * cd /path/to/project && python manage.py update_weather
# Windows Task Scheduler: Run update_weather.bat every hour
```

**Generate Forecast Daily:**
```bash
# Cron: 0 6 * * * cd /path/to/project && python manage.py generate_pest_forecast
# Windows Task Scheduler: Run generate_forecast.bat daily at 6 AM
```

## 🐛 Troubleshooting

### Issue: ImportError for ultralytics
**Solution**: Install PyTorch first, then ultralytics
```bash
pip install torch torchvision
pip install ultralytics
```

### Issue: mysqlclient installation fails on Windows
**Solution**: Use PyMySQL instead
```python
# In settings.py, add at the top:
import pymysql
pymysql.install_as_MySQLdb()
```

### Issue: YOLO model not found
**Solution**: Ensure model exists at `pest_detection_ml/models/best.pt`

### Issue: Cannot connect to database
**Solution**: 
- Verify MySQL is running
- Check credentials in settings.py
- Ensure database 'asdb' exists

## 📚 Documentation

- **Django Setup Guide**: `DJANGO_SETUP.md`
- **Original Pest Detection Docs**: `pest_detection_ml/docs/`
- **Original Forecasting Docs**: `pest_forecasting_system/docs/`
- **Django Documentation**: https://docs.djangoproject.com/
- **Django REST Framework**: https://www.django-rest-framework.org/

## 🎯 Key Features

### ✅ Unified Framework
- All Python code in Django
- No more mixing Flask and PHP
- Consistent architecture

### ✅ Modern APIs
- RESTful design
- JSON responses
- CORS enabled for mobile apps
- Built-in API browser

### ✅ Database Management
- Django ORM for easy queries
- Automatic migrations
- Admin interface
- Model relationships

### ✅ Professional Dashboard
- Bootstrap 5 design
- Responsive and mobile-friendly
- Real-time data display
- Beautiful visualizations

### ✅ Easy Maintenance
- Management commands
- Built-in authentication
- Error logging
- Testing framework

## 🔄 Migration from Old System

### API Compatibility
All your existing API clients should work with minimal changes:

**Old Flask Endpoint:**
```
POST http://localhost:5001/detect
```

**New Django Endpoint:**
```
POST http://localhost:8000/api/pest-detection/detect/
```

**Old PHP Endpoint:**
```
GET http://localhost/api/pest_forecast_api.php?action=current
```

**New Django Endpoint:**
```
GET http://localhost:8000/api/forecast/current/
```

## 📞 Support

For questions or issues:
1. Check `DJANGO_SETUP.md` for detailed setup instructions
2. Review troubleshooting section above
3. Check Django documentation
4. Review your original system documentation

## 🎉 Congratulations!

Your ML pest management system is now powered by Django - a modern, scalable, and maintainable framework! Enjoy the benefits of:
- Unified Python codebase
- Professional admin interface
- RESTful APIs
- Beautiful dashboard
- Easy deployment
- Active community support

Happy coding! 🚀

