"""
URL Configuration for Dashboard
"""
from django.urls import path
from . import views

app_name = 'dashboard'

urlpatterns = [
    path('', views.home, name='home'),
    path('forecast/', views.pest_forecast_dashboard, name='forecast_dashboard'),
    path('infestation-levels/', views.pest_infestation_levels, name='infestation_levels'),
]

