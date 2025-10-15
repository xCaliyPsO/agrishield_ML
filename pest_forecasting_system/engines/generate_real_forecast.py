#!/usr/bin/env python3
"""
Real Pest Forecast Generator for Dashboard
Uses weather data + historical pest data for accurate predictions
"""
import pymysql
import json
from datetime import datetime, timedelta

class SimplePestPredictor:
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'asdb'
        }
        
        # Pest-specific thresholds (based on agricultural research)
        self.pest_thresholds = {
            'rice_bug': {
                'high': {'temp_min': 28, 'temp_max': 38, 'humidity_min': 80},
                'medium': {'temp_min': 25, 'temp_max': 35, 'humidity_min': 70},
                'low': {'temp_min': 20, 'temp_max': 30, 'humidity_min': 60}
            },
            'green_leaf_hopper': {
                'high': {'temp_min': 25, 'temp_max': 35, 'humidity_min': 85},
                'medium': {'temp_min': 22, 'temp_max': 32, 'humidity_min': 75},
                'low': {'temp_min': 18, 'temp_max': 28, 'humidity_min': 65}
            },
            'black_bug': {
                'high': {'temp_min': 28, 'temp_max': 36, 'humidity_min': 90},
                'medium': {'temp_min': 25, 'temp_max': 33, 'humidity_min': 80},
                'low': {'temp_min': 22, 'temp_max': 30, 'humidity_min': 70}
            },
            'brown_plant_hopper': {
                'high': {'temp_min': 27, 'temp_max': 35, 'humidity_min': 85},
                'medium': {'temp_min': 24, 'temp_max': 32, 'humidity_min': 75},
                'low': {'temp_min': 20, 'temp_max': 28, 'humidity_min': 65}
            }
        }
    
    def get_current_weather(self):
        """Get latest weather data"""
        conn = pymysql.connect(**self.db_config)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("""
            SELECT temperature, humidity, rainfall_1h, wind_speed
            FROM weather_current
            ORDER BY timestamp DESC
            LIMIT 1
        """)
        weather = cursor.fetchone()
        conn.close()
        return weather
    
    def get_recent_pest_detections(self):
        """Get pest detections from last 7 days"""
        conn = pymysql.connect(**self.db_config)
        cursor = conn.cursor(pymysql.cursors.DictCursor)
        cursor.execute("""
            SELECT classification_json
            FROM images_inbox
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            AND classification_json IS NOT NULL
        """)
        results = cursor.fetchall()
        conn.close()
        
        # Count pests by type
        pest_counts = {
            'rice_bug': 0,
            'green_leaf_hopper': 0,
            'black_bug': 0,
            'brown_plant_hopper': 0
        }
        
        for row in results:
            try:
                data = json.loads(row['classification_json'])
                if 'pest_counts' in data:
                    for pest, count in data['pest_counts'].items():
                        if pest in pest_counts:
                            pest_counts[pest] += count
            except:
                pass
        
        return pest_counts
    
    def predict_risk(self, pest_type, weather, recent_detections):
        """Calculate risk score based on weather + historical data"""
        temp = weather['temperature']
        humidity = weather['humidity']
        rainfall = weather.get('rainfall_1h', 0) or 0
        wind_speed = weather.get('wind_speed', 0) or 0
        
        thresholds = self.pest_thresholds[pest_type]
        
        # Start with base risk level
        risk_level = 'low'
        risk_score = 0.3
        
        # Check HIGH risk conditions
        high = thresholds['high']
        if (temp >= high['temp_min'] and temp <= high['temp_max'] and 
            humidity >= high['humidity_min']):
            risk_level = 'high'
            risk_score = 0.85
        # Check MEDIUM risk conditions
        elif (temp >= thresholds['medium']['temp_min'] and 
              temp <= thresholds['medium']['temp_max'] and 
              humidity >= thresholds['medium']['humidity_min']):
            risk_level = 'medium'
            risk_score = 0.60
        
        # Adjust based on additional factors
        if rainfall > 5:
            risk_score += 0.05  # Rain increases pest activity
        
        if wind_speed > 10:
            risk_score -= 0.05  # High wind reduces pests
        
        # Adjust based on recent detections
        if recent_detections > 0:
            risk_score += min(0.15, recent_detections * 0.03)
        
        # Ensure score is between 0 and 1
        risk_score = max(0.1, min(1.0, risk_score))
        
        # Recalculate level based on final score
        if risk_score >= 0.7:
            risk_level = 'high'
        elif risk_score >= 0.4:
            risk_level = 'medium'
        else:
            risk_level = 'low'
        
        return {
            'level': risk_level,
            'score': round(risk_score, 2)
        }
    
    def generate_forecast(self):
        """Generate today's pest forecast"""
        print("🔮 Generating Pest Forecast...")
        print("="*60)
        
        # Get data
        weather = self.get_current_weather()
        if not weather:
            print("❌ No weather data available")
            return False
        
        recent_pests = self.get_recent_pest_detections()
        
        print(f"\n📊 Data Sources:")
        print(f"   Weather: {weather['temperature']}°C, {weather['humidity']}% humidity")
        print(f"   Recent Detections (7 days): {sum(recent_pests.values())} total pests")
        print()
        
        # Generate predictions for each pest
        conn = pymysql.connect(**self.db_config)
        cursor = conn.cursor()
        
        # Clear old forecasts for today
        cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
        
        predictions = []
        print("🐛 Pest Risk Predictions:")
        print("-"*60)
        
        for pest_type in ['rice_bug', 'green_leaf_hopper', 'black_bug', 'brown_plant_hopper']:
            recent_count = recent_pests.get(pest_type, 0)
            
            risk = self.predict_risk(pest_type, weather, recent_count)
            
            # Insert into database
            cursor.execute("""
                INSERT INTO pest_forecasts 
                (forecast_date, pest_type, risk_level, risk_score, 
                 weather_temperature, weather_humidity, weather_rainfall, confidence)
                VALUES (CURDATE(), %s, %s, %s, %s, %s, %s, 0.80)
            """, (
                pest_type,
                risk['level'],
                risk['score'],
                weather['temperature'],
                weather['humidity'],
                weather.get('rainfall_1h', 0)
            ))
            
            # Display result
            risk_emoji = '🔴' if risk['level'] == 'high' else ('🟡' if risk['level'] == 'medium' else '🟢')
            print(f"   {risk_emoji} {pest_type.replace('_', ' ').title()}")
            print(f"      Risk: {risk['level'].upper()} ({risk['score']})")
            print(f"      Recent detections: {recent_count}")
            print()
            
            predictions.append({
                'pest': pest_type,
                'risk': risk,
                'recent_count': recent_count
            })
        
        conn.commit()
        conn.close()
        
        print("="*60)
        print("✅ Forecast generated and saved to database!")
        print("🔗 View at: http://localhost/Proto1/pest_forecast_dashboard.php")
        
        return True

if __name__ == "__main__":
    predictor = SimplePestPredictor()
    predictor.generate_forecast()











