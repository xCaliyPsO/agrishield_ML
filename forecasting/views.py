"""
Pest Forecasting API Views - Converted from PHP to Django
"""
import json
import subprocess
from datetime import datetime, timedelta
from django.db.models import Avg, Count, Sum, Max, Min
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from .models import PestForecast, WeatherCurrent, WeatherForecast, ImagesInbox


@api_view(['GET'])
def get_current_forecast(request):
    """
    Get current pest forecast for the next N days
    """
    try:
        days = int(request.GET.get('days', 7))
        today = timezone.now().date()
        end_date = today + timedelta(days=days)
        
        # Get forecast data
        forecasts = PestForecast.objects.filter(
            forecast_date__gte=today,
            forecast_date__lte=end_date
        ).order_by('forecast_date', 'pest_type')
        
        # Group by date
        forecast_data = {}
        for forecast in forecasts:
            date_str = forecast.forecast_date.strftime('%Y-%m-%d')
            
            if date_str not in forecast_data:
                forecast_data[date_str] = {
                    'date': date_str,
                    'weather': {
                        'temperature': float(forecast.weather_temperature) if forecast.weather_temperature else None,
                        'humidity': float(forecast.weather_humidity) if forecast.weather_humidity else None,
                        'rainfall': float(forecast.weather_rainfall) if forecast.weather_rainfall else None,
                    },
                    'pest_risks': {},
                    'recommendations': json.loads(forecast.recommendations) if forecast.recommendations else []
                }
            
            forecast_data[date_str]['pest_risks'][forecast.pest_type] = {
                'risk_level': forecast.risk_level,
                'risk_score': float(forecast.risk_score),
                'confidence': float(forecast.confidence)
            }
        
        # Calculate overall risk for each day
        for date_str, day_data in forecast_data.items():
            risk_scores = [pest['risk_score'] for pest in day_data['pest_risks'].values()]
            if risk_scores:
                overall_score = sum(risk_scores) / len(risk_scores)
            else:
                overall_score = 0.5
            
            if overall_score >= 0.7:
                overall_level = 'high'
            elif overall_score >= 0.4:
                overall_level = 'medium'
            else:
                overall_level = 'low'
            
            day_data['overall_risk'] = {
                'level': overall_level,
                'score': round(overall_score, 2)
            }
        
        return Response({
            'status': 'success',
            'forecast_days': days,
            'generated_at': timezone.now().isoformat(),
            'daily_forecasts': list(forecast_data.values())
        })
        
    except Exception as e:
        return Response(
            {'error': f'Failed to get pest forecast: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_forecast_history(request):
    """
    Get historical forecast data
    """
    try:
        days = int(request.GET.get('days', 30))
        start_date = timezone.now() - timedelta(days=days)
        
        # Get historical forecasts
        forecasts = PestForecast.objects.filter(
            created_at__gte=start_date
        ).values(
            'created_at__date', 'pest_type'
        ).annotate(
            forecast_count=Count('id'),
            avg_risk_score=Avg('risk_score')
        ).order_by('-created_at__date')
        
        # Group by date
        history = {}
        for forecast in forecasts:
            date = forecast['created_at__date'].strftime('%Y-%m-%d')
            
            if date not in history:
                history[date] = {
                    'date': date,
                    'pests': {}
                }
            
            history[date]['pests'][forecast['pest_type']] = {
                'forecast_count': forecast['forecast_count'],
                'avg_risk_score': round(float(forecast['avg_risk_score']), 2)
            }
        
        return Response({
            'status': 'success',
            'history_days': days,
            'forecast_history': list(history.values())
        })
        
    except Exception as e:
        return Response(
            {'error': f'Failed to get forecast history: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET', 'POST'])
def generate_forecast(request):
    """
    Generate new pest forecast using Python engine
    """
    try:
        # Run forecasting engine
        import sys
        from pathlib import Path
        
        engine_path = Path(__file__).parent.parent / 'pest_forecasting_system' / 'engines' / 'pest_forecasting_engine.py'
        
        if not engine_path.exists():
            # Try alternative path
            engine_path = Path(__file__).parent.parent.parent / 'pest_forecasting_system' / 'engines' / 'pest_forecasting_engine.py'
        
        if engine_path.exists():
            result = subprocess.run(
                [sys.executable, str(engine_path)],
                capture_output=True,
                text=True,
                timeout=60
            )
            
            if result.returncode == 0:
                return Response({
                    'status': 'success',
                    'message': 'New forecast generated successfully',
                    'output': result.stdout
                })
            else:
                return Response({
                    'status': 'error',
                    'message': 'Forecast generation failed',
                    'output': result.stderr
                }, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        else:
            return Response({
                'status': 'error',
                'message': 'Forecasting engine script not found'
            }, status=status.HTTP_404_NOT_FOUND)
        
    except Exception as e:
        return Response(
            {'error': f'Failed to generate forecast: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_risk_assessment(request):
    """
    Get current risk assessment based on weather and recent detections
    """
    try:
        # Get current weather
        weather = WeatherCurrent.objects.order_by('-timestamp').first()
        
        if not weather:
            return Response(
                {'error': 'No current weather data available'},
                status=status.HTTP_404_NOT_FOUND
            )
        
        # Get recent pest detections
        recent_detections = ImagesInbox.objects.filter(
            created_at__gte=timezone.now() - timedelta(days=7),
            classification_json__isnull=False
        ).exclude(classification_json='').order_by('-created_at')[:10]
        
        detection_data = []
        for detection in recent_detections:
            try:
                classification = json.loads(detection.classification_json)
                if 'pest_counts' in classification:
                    detection_data.append({
                        'date': detection.created_at.isoformat(),
                        'pest_counts': classification['pest_counts']
                    })
            except json.JSONDecodeError:
                continue
        
        # Calculate risk assessment
        risk_assessment = calculate_risk_assessment(weather, detection_data)
        
        return Response({
            'status': 'success',
            'assessment_date': timezone.now().isoformat(),
            'current_weather': {
                'temperature': float(weather.temperature),
                'humidity': float(weather.humidity),
                'wind_speed': float(weather.wind_speed),
                'rainfall_1h': float(weather.rainfall_1h),
                'pressure': float(weather.pressure),
                'cloudiness': float(weather.cloudiness),
                'weather_description': weather.weather_description
            },
            'recent_detections': detection_data,
            'risk_assessment': risk_assessment
        })
        
    except Exception as e:
        return Response(
            {'error': f'Failed to get risk assessment: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


@api_view(['GET'])
def get_recommendations(request):
    """
    Get active recommendations for today's high/medium risk pests
    """
    try:
        today = timezone.now().date()
        
        # Get today's forecasts with medium or high risk
        forecasts = PestForecast.objects.filter(
            forecast_date=today,
            risk_level__in=['medium', 'high']
        ).order_by('-risk_score')
        
        recommendations = []
        for forecast in forecasts:
            pest_recommendations = json.loads(forecast.recommendations) if forecast.recommendations else []
            recommendations.append({
                'pest_type': forecast.pest_type,
                'risk_level': forecast.risk_level,
                'recommendations': pest_recommendations
            })
        
        return Response({
            'status': 'success',
            'date': today.strftime('%Y-%m-%d'),
            'active_recommendations': recommendations
        })
        
    except Exception as e:
        return Response(
            {'error': f'Failed to get recommendations: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )


def calculate_risk_assessment(weather, recent_detections):
    """
    Calculate risk assessment based on weather and detection data
    """
    pest_types = ['rice_bug', 'green_leaf_hopper', 'black_bug', 'brown_plant_hopper']
    
    assessment = {
        'overall_risk': 'low',
        'risk_factors': [],
        'pest_risks': {}
    }
    
    # Weather-based risk factors
    temp = float(weather.temperature)
    humidity = float(weather.humidity)
    rainfall = float(weather.rainfall_1h)
    
    risk_score = 0
    
    if 28 <= temp <= 35:
        risk_score += 0.3
        assessment['risk_factors'].append('Optimal temperature for pest activity')
    
    if humidity >= 75:
        risk_score += 0.3
        assessment['risk_factors'].append('High humidity favorable for pest reproduction')
    
    if rainfall > 5:
        risk_score += 0.2
        assessment['risk_factors'].append('Rainfall may increase pest activity')
    
    # Recent detection analysis
    if recent_detections:
        total_recent_pests = 0
        for detection in recent_detections:
            if 'pest_counts' in detection:
                total_recent_pests += sum(detection['pest_counts'].values())
        
        if total_recent_pests > 10:
            risk_score += 0.4
            assessment['risk_factors'].append('High pest activity detected recently')
        elif total_recent_pests > 5:
            risk_score += 0.2
            assessment['risk_factors'].append('Moderate pest activity detected recently')
    
    # Determine overall risk
    if risk_score >= 0.7:
        assessment['overall_risk'] = 'high'
    elif risk_score >= 0.4:
        assessment['overall_risk'] = 'medium'
    
    assessment['risk_score'] = round(risk_score, 2)
    
    # Individual pest risks
    for pest_type in pest_types:
        assessment['pest_risks'][pest_type] = calculate_pest_risk(
            pest_type, weather, recent_detections
        )
    
    return assessment


def calculate_pest_risk(pest_type, weather, recent_detections):
    """
    Calculate risk for a specific pest type
    """
    risk_score = 0.3  # Base risk
    
    temp = float(weather.temperature)
    humidity = float(weather.humidity)
    
    # Pest-specific risk calculations
    if pest_type == 'rice_bug':
        if 28 <= temp <= 32 and humidity >= 70:
            risk_score = 0.8
    elif pest_type == 'green_leaf_hopper':
        if 25 <= temp <= 30 and humidity >= 75:
            risk_score = 0.7
    elif pest_type == 'black_bug':
        if 25 <= temp <= 33 and humidity >= 80:
            risk_score = 0.9
    elif pest_type == 'brown_plant_hopper':
        if 24 <= temp <= 32 and humidity >= 75:
            risk_score = 0.6
    
    # Check recent detections
    if recent_detections:
        for detection in recent_detections:
            if 'pest_counts' in detection and pest_type in detection['pest_counts']:
                if detection['pest_counts'][pest_type] > 0:
                    risk_score += 0.2
    
    risk_score = min(1.0, risk_score)
    
    if risk_score >= 0.7:
        risk_level = 'high'
    elif risk_score >= 0.4:
        risk_level = 'medium'
    else:
        risk_level = 'low'
    
    return {
        'risk_level': risk_level,
        'risk_score': round(risk_score, 2),
        'confidence': 0.8
    }
