"""
Models for pest forecasting system
"""
from django.db import models
from django.utils import timezone


class WeatherCurrent(models.Model):
    """Current weather data"""
    temperature = models.DecimalField(max_digits=5, decimal_places=2)
    humidity = models.DecimalField(max_digits=5, decimal_places=2)
    wind_speed = models.DecimalField(max_digits=5, decimal_places=2)
    rainfall_1h = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pressure = models.DecimalField(max_digits=7, decimal_places=2)
    cloudiness = models.DecimalField(max_digits=5, decimal_places=2)
    weather_description = models.CharField(max_length=255)
    timestamp = models.DateTimeField(default=timezone.now, db_index=True)
    
    class Meta:
        db_table = 'weather_current'
        ordering = ['-timestamp']
        
    def __str__(self):
        return f"Weather at {self.timestamp}: {self.temperature}°C"


class WeatherForecast(models.Model):
    """Weather forecast data for future predictions"""
    temperature = models.DecimalField(max_digits=5, decimal_places=2)
    humidity = models.DecimalField(max_digits=5, decimal_places=2)
    wind_speed = models.DecimalField(max_digits=5, decimal_places=2)
    rainfall_3h = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    pressure = models.DecimalField(max_digits=7, decimal_places=2)
    cloudiness = models.DecimalField(max_digits=5, decimal_places=2)
    weather_description = models.CharField(max_length=255)
    timestamp = models.DateTimeField(db_index=True)
    forecast_for = models.DateTimeField(db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'weather_forecast'
        ordering = ['forecast_for']
        
    def __str__(self):
        return f"Forecast for {self.forecast_for}: {self.temperature}°C"


class PestForecast(models.Model):
    """Pest risk forecasts"""
    RISK_LEVELS = [
        ('low', 'Low'),
        ('medium', 'Medium'),
        ('high', 'High'),
    ]
    
    PEST_TYPES = [
        ('rice_bug', 'Rice Bug'),
        ('green_leaf_hopper', 'Green Leaf Hopper'),
        ('black_bug', 'Black Bug'),
        ('brown_plant_hopper', 'Brown Plant Hopper'),
    ]
    
    forecast_date = models.DateField(db_index=True)
    pest_type = models.CharField(max_length=50, choices=PEST_TYPES, db_index=True)
    risk_level = models.CharField(max_length=10, choices=RISK_LEVELS)
    risk_score = models.DecimalField(max_digits=3, decimal_places=2)
    confidence = models.DecimalField(max_digits=3, decimal_places=2, default=0.80)
    weather_temperature = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    weather_humidity = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    weather_rainfall = models.DecimalField(max_digits=5, decimal_places=2, null=True)
    recommendations = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'pest_forecasts'
        ordering = ['forecast_date', '-risk_score']
        indexes = [
            models.Index(fields=['forecast_date', 'pest_type']),
        ]
        
    def __str__(self):
        return f"{self.pest_type} - {self.forecast_date}: {self.risk_level}"


class ImagesInbox(models.Model):
    """Images uploaded for pest detection"""
    image_path = models.CharField(max_length=500)
    device_id = models.CharField(max_length=100, null=True, blank=True)
    parcel_ref = models.CharField(max_length=100, null=True, blank=True)
    classification_json = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    processed = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'images_inbox'
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Image {self.id} - {self.created_at}"
