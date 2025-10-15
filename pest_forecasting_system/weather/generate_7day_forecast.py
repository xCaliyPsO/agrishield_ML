#!/usr/bin/env python3
"""
7-Day Pest Forecast Generator
Generates forecasts for next 7 days using weather forecast data
"""

import pymysql
import requests
from datetime import datetime, timedelta

def generate_7day_forecast():
    """Generate 7-day pest forecast"""
    print("🔮 Generating 7-Day Pest Forecast")
    print("=" * 50)
    
    # WeatherAPI.com configuration
    api_key = "76f91b260dc84341a1733851250710"
    base_url = "http://api.weatherapi.com/v1"
    lat = 10.5379
    lon = 122.8386
    
    try:
        # Get recent pest detections first
        print("🐛 Analyzing recent pest detections...")
        conn_temp = pymysql.connect(host='localhost', user='root', password='', database='asdb', charset='utf8mb4')
        cursor_temp = conn_temp.cursor(pymysql.cursors.DictCursor)
        
        cursor_temp.execute("""
            SELECT classification_json 
            FROM images_inbox 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 14 DAY)
            AND classification_json IS NOT NULL
            ORDER BY created_at DESC
        """)
        
        recent_detections = cursor_temp.fetchall()
        pest_detection_counts = {
            'rice_bug': 0, 'green_leaf_hopper': 0, 
            'black_bug': 0, 'brown_plant_hopper': 0
        }
        
        for detection in recent_detections:
            try:
                classification = json.loads(detection['classification_json'])
                if 'pest_counts' in classification:
                    for pest, count in classification['pest_counts'].items():
                        if pest in pest_detection_counts:
                            pest_detection_counts[pest] += count
            except:
                pass
        
        total_recent = sum(pest_detection_counts.values())
        print(f"✅ Analyzed {len(recent_detections)} images, found {total_recent} pests")
        for pest, count in pest_detection_counts.items():
            if count > 0:
                print(f"   - {pest}: {count}")
        
        conn_temp.close()
        
        # Fetch 7-day forecast from WeatherAPI.com
        print("\n📡 Fetching 7-day weather forecast...")
        url = f"{base_url}/forecast.json"
        params = {
            'key': api_key,
            'q': f"{lat},{lon}",
            'days': 7,  # 7-day forecast
            'aqi': 'no',
            'alerts': 'no'
        }
        
        response = requests.get(url, params=params, timeout=15)
        response.raise_for_status()
        
        data = response.json()
        forecast_days = data['forecast']['forecastday']
        
        print(f"✅ Fetched {len(forecast_days)} days of weather forecast")
        
        # Connect to database
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            database='asdb',
            charset='utf8mb4'
        )
        
        cursor = conn.cursor()
        
        # Clear old forecasts (keep only next 7 days)
        cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date >= CURDATE()")
        
        print("\n📅 Generating Pest Forecasts:\n")
        
        # Generate forecast for each day
        for day_data in forecast_days:
            date = day_data['date']
            day = day_data['day']
            
            # Extract weather data
            avg_temp = day['avgtemp_c']
            max_temp = day['maxtemp_c']
            min_temp = day['mintemp_c']
            avg_humidity = day['avghumidity']
            total_precip = day['totalprecip_mm']
            max_wind = day['maxwind_kph'] / 3.6  # Convert to m/s
            
            print(f"📆 {date}:")
            print(f"   🌡️ Temp: {min_temp}°C - {max_temp}°C (avg: {avg_temp}°C)")
            print(f"   💧 Humidity: {avg_humidity}%")
            print(f"   🌧️ Rain: {total_precip}mm")
            
            # Calculate pest risks for this day (enhanced with detection data)
            pests = {
                'rice_bug': calculate_pest_risk('rice_bug', avg_temp, avg_humidity, pest_detection_counts['rice_bug']),
                'green_leaf_hopper': calculate_pest_risk('green_leaf_hopper', avg_temp, avg_humidity, pest_detection_counts['green_leaf_hopper']),
                'black_bug': calculate_pest_risk('black_bug', avg_temp, avg_humidity, pest_detection_counts['black_bug']),
                'brown_plant_hopper': calculate_pest_risk('brown_plant_hopper', avg_temp, avg_humidity, pest_detection_counts['brown_plant_hopper'])
            }
            
            # Save to database
            for pest_type, risk in pests.items():
                cursor.execute("""
                    INSERT INTO pest_forecasts 
                    (forecast_date, pest_type, risk_level, risk_score, 
                     weather_temperature, weather_humidity, weather_rainfall)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                """, (date, pest_type, risk['level'], risk['score'], 
                      avg_temp, avg_humidity, total_precip))
            
            # Show summary
            high_risk = [p for p, r in pests.items() if r['level'] == 'high']
            if high_risk:
                print(f"   🔴 HIGH RISK: {', '.join(high_risk)}")
            else:
                print(f"   ✅ Low-Medium risk day")
            
            print()
        
        conn.commit()
        conn.close()
        
        print("=" * 50)
        print("✅ 7-Day Forecast Generated!")
        print(f"📊 Total forecasts: {len(forecast_days)} days x 4 pests = {len(forecast_days) * 4} records")
        print(f"🔗 View at: http://localhost/Proto1/pest_forecast_dashboard.php")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def calculate_pest_risk(pest_type, temp, humidity, recent_count=0):
    """Calculate pest risk for given conditions WITH detection data"""
    risk_score = 0.3  # Base risk
    
    # Pest-specific calculations
    if pest_type == 'rice_bug':
        if 28 <= temp <= 32 and humidity >= 70:
            risk_score = 0.85
        elif 25 <= temp <= 35 and humidity >= 60:
            risk_score = 0.6
    elif pest_type == 'green_leaf_hopper':
        if 25 <= temp <= 30 and humidity >= 75:
            risk_score = 0.75
        elif 22 <= temp <= 32 and humidity >= 65:
            risk_score = 0.55
    elif pest_type == 'black_bug':
        if 25 <= temp <= 33 and humidity >= 80:
            risk_score = 0.90
        elif 22 <= temp <= 35 and humidity >= 70:
            risk_score = 0.65
    elif pest_type == 'brown_plant_hopper':
        if 24 <= temp <= 32 and humidity >= 75:
            risk_score = 0.70
        elif 20 <= temp <= 34 and humidity >= 65:
            risk_score = 0.50
    
    # ENHANCED: Add detection history boost
    if recent_count > 0:
        detection_boost = min(0.15, recent_count * 0.03)  # Up to +0.15
        risk_score += detection_boost
    
    # Cap at 1.0
    risk_score = min(1.0, risk_score)
    
    # Determine level
    if risk_score >= 0.7:
        level = 'high'
    elif risk_score >= 0.4:
        level = 'medium'
    else:
        level = 'low'
    
    return {'level': level, 'score': round(risk_score, 2)}

if __name__ == "__main__":
    generate_7day_forecast()

