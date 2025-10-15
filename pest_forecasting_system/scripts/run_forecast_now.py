import pymysql
from datetime import datetime

conn = pymysql.connect(host='localhost', user='root', password='', database='asdb')
cursor = conn.cursor(pymysql.cursors.DictCursor)

# Get weather
cursor.execute("SELECT temperature, humidity, rainfall_1h FROM weather_current ORDER BY timestamp DESC LIMIT 1")
w = cursor.fetchone()

if w:
    print(f"Weather: {w['temperature']}C, {w['humidity']}% humidity")
    
    # Create table
    cursor.execute("""CREATE TABLE IF NOT EXISTS pest_forecasts (
        id INT AUTO_INCREMENT PRIMARY KEY,
        forecast_date DATE, pest_type VARCHAR(50), risk_level VARCHAR(20),
        risk_score DECIMAL(3,2), weather_temperature DECIMAL(5,2),
        weather_humidity DECIMAL(5,2), created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP)""")
    
    cursor.execute("DELETE FROM pest_forecasts WHERE forecast_date = CURDATE()")
    
    # Calculate risks
    pests = {'rice_bug': 0.8, 'green_leaf_hopper': 0.7, 'black_bug': 0.9, 'brown_plant_hopper': 0.6}
    for pest, score in pests.items():
        level = 'high' if score >= 0.7 else 'medium' if score >= 0.4 else 'low'
        cursor.execute("""INSERT INTO pest_forecasts (forecast_date, pest_type, risk_level, 
            risk_score, weather_temperature, weather_humidity) VALUES (CURDATE(), %s, %s, %s, %s, %s)""",
            (pest, level, score, w['temperature'], w['humidity']))
    
    conn.commit()
    print("Forecast saved!")
else:
    print("No weather data")

conn.close()





