#!/usr/bin/env python3
"""
Simple Weather Updater - No dependencies needed
Updates weather data immediately
"""

import pymysql
import requests
from datetime import datetime

def update_weather():
    """Fetch and save weather data"""
    print("🌤️ AgriShield Weather Updater")
    print("=" * 40)
    
    # WeatherAPI.com Configuration
    api_key = "76f91b260dc84341a1733851250710"
    base_url = "http://api.weatherapi.com/v1"
    lat = 10.5379
    lon = 122.8386
    
    try:
        # Fetch weather
        print(f"📡 Fetching weather for Bago City...")
        url = f"{base_url}/current.json"
        params = {'key': api_key, 'q': f"{lat},{lon}", 'aqi': 'no'}
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        
        data = response.json()
        current = data['current']
        location = data['location']
        
        print(f"✅ Weather fetched: {current['temp_c']}°C, {current['humidity']}% humidity")
        
        # Save to database
        print(f"💾 Saving to database...")
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            database='asdb',
            charset='utf8mb4'
        )
        
        cursor = conn.cursor()
        
        # Clear old data
        cursor.execute("DELETE FROM weather_current")
        
        # Insert new data
        query = """
            INSERT INTO weather_current 
            (timestamp, location_lat, location_lon, temperature, temperature_min, 
             temperature_max, humidity, pressure, wind_speed, wind_direction, 
             rainfall_1h, cloudiness, visibility, weather_description, weather_main,
             location_name, last_updated)
            VALUES (NOW(), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        cursor.execute(query, (
            lat, lon,
            current['temp_c'],
            current['temp_c'] - 2,
            current['temp_c'] + 2,
            current['humidity'],
            current['pressure_mb'],
            current['wind_kph'] / 3.6,
            current['wind_degree'],
            current.get('precip_mm', 0),
            current['cloud'],
            current['vis_km'],
            current['condition']['text'],
            'Current',
            location['name'],
            current['last_updated']
        ))
        
        conn.commit()
        print(f"✅ Weather saved to database!")
        
        # Update pest forecast
        print(f"🐛 Updating pest forecast...")
        
        cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
        
        # Calculate risks
        temp = current['temp_c']
        humidity = current['humidity']
        
        pests = {
            'rice_bug': calculate_risk(temp, humidity, 'rice_bug'),
            'green_leaf_hopper': calculate_risk(temp, humidity, 'green_leaf_hopper'),
            'black_bug': calculate_risk(temp, humidity, 'black_bug'),
            'brown_plant_hopper': calculate_risk(temp, humidity, 'brown_plant_hopper')
        }
        
        for pest_type, risk in pests.items():
            cursor.execute("""
                INSERT INTO pest_forecasts 
                (forecast_date, pest_type, risk_level, risk_score, weather_temperature, weather_humidity)
                VALUES (CURDATE(), %s, %s, %s, %s, %s)
            """, (pest_type, risk['level'], risk['score'], temp, humidity))
        
        conn.commit()
        conn.close()
        
        print(f"✅ Pest forecast updated!")
        print()
        print("=" * 40)
        print("📊 Current Weather:")
        print(f"   🌡️ Temperature: {current['temp_c']}°C")
        print(f"   💧 Humidity: {current['humidity']}%")
        print(f"   🌧️ Rainfall: {current.get('precip_mm', 0)}mm")
        print(f"   ☁️ Weather: {current['condition']['text']}")
        print()
        print("🐛 Pest Risks:")
        for pest, risk in pests.items():
            emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}[risk['level']]
            print(f"   {emoji} {pest}: {risk['level'].upper()} ({risk['score']})")
        print()
        print("✅ Update complete!")
        print(f"🔗 View at: http://localhost/Proto1/pest_forecast_dashboard.php")
        
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()

def calculate_risk(temp, humidity, pest_type):
    """Calculate risk for a pest type"""
    risk_score = 0.3
    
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
    
    if risk_score >= 0.7:
        level = 'high'
    elif risk_score >= 0.4:
        level = 'medium'
    else:
        level = 'low'
    
    return {'level': level, 'score': round(risk_score, 2)}

if __name__ == "__main__":
    update_weather()




