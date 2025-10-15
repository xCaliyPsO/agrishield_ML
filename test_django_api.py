"""
Test script for Django APIs
"""
import requests
import json


def test_health_check():
    """Test pest detection health endpoint"""
    print("Testing Pest Detection Health Check...")
    response = requests.get('http://localhost:8000/api/pest-detection/health/')
    print(f"Status: {response.status_code}")
    print(f"Response: {json.dumps(response.json(), indent=2)}")
    print()


def test_forecast_current():
    """Test current forecast endpoint"""
    print("Testing Current Forecast...")
    response = requests.get('http://localhost:8000/api/forecast/current/?days=7')
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data.get('status')}")
        print(f"Forecast Days: {data.get('forecast_days')}")
        print(f"Number of Daily Forecasts: {len(data.get('daily_forecasts', []))}")
    else:
        print(f"Response: {response.text}")
    print()


def test_risk_assessment():
    """Test risk assessment endpoint"""
    print("Testing Risk Assessment...")
    response = requests.get('http://localhost:8000/api/forecast/risk-assessment/')
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data.get('status')}")
        if 'risk_assessment' in data:
            print(f"Overall Risk: {data['risk_assessment'].get('overall_risk')}")
            print(f"Risk Score: {data['risk_assessment'].get('risk_score')}")
    else:
        print(f"Response: {response.text}")
    print()


def test_recommendations():
    """Test recommendations endpoint"""
    print("Testing Recommendations...")
    response = requests.get('http://localhost:8000/api/forecast/recommendations/')
    print(f"Status: {response.status_code}")
    if response.status_code == 200:
        data = response.json()
        print(f"Status: {data.get('status')}")
        print(f"Active Recommendations: {len(data.get('active_recommendations', []))}")
    else:
        print(f"Response: {response.text}")
    print()


if __name__ == '__main__':
    print("=" * 60)
    print("AgriShield Django API Tests")
    print("=" * 60)
    print()
    
    print("Note: Make sure the Django server is running:")
    print("  python manage.py runserver 0.0.0.0:8000")
    print()
    print("=" * 60)
    print()
    
    try:
        test_health_check()
        test_forecast_current()
        test_risk_assessment()
        test_recommendations()
        
        print("=" * 60)
        print("✅ All tests completed!")
        print("=" * 60)
        
    except requests.exceptions.ConnectionError:
        print("❌ Error: Could not connect to Django server.")
        print("   Make sure the server is running on http://localhost:8000")
    except Exception as e:
        print(f"❌ Error: {e}")

