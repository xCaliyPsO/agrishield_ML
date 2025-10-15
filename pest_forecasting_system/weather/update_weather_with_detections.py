#!/usr/bin/env python3
"""
Enhanced Weather Updater with Real-Time Detection Data
NOW uses both weather AND your 223 pest detection records!
"""

import pymysql
import requests
import json
from datetime import datetime, timedelta

def update_with_detections():
    """Update forecast using weather + detection history"""
    print("🌤️ AgriShield Enhanced Forecast (Weather + Detections)")
    print("=" * 60)
    
    # Fetch current weather
    api_key = "76f91b260dc84341a1733851250710"
    base_url = "http://api.weatherapi.com/v1"
    lat, lon = 10.5379, 122.8386
    
    print("📡 Fetching weather...")
    response = requests.get(f"{base_url}/current.json", 
                          params={'key': api_key, 'q': f"{lat},{lon}", 'aqi': 'no'}, 
                          timeout=10)
    weather_data = response.json()['current']
    
    temp = weather_data['temp_c']
    humidity = weather_data['humidity']
    
    print(f"✅ Weather: {temp}°C, {humidity}% humidity")
    
    # Get recent pest detections
    print("🐛 Analyzing recent pest detections...")
    
    conn = pymysql.connect(host='localhost', user='root', password='', 
                          database='asdb', charset='utf8mb4')
    cursor = conn.cursor(pymysql.cursors.DictCursor)
    
    # Get detections from last 7 days
    cursor.execute("""
        SELECT classification_json, created_at 
        FROM images_inbox 
        WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
        AND classification_json IS NOT NULL
        ORDER BY created_at DESC
    """)
    
    recent_detections = cursor.fetchall()
    
    # Count recent pest detections
    pest_counts = {
        'rice_bug': 0,
        'green_leaf_hopper': 0,
        'black_bug': 0,
        'brown_plant_hopper': 0
    }
    
    for detection in recent_detections:
        try:
            classification = json.loads(detection['classification_json'])
            if 'pest_counts' in classification:
                for pest, count in classification['pest_counts'].items():
                    if pest in pest_counts:
                        pest_counts[pest] += count
        except:
            pass
    
    total_recent = sum(pest_counts.values())
    print(f"✅ Found {len(recent_detections)} detections in last 7 days")
    print(f"   Total pests: {total_recent}")
    for pest, count in pest_counts.items():
        if count > 0:
            print(f"   - {pest}: {count}")
    
    # Save weather to database
    cursor.execute("DELETE FROM weather_current")
    cursor.execute("""
        INSERT INTO weather_current 
        (timestamp, location_lat, location_lon, temperature, temperature_min, 
         temperature_max, humidity, pressure, wind_speed, wind_direction, 
         rainfall_1h, cloudiness, visibility, weather_description, weather_main,
         location_name, last_updated)
        VALUES (NOW(), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """, (lat, lon, temp, temp-2, temp+2, humidity, weather_data['pressure_mb'],
          weather_data['wind_kph']/3.6, weather_data['wind_degree'], 
          weather_data.get('precip_mm', 0), weather_data['cloud'], weather_data['vis_km'],
          weather_data['condition']['text'], 'Current', 
          'Bago', weather_data['last_updated']))
    
    conn.commit()
    
    # Calculate enhanced risks
    print("\n🧮 Calculating Enhanced Pest Risks:\n")
    print("   (Using Weather + Detection History)\n")
    
    cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
    
    for pest_type in pest_counts.keys():
        # Base calculation from weather
        risk = calculate_risk_with_detection(temp, humidity, pest_type, pest_counts[pest_type])
        
        cursor.execute("""
            INSERT INTO pest_forecasts 
            (forecast_date, pest_type, risk_level, risk_score, 
             weather_temperature, weather_humidity)
            VALUES (CURDATE(), %s, %s, %s, %s, %s)
        """, (pest_type, risk['level'], risk['score'], temp, humidity))
        
        emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}[risk['level']]
        detection_note = f" (+ {pest_counts[pest_type]} recent)" if pest_counts[pest_type] > 0 else ""
        print(f"   {emoji} {pest_type}: {risk['level'].upper()} ({risk['score']}){detection_note}")
    
    conn.commit()
    conn.close()
    
    print("\n" + "=" * 60)
    print("✅ Enhanced Forecast Complete!")
    print(f"📊 Used: Weather + {total_recent} recent detections")
    print(f"🔗 View at: http://localhost/Proto1/pest_forecast_dashboard.php")

def calculate_risk_with_detection(temp, humidity, pest_type, recent_count):
    """Calculate risk using weather AND detection history"""
    
    # Base calculation from weather
    risk_score = 0.3
    
    # Weather-based risk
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
    
    # ENHANCED: Add detection history factor
    if recent_count > 0:
        detection_boost = min(0.15, recent_count * 0.03)  # Up to +0.15
        risk_score += detection_boost
        print(f"      Detection boost: +{detection_boost:.2f} ({recent_count} pests found)")
    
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
    update_with_detections()



