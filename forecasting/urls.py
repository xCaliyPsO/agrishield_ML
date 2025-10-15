"""
URL Configuration for Pest Forecasting API
"""
from django.urls import path
from . import views

app_name = 'forecasting'

urlpatterns = [
    path('current/', views.get_current_forecast, name='current_forecast'),
    path('history/', views.get_forecast_history, name='forecast_history'),
    path('generate/', views.generate_forecast, name='generate_forecast'),
    path('risk-assessment/', views.get_risk_assessment, name='risk_assessment'),
    path('recommendations/', views.get_recommendations, name='recommendations'),
]

