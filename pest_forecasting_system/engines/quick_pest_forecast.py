#!/usr/bin/env python3
"""
Quick Pest Forecast - Simple working version
"""

import json
import pymysql
from datetime import datetime

def quick_forecast():
    """Generate a quick pest forecast"""
    print("🌾 AgriShield Quick Pest Forecast")
    print("=" * 40)
    
    try:
        # Connect to database
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='',
            database='asdb',
            charset='utf8mb4'
        )
        
        # Get current weather
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("""
            SELECT temperature, humidity, rainfall_1h, wind_speed, weather_description 
            FROM weather_current 
            ORDER BY timestamp DESC LIMIT 1
        """)
        weather = cursor.fetchone()
        
        if not weather:
            print("❌ No weather data available")
            return
        
        print(f"🌤️ Current Weather:")
        print(f"   🌡️ Temperature: {weather['temperature']}°C")
        print(f"   💧 Humidity: {weather['humidity']}%")
        print(f"   🌧️ Rainfall: {weather['rainfall_1h']}mm")
        print(f"   ☁️ Weather: {weather['weather_description']}")
        
        # Get recent pest data
        cursor.execute("""
            SELECT classification_json 
            FROM images_inbox 
            WHERE classification_json IS NOT NULL 
            ORDER BY created_at DESC LIMIT 5
        """)
        pest_data = cursor.fetchall()
        
        print(f"\n🐛 Recent Pest Detections: {len(pest_data)} images")
        
        # Calculate pest risks
        temp = weather['temperature']
        humidity = weather['humidity']
        
        pest_risks = {
            'rice_bug': calculate_risk(temp, humidity, 'rice_bug'),
            'green_leaf_hopper': calculate_risk(temp, humidity, 'green_leaf_hopper'),
            'black_bug': calculate_risk(temp, humidity, 'black_bug'),
            'brown_plant_hopper': calculate_risk(temp, humidity, 'brown_plant_hopper')
        }
        
        print(f"\n⚠️ Pest Risk Assessment:")
        for pest, risk in pest_risks.items():
            emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
            print(f"   {emoji[risk['level']]} {pest}: {risk['level']} ({risk['score']})")
        
        # Generate recommendations
        print(f"\n💡 Recommendations:")
        recommendations = generate_recommendations(pest_risks, weather)
        for i, rec in enumerate(recommendations, 1):
            print(f"   {i}. {rec}")
        
        # Save to database
        save_forecast(conn, pest_risks, weather)
        
        conn.close()
        
        print(f"\n✅ Forecast complete!")
        print(f"🔗 View via: http://localhost/Proto1/pest_forecast_api.php?action=current")
        
    except Exception as e:
        print(f"❌ Error: {e}")

def calculate_risk(temp, humidity, pest_type):
    """Calculate risk for specific pest"""
    risk_score = 0.2  # Base risk
    
    # Pest-specific calculations
    if pest_type == 'rice_bug':
        if 28 <= temp <= 32 and humidity >= 70:
            risk_score = 0.8
        elif 25 <= temp <= 35 and humidity >= 60:
            risk_score = 0.6
    elif pest_type == 'green_leaf_hopper':
        if 25 <= temp <= 30 and humidity >= 75:
            risk_score = 0.8
        elif 22 <= temp <= 32 and humidity >= 65:
            risk_score = 0.6
    elif pest_type == 'black_bug':
        if 25 <= temp <= 33 and humidity >= 80:
            risk_score = 0.9
        elif 22 <= temp <= 35 and humidity >= 70:
            risk_score = 0.6
    elif pest_type == 'brown_plant_hopper':
        if 24 <= temp <= 32 and humidity >= 75:
            risk_score = 0.7
        elif 20 <= temp <= 34 and humidity >= 65:
            risk_score = 0.5
    
    # Determine level
    if risk_score >= 0.7:
        level = 'high'
    elif risk_score >= 0.4:
        level = 'medium'
    else:
        level = 'low'
    
    return {'level': level, 'score': round(risk_score, 2)}

def generate_recommendations(pest_risks, weather):
    """Generate recommendations"""
    recommendations = []
    
    high_risk = [pest for pest, risk in pest_risks.items() if risk['level'] == 'high']
    if high_risk:
        recommendations.append(f"🚨 HIGH RISK: {', '.join(high_risk)} - Apply preventive treatment")
    
    if weather['humidity'] >= 80:
        recommendations.append("💧 High humidity - ensure proper drainage")
    
    if weather['temperature'] >= 32:
        recommendations.append("🌡️ High temperature - monitor for plant stress")
    
    if not recommendations:
        recommendations.append("✅ Conditions favorable for pest control")
    
    return recommendations

def save_forecast(conn, pest_risks, weather):
    """Save forecast to database"""
    try:
        cursor = conn.cursor()
        
        # Create table if needed
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS pest_forecasts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                forecast_date DATE NOT NULL,
                pest_type VARCHAR(50) NOT NULL,
                risk_level ENUM('low', 'medium', 'high') NOT NULL,
                risk_score DECIMAL(3,2) NOT NULL,
                weather_temperature DECIMAL(5,2),
                weather_humidity DECIMAL(5,2),
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        # Clear today's forecasts
        cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
        
        # Insert new forecasts
        for pest, risk in pest_risks.items():
            cursor.execute("""
                INSERT INTO pest_forecasts 
                (forecast_date, pest_type, risk_level, risk_score, weather_temperature, weather_humidity)
                VALUES (CURDATE(), %s, %s, %s, %s, %s)
            """, (pest, risk['level'], risk['score'], weather['temperature'], weather['humidity']))
        
        conn.commit()
        print("💾 Forecast saved to database")
        
    except Exception as e:
        print(f"❌ Error saving forecast: {e}")

if __name__ == "__main__":
    quick_forecast()





