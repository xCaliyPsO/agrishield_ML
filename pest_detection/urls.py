"""
URL Configuration for Pest Detection API
"""
from django.urls import path
from . import views

app_name = 'pest_detection'

urlpatterns = [
    path('health/', views.health_check, name='health'),
    path('detect/', views.detect_pests, name='detect'),
]

