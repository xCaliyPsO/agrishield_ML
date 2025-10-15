"""
Admin interface for forecasting models
"""
from django.contrib import admin
from .models import PestForecast, WeatherCurrent, WeatherForecast, ImagesInbox


@admin.register(PestForecast)
class PestForecastAdmin(admin.ModelAdmin):
    list_display = ['forecast_date', 'pest_type', 'risk_level', 'risk_score', 'confidence', 'created_at']
    list_filter = ['risk_level', 'pest_type', 'forecast_date']
    search_fields = ['pest_type']
    date_hierarchy = 'forecast_date'
    ordering = ['-forecast_date', '-risk_score']


@admin.register(WeatherCurrent)
class WeatherCurrentAdmin(admin.ModelAdmin):
    list_display = ['timestamp', 'temperature', 'humidity', 'wind_speed', 'rainfall_1h', 'weather_description']
    list_filter = ['timestamp']
    date_hierarchy = 'timestamp'
    ordering = ['-timestamp']


@admin.register(WeatherForecast)
class WeatherForecastAdmin(admin.ModelAdmin):
    list_display = ['forecast_for', 'temperature', 'humidity', 'wind_speed', 'rainfall_3h', 'weather_description']
    list_filter = ['forecast_for']
    date_hierarchy = 'forecast_for'
    ordering = ['forecast_for']


@admin.register(ImagesInbox)
class ImagesInboxAdmin(admin.ModelAdmin):
    list_display = ['id', 'device_id', 'parcel_ref', 'processed', 'created_at']
    list_filter = ['processed', 'device_id']
    search_fields = ['device_id', 'parcel_ref']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
