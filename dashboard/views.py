"""
Dashboard Views - Converted from PHP to Django
"""
from datetime import datetime, timedelta
from django.shortcuts import render
from django.utils import timezone
from django.db.models import Avg, Count, Sum, Q
from forecasting.models import PestForecast, WeatherCurrent, WeatherForecast


def pest_forecast_dashboard(request):
    """
    Main pest forecast dashboard showing weekly forecasts
    """
    # Get current forecasts (7 days)
    today = timezone.now().date()
    end_date = today + timedelta(days=7)
    
    forecasts = PestForecast.objects.filter(
        forecast_date__gte=today,
        forecast_date__lte=end_date
    ).order_by('forecast_date', '-risk_score')
    
    # Group forecasts by date
    forecasts_by_date = {}
    for forecast in forecasts:
        date_str = forecast.forecast_date.strftime('%Y-%m-%d')
        if date_str not in forecasts_by_date:
            forecasts_by_date[date_str] = []
        forecasts_by_date[date_str].append(forecast)
    
    # Calculate week date range
    week_start = today.strftime('%b %d, %Y')
    week_end = (today + timedelta(days=7)).strftime('%b %d, %Y')
    week_range = f"{week_start} - {week_end}"
    
    # Get today's forecasts
    today_forecasts = PestForecast.objects.filter(
        forecast_date=today
    ).order_by('-risk_score')
    
    # Get current weather
    weather = WeatherCurrent.objects.order_by('-timestamp').first()
    
    # Calculate weekly statistics
    high_risk_days = 0
    medium_risk_days = 0
    low_risk_days = 0
    
    for date_str, day_forecasts in forecasts_by_date.items():
        risk_scores = [float(f.risk_score) for f in day_forecasts]
        if risk_scores:
            avg_risk = sum(risk_scores) / len(risk_scores)
            if avg_risk >= 0.7:
                high_risk_days += 1
            elif avg_risk >= 0.4:
                medium_risk_days += 1
            else:
                low_risk_days += 1
    
    total_days = len(forecasts_by_date)
    overall_week_risk = 'medium'
    if high_risk_days >= 4:
        overall_week_risk = 'high'
    elif high_risk_days <= 1 and medium_risk_days <= 2:
        overall_week_risk = 'low'
    
    context = {
        'forecasts_by_date': forecasts_by_date,
        'week_range': week_range,
        'today_forecasts': today_forecasts,
        'weather': weather,
        'high_risk_days': high_risk_days,
        'medium_risk_days': medium_risk_days,
        'low_risk_days': low_risk_days,
        'overall_week_risk': overall_week_risk,
        'total_days': total_days,
    }
    
    return render(request, 'dashboard/pest_forecast_dashboard.html', context)


def pest_infestation_levels(request):
    """
    Display pest infestation levels and history
    """
    # Get recent forecasts
    forecasts = PestForecast.objects.order_by('-forecast_date', '-risk_score')[:50]
    
    # Calculate infestation statistics
    pest_stats = PestForecast.objects.values('pest_type').annotate(
        avg_risk=Avg('risk_score'),
        high_count=Count('id', filter=Q(risk_level='high')),
        medium_count=Count('id', filter=Q(risk_level='medium')),
        low_count=Count('id', filter=Q(risk_level='low'))
    )
    
    context = {
        'forecasts': forecasts,
        'pest_stats': pest_stats,
    }
    
    return render(request, 'dashboard/pest_infestation_levels.html', context)


def home(request):
    """
    Home page / dashboard landing
    """
    return pest_forecast_dashboard(request)
