#!/usr/bin/env python3
"""
Automatic Weather Updater for AgriShield
Updates weather data every hour automatically
"""

import time
import schedule
import logging
from datetime import datetime
import pymysql
import requests

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('auto_weather_updater.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

class AutoWeatherUpdater:
    def __init__(self):
        # WeatherAPI.com Configuration
        self.api_key = "76f91b260dc84341a1733851250710"
        self.base_url = "http://api.weatherapi.com/v1"
        
        # Database Configuration
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'asdb',
            'charset': 'utf8mb4'
        }
        
        # Bago City coordinates
        self.lat = 10.5379
        self.lon = 122.8386
    
    def fetch_weather(self):
        """Fetch current weather from API"""
        try:
            url = f"{self.base_url}/current.json"
            params = {
                'key': self.api_key,
                'q': f"{self.lat},{self.lon}",
                'aqi': 'no'
            }
            
            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            
            data = response.json()
            current = data['current']
            
            weather_data = {
                'temperature': current['temp_c'],
                'humidity': current['humidity'],
                'pressure': current['pressure_mb'],
                'wind_speed': current['wind_kph'] / 3.6,  # Convert to m/s
                'wind_direction': current['wind_degree'],
                'rainfall_1h': current.get('precip_mm', 0),
                'cloudiness': current['cloud'],
                'visibility': current['vis_km'],
                'weather_description': current['condition']['text'],
                'location_name': data['location']['name'],
                'last_updated': current['last_updated']
            }
            
            logger.info(f"Fetched weather: {weather_data['temperature']}°C, {weather_data['humidity']}% humidity")
            return weather_data
            
        except Exception as e:
            logger.error(f"Error fetching weather: {e}")
            return None
    
    def save_weather(self, weather_data):
        """Save weather data to database"""
        try:
            conn = pymysql.connect(**self.db_config)
            cursor = conn.cursor()
            
            # Clear old data (keep only latest)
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
                self.lat,
                self.lon,
                weather_data['temperature'],
                weather_data['temperature'] - 2,  # Estimate min
                weather_data['temperature'] + 2,  # Estimate max
                weather_data['humidity'],
                weather_data['pressure'],
                weather_data['wind_speed'],
                weather_data['wind_direction'],
                weather_data['rainfall_1h'],
                weather_data['cloudiness'],
                weather_data['visibility'],
                weather_data['weather_description'],
                'Current',
                weather_data['location_name'],
                weather_data['last_updated']
            ))
            
            conn.commit()
            conn.close()
            
            logger.info(f"✅ Weather data saved to database")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error saving weather: {e}")
            return False
    
    def update_weather(self):
        """Fetch and save weather data"""
        logger.info(f"🔄 Updating weather at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        
        weather_data = self.fetch_weather()
        if weather_data:
            if self.save_weather(weather_data):
                logger.info(f"✅ Weather update successful")
                # Also update forecast after weather update
                self.update_forecast()
            else:
                logger.error(f"❌ Failed to save weather")
        else:
            logger.error(f"❌ Failed to fetch weather")
    
    def update_forecast(self):
        """Update pest forecast with new weather data"""
        try:
            logger.info("🐛 Updating pest forecast...")
            
            conn = pymysql.connect(**self.db_config)
            cursor = conn.cursor(pymysql.cursors.DictCursor)
            
            # Get latest weather
            cursor.execute("SELECT temperature, humidity FROM weather_current ORDER BY timestamp DESC LIMIT 1")
            weather = cursor.fetchone()
            
            if weather:
                # Clear today's forecasts
                cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
                
                # Calculate risks for each pest
                pests = {
                    'rice_bug': self.calculate_pest_risk('rice_bug', weather),
                    'green_leaf_hopper': self.calculate_pest_risk('green_leaf_hopper', weather),
                    'black_bug': self.calculate_pest_risk('black_bug', weather),
                    'brown_plant_hopper': self.calculate_pest_risk('brown_plant_hopper', weather)
                }
                
                # Insert forecasts
                for pest_type, risk in pests.items():
                    cursor.execute("""
                        INSERT INTO pest_forecasts 
                        (forecast_date, pest_type, risk_level, risk_score, weather_temperature, weather_humidity)
                        VALUES (CURDATE(), %s, %s, %s, %s, %s)
                    """, (pest_type, risk['level'], risk['score'], weather['temperature'], weather['humidity']))
                
                conn.commit()
                logger.info("✅ Pest forecast updated")
            
            conn.close()
            
        except Exception as e:
            logger.error(f"❌ Error updating forecast: {e}")
    
    def calculate_pest_risk(self, pest_type, weather):
        """Calculate risk for a pest type"""
        temp = weather['temperature']
        humidity = weather['humidity']
        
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
        
        # Determine level
        if risk_score >= 0.7:
            level = 'high'
        elif risk_score >= 0.4:
            level = 'medium'
        else:
            level = 'low'
        
        return {'level': level, 'score': round(risk_score, 2)}
    
    def run_once(self):
        """Run update once"""
        logger.info("=" * 50)
        logger.info("🌤️ AgriShield Auto Weather Updater - Single Run")
        logger.info("=" * 50)
        self.update_weather()
    
    def run_continuous(self, interval_minutes=60):
        """Run continuously with schedule"""
        logger.info("=" * 50)
        logger.info("🌤️ AgriShield Auto Weather Updater - STARTED")
        logger.info(f"⏰ Update Interval: Every {interval_minutes} minutes")
        logger.info("=" * 50)
        
        # Schedule the update
        schedule.every(interval_minutes).minutes.do(self.update_weather)
        
        # Run immediately first time
        self.update_weather()
        
        # Run scheduled tasks
        logger.info("🔄 Running in continuous mode. Press Ctrl+C to stop.")
        
        try:
            while True:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
        except KeyboardInterrupt:
            logger.info("\n⏹️ Auto updater stopped by user")

def main():
    """Main function"""
    import sys
    
    updater = AutoWeatherUpdater()
    
    if len(sys.argv) > 1 and sys.argv[1] == '--once':
        # Run once and exit
        updater.run_once()
    else:
        # Run continuously (default)
        updater.run_continuous(interval_minutes=60)  # Update every hour

if __name__ == "__main__":
    main()




