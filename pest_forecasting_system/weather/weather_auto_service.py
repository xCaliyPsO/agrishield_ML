#!/usr/bin/env python3
"""
Independent Weather Auto-Update Service
Runs continuously in background, updates every hour
"""

import time
import pymysql
import requests
import json
from datetime import datetime
import logging

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('weather_service.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class WeatherAutoService:
    def __init__(self):
        # Configuration
        self.api_key = "76f91b260dc84341a1733851250710"
        self.base_url = "http://api.weatherapi.com/v1"
        self.lat = 10.5379
        self.lon = 122.8386
        self.update_interval = 3600  # 1 hour in seconds
        
        # Database config
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'asdb',
            'charset': 'utf8mb4'
        }
    
    def fetch_weather(self):
        """Fetch current weather"""
        try:
            url = f"{self.base_url}/current.json"
            params = {'key': self.api_key, 'q': f"{self.lat},{self.lon}", 'aqi': 'no'}
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            current = data['current']
            
            return {
                'temp': current['temp_c'],
                'humidity': current['humidity'],
                'pressure': current['pressure_mb'],
                'wind_speed': current['wind_kph'] / 3.6,
                'wind_deg': current['wind_degree'],
                'rainfall': current.get('precip_mm', 0),
                'cloudiness': current['cloud'],
                'visibility': current['vis_km'],
                'description': current['condition']['text'],
                'location': data['location']['name'],
                'last_updated': current['last_updated']
            }
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return None
    
    def get_recent_detections(self):
        """Get recent pest detections"""
        try:
            conn = pymysql.connect(**self.db_config)
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            
            cursor.execute("""
                SELECT classification_json 
                FROM images_inbox 
                WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
                AND classification_json IS NOT NULL
            """)
            
            detections = cursor.fetchall()
            conn.close()
            
            # Count pests
            pest_counts = {
                'rice_bug': 0, 'green_leaf_hopper': 0,
                'black_bug': 0, 'brown_plant_hopper': 0
            }
            
            for row in detections:
                try:
                    classification = json.loads(row['classification_json'])
                    if 'pest_counts' in classification:
                        for pest, count in classification['pest_counts'].items():
                            if pest in pest_counts:
                                pest_counts[pest] += count
                except:
                    pass
            
            return pest_counts
            
        except Exception as e:
            logger.error(f"Error getting detections: {e}")
            return {'rice_bug': 0, 'green_leaf_hopper': 0, 'black_bug': 0, 'brown_plant_hopper': 0}
    
    def calculate_risk(self, pest_type, temp, humidity, recent_count):
        """Calculate pest risk"""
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
        
        # Add detection boost
        if recent_count > 0:
            risk_score += min(0.15, recent_count * 0.03)
        
        risk_score = min(1.0, risk_score)
        
        level = 'high' if risk_score >= 0.7 else 'medium' if risk_score >= 0.4 else 'low'
        return {'level': level, 'score': round(risk_score, 2)}
    
    def update_forecast(self):
        """Main update function"""
        try:
            logger.info("=" * 50)
            logger.info(f"🔄 Starting update at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            
            # Fetch weather
            weather = self.fetch_weather()
            if not weather:
                logger.error("Failed to fetch weather")
                return False
            
            logger.info(f"✅ Weather: {weather['temp']}°C, {weather['humidity']}%")
            
            # Get detections
            detections = self.get_recent_detections()
            total_pests = sum(detections.values())
            logger.info(f"✅ Analyzed detections: {total_pests} pests found recently")
            
            # Save to database
            conn = pymysql.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Update weather
            cursor.execute("DELETE FROM weather_current")
            cursor.execute("""
                INSERT INTO weather_current 
                (timestamp, location_lat, location_lon, temperature, temperature_min, 
                 temperature_max, humidity, pressure, wind_speed, wind_direction, 
                 rainfall_1h, cloudiness, visibility, weather_description, weather_main,
                 location_name, last_updated)
                VALUES (NOW(), %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (self.lat, self.lon, weather['temp'], weather['temp']-2, weather['temp']+2,
                  weather['humidity'], weather['pressure'], weather['wind_speed'], 
                  weather['wind_deg'], weather['rainfall'], weather['cloudiness'],
                  weather['visibility'], weather['description'], 'Current',
                  weather['location'], weather['last_updated']))
            
            # Update forecasts
            cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
            
            for pest_type, count in detections.items():
                risk = self.calculate_risk(pest_type, weather['temp'], weather['humidity'], count)
                cursor.execute("""
                    INSERT INTO pest_forecasts 
                    (forecast_date, pest_type, risk_level, risk_score, 
                     weather_temperature, weather_humidity)
                    VALUES (CURDATE(), %s, %s, %s, %s, %s)
                """, (pest_type, risk['level'], risk['score'], weather['temp'], weather['humidity']))
                
                logger.info(f"   {pest_type}: {risk['level']} ({risk['score']})")
            
            conn.commit()
            conn.close()
            
            logger.info("✅ Update complete!")
            return True
            
        except Exception as e:
            logger.error(f"❌ Update failed: {e}")
            return False
    
    def run_service(self):
        """Run continuous service"""
        logger.info("=" * 50)
        logger.info("🌤️ AgriShield Independent Weather Service")
        logger.info("=" * 50)
        logger.info(f"⏰ Update interval: {self.update_interval / 60} minutes")
        logger.info(f"📍 Location: Bago City ({self.lat}, {self.lon})")
        logger.info(f"🔄 Service started at {datetime.now()}")
        logger.info("=" * 50)
        logger.info("Press Ctrl+C to stop the service")
        logger.info("")
        
        # Run first update immediately
        self.update_forecast()
        
        try:
            while True:
                # Wait for next update
                next_update = datetime.now() + timedelta(seconds=self.update_interval)
                logger.info(f"⏰ Next update at: {next_update.strftime('%I:%M %p')}")
                
                time.sleep(self.update_interval)
                self.update_forecast()
                
        except KeyboardInterrupt:
            logger.info("\n⏹️ Service stopped by user")
            logger.info("✅ Shutdown gracefully")

if __name__ == "__main__":
    from datetime import timedelta
    service = WeatherAutoService()
    service.run_service()

