#!/usr/bin/env python3
"""
Simple Pest Forecasting System for AgriShield
Uses rule-based forecasting without ML dependencies
"""

import json
import pymysql
from datetime import datetime, timedelta
from typing import Dict, List
import logging

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

class SimplePestForecaster:
    def __init__(self):
        # Database configuration
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'asdb',
            'charset': 'utf8mb4'
        }
        
        # Pest types from your system
        self.pest_types = [
            'rice_bug',
            'green_leaf_hopper', 
            'black_bug',
            'brown_plant_hopper'
        ]
        
        # Pest activity thresholds (based on agricultural research)
        self.pest_thresholds = {
            'rice_bug': {
                'optimal_temp': (28, 32),
                'optimal_humidity': (70, 85),
                'risk_factors': ['high_humidity', 'moderate_temp']
            },
            'green_leaf_hopper': {
                'optimal_temp': (25, 30),
                'optimal_humidity': (75, 90),
                'risk_factors': ['high_humidity', 'warm_temp']
            },
            'black_bug': {
                'optimal_temp': (25, 33),
                'optimal_humidity': (80, 95),
                'risk_factors': ['very_high_humidity', 'warm_temp']
            },
            'brown_plant_hopper': {
                'optimal_temp': (24, 32),
                'optimal_humidity': (75, 90),
                'risk_factors': ['high_humidity', 'warm_temp']
            }
        }

    def get_current_weather(self) -> Dict:
        """Get current weather data"""
        try:
            connection = pymysql.connect(**self.db_config)
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            
            query = """
            SELECT 
                temperature,
                humidity,
                wind_speed,
                rainfall_1h,
                pressure,
                cloudiness,
                weather_description,
                location_name,
                last_updated
            FROM weather_current 
            ORDER BY timestamp DESC 
            LIMIT 1
            """
            
            cursor.execute(query)
            weather_data = cursor.fetchone()
            
            connection.close()
            
            if weather_data:
                logger.info(f"Retrieved current weather: {weather_data['temperature']}°C, {weather_data['humidity']}% humidity")
                return dict(weather_data)
            else:
                logger.warning("No current weather data available")
                return {}
                
        except Exception as e:
            logger.error(f"Error getting current weather: {e}")
            return {}

    def get_recent_pest_data(self, days: int = 7) -> List[Dict]:
        """Get recent pest detection data"""
        try:
            connection = pymysql.connect(**self.db_config)
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            
            query = """
            SELECT 
                created_at,
                classification_json,
                device_id,
                parcel_ref
            FROM images_inbox 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL %s DAY)
            AND classification_json IS NOT NULL 
            AND classification_json != ''
            ORDER BY created_at DESC
            LIMIT 20
            """
            
            cursor.execute(query, (days,))
            results = cursor.fetchall()
            connection.close()
            
            pest_data = []
            for row in results:
                try:
                    classification = json.loads(row['classification_json'])
                    if 'pest_counts' in classification:
                        pest_data.append({
                            'date': row['created_at'],
                            'pest_counts': classification['pest_counts'],
                            'device_id': row['device_id'],
                            'parcel_ref': row['parcel_ref']
                        })
                except json.JSONDecodeError:
                    continue
            
            logger.info(f"Retrieved {len(pest_data)} recent pest detections")
            return pest_data
            
        except Exception as e:
            logger.error(f"Error getting recent pest data: {e}")
            return []

    def calculate_pest_risk(self, pest_type: str, weather_data: Dict) -> Dict:
        """Calculate pest risk based on weather conditions"""
        if pest_type not in self.pest_thresholds:
            return {'risk_level': 'unknown', 'risk_score': 0.5}
        
        thresholds = self.pest_thresholds[pest_type]
        temp = weather_data.get('temperature', 25)
        humidity = weather_data.get('humidity', 70)
        rainfall = weather_data.get('rainfall_1h', 0)
        wind_speed = weather_data.get('wind_speed', 0)
        
        risk_score = 0.2  # Base risk
        
        # Temperature factor
        temp_min, temp_max = thresholds['optimal_temp']
        if temp_min <= temp <= temp_max:
            risk_score += 0.4
        elif abs(temp - (temp_min + temp_max) / 2) <= 5:
            risk_score += 0.2
        
        # Humidity factor
        humidity_min, humidity_max = thresholds['optimal_humidity']
        if humidity_min <= humidity <= humidity_max:
            risk_score += 0.4
        elif humidity >= humidity_min - 10:
            risk_score += 0.2
        
        # Rainfall factor
        if rainfall > 5:
            risk_score += 0.1  # Rain can increase pest activity
        elif rainfall > 20:
            risk_score -= 0.1  # Heavy rain can reduce pest activity
        
        # Wind factor
        if wind_speed > 15:
            risk_score -= 0.1  # High wind reduces pest activity
        
        # Ensure risk score is between 0 and 1
        risk_score = max(0.1, min(1.0, risk_score))
        
        # Determine risk level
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

    def generate_recommendations(self, pest_risks: Dict, weather_data: Dict) -> List[str]:
        """Generate recommendations based on pest risks"""
        recommendations = []
        
        high_risk_pests = [pest for pest, risk in pest_risks.items() 
                          if risk['risk_level'] == 'high']
        
        if high_risk_pests:
            recommendations.append(f"🚨 HIGH RISK ALERT: {', '.join(high_risk_pests)} detected")
            recommendations.append("💊 Apply preventive treatment with recommended pesticides")
            recommendations.append("👀 Increase field monitoring frequency")
            recommendations.append("🧹 Ensure field sanitation and remove debris")
        
        medium_risk_pests = [pest for pest, risk in pest_risks.items() 
                            if risk['risk_level'] == 'medium']
        
        if medium_risk_pests:
            recommendations.append(f"⚠️ MODERATE RISK: {', '.join(medium_risk_pests)}")
            recommendations.append("📊 Monitor fields daily for pest activity")
            recommendations.append("🔍 Check for early signs of infestation")
        
        # Weather-based recommendations
        humidity = weather_data.get('humidity', 70)
        if humidity >= 80:
            recommendations.append("💧 High humidity detected - ensure proper field drainage")
            recommendations.append("🌬️ Consider improving air circulation in fields")
        
        temp = weather_data.get('temperature', 25)
        if temp >= 32:
            recommendations.append("🌡️ High temperature - monitor for plant stress")
            recommendations.append("💦 Ensure adequate irrigation")
        
        rainfall = weather_data.get('rainfall_1h', 0)
        if rainfall > 10:
            recommendations.append("🌧️ Heavy rainfall - check for standing water")
            recommendations.append("🐛 Pests may seek refuge in plants")
        
        if not recommendations:
            recommendations.append("✅ Weather conditions are favorable for pest control")
            recommendations.append("📅 Continue regular monitoring schedule")
        
        return recommendations

    def generate_forecast(self) -> Dict:
        """Generate comprehensive pest forecast"""
        logger.info("Generating pest forecast...")
        
        # Get current weather
        weather_data = self.get_current_weather()
        if not weather_data:
            return {'error': 'No weather data available'}
        
        # Get recent pest data
        recent_pests = self.get_recent_pest_data(7)
        
        # Calculate pest risks
        pest_risks = {}
        for pest_type in self.pest_types:
            risk = self.calculate_pest_risk(pest_type, weather_data)
            
            # Adjust based on recent detections
            if recent_pests:
                recent_count = 0
                for detection in recent_pests:
                    recent_count += detection['pest_counts'].get(pest_type, 0)
                
                if recent_count > 0:
                    risk['risk_score'] = min(1.0, risk['risk_score'] + 0.2)
                    if risk['risk_score'] >= 0.7:
                        risk['risk_level'] = 'high'
                    elif risk['risk_score'] >= 0.4:
                        risk['risk_level'] = 'medium'
            
            pest_risks[pest_type] = risk
        
        # Calculate overall risk
        risk_scores = [risk['risk_score'] for risk in pest_risks.values()]
        overall_risk_score = sum(risk_scores) / len(risk_scores) if risk_scores else 0.5
        
        if overall_risk_score >= 0.7:
            overall_level = 'high'
        elif overall_risk_score >= 0.4:
            overall_level = 'medium'
        else:
            overall_level = 'low'
        
        # Generate recommendations
        recommendations = self.generate_recommendations(pest_risks, weather_data)
        
        forecast = {
            'generated_at': datetime.now().isoformat(),
            'location': weather_data.get('location_name', 'Bago City'),
            'current_weather': {
                'temperature': weather_data.get('temperature'),
                'humidity': weather_data.get('humidity'),
                'rainfall': weather_data.get('rainfall_1h'),
                'wind_speed': weather_data.get('wind_speed'),
                'weather_description': weather_data.get('weather_description')
            },
            'overall_risk': {
                'level': overall_level,
                'score': round(overall_risk_score, 2)
            },
            'pest_risks': pest_risks,
            'recent_detections': len(recent_pests),
            'recommendations': recommendations
        }
        
        return forecast

    def save_forecast_to_database(self, forecast: Dict):
        """Save forecast to database"""
        try:
            connection = pymysql.connect(**self.db_config)
            cursor = connection.cursor()
            
            # Create table if it doesn't exist
            create_table = """
            CREATE TABLE IF NOT EXISTS pest_forecasts (
                id INT AUTO_INCREMENT PRIMARY KEY,
                forecast_date DATE NOT NULL,
                pest_type VARCHAR(50) NOT NULL,
                risk_level ENUM('low', 'medium', 'high') NOT NULL,
                risk_score DECIMAL(3,2) NOT NULL,
                confidence DECIMAL(3,2) NOT NULL,
                weather_temperature DECIMAL(5,2),
                weather_humidity DECIMAL(5,2),
                weather_rainfall DECIMAL(5,2),
                recommendations TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
            
            cursor.execute(create_table)
            
            # Clear old forecasts for today
            cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
            
            # Insert new forecast
            weather = forecast['current_weather']
            recommendations_json = json.dumps(forecast['recommendations'])
            
            for pest_type, risk_info in forecast['pest_risks'].items():
                insert_query = """
                INSERT INTO pest_forecasts 
                (forecast_date, pest_type, risk_level, risk_score, confidence,
                 weather_temperature, weather_humidity, weather_rainfall, recommendations)
                VALUES (CURDATE(), %s, %s, %s, %s, %s, %s, %s, %s)
                """
                
                cursor.execute(insert_query, (
                    pest_type,
                    risk_info['risk_level'],
                    risk_info['risk_score'],
                    risk_info['confidence'],
                    weather['temperature'],
                    weather['humidity'],
                    weather['rainfall'],
                    recommendations_json
                ))
            
            connection.commit()
            connection.close()
            
            logger.info("Forecast saved to database")
            
        except Exception as e:
            logger.error(f"Error saving forecast: {e}")

def main():
    """Main function"""
    print("🌾 AgriShield Simple Pest Forecast")
    print("=" * 50)
    
    forecaster = SimplePestForecaster()
    
    # Generate forecast
    forecast = forecaster.generate_forecast()
    
    if 'error' in forecast:
        print(f"❌ Error: {forecast['error']}")
        return
    
    # Display results
    print(f"\n📊 Pest Forecast Generated: {forecast['generated_at']}")
    print(f"📍 Location: {forecast['location']}")
    
    print(f"\n🌤️ Current Weather:")
    weather = forecast['current_weather']
    print(f"   🌡️ Temperature: {weather['temperature']}°C")
    print(f"   💧 Humidity: {weather['humidity']}%")
    print(f"   🌧️ Rainfall: {weather['rainfall']}mm")
    print(f"   🌬️ Wind Speed: {weather['wind_speed']} m/s")
    print(f"   ☁️ Weather: {weather['weather_description']}")
    
    print(f"\n⚠️ Overall Risk: {forecast['overall_risk']['level'].upper()} ({forecast['overall_risk']['score']})")
    
    print(f"\n🐛 Individual Pest Risks:")
    for pest, risk in forecast['pest_risks'].items():
        risk_emoji = {'high': '🔴', 'medium': '🟡', 'low': '🟢'}
        emoji = risk_emoji.get(risk['risk_level'], '⚪')
        print(f"   {emoji} {pest}: {risk['risk_level']} ({risk['risk_score']})")
    
    print(f"\n📈 Recent Activity: {forecast['recent_detections']} detections in last 7 days")
    
    print(f"\n💡 Recommendations:")
    for i, rec in enumerate(forecast['recommendations'], 1):
        print(f"   {i}. {rec}")
    
    # Save to database
    forecaster.save_forecast_to_database(forecast)
    
    print(f"\n✅ Forecast complete! Data saved to database.")
    print(f"🔗 Access via: http://localhost/Proto1/pest_forecast_api.php?action=current")

if __name__ == "__main__":
    main()





