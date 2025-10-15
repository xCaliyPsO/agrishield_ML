#!/usr/bin/env python3
"""
Test the pest forecast API endpoints
"""

import requests
import json

def test_forecast_api():
    """Test pest forecast API endpoints"""
    print("🌾 Testing Pest Forecast API")
    print("=" * 40)
    
    base_url = "http://localhost/Proto1/pest_forecast_api.php"
    
    # Test current forecast
    print("\n📡 Testing Current Forecast...")
    try:
        response = requests.get(f"{base_url}?action=current", timeout=10)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   ✅ Current forecast working!")
            print(f"   📊 Status: {data.get('status', 'unknown')}")
            if 'daily_forecasts' in data:
                print(f"   📅 Forecast days: {len(data['daily_forecasts'])}")
        else:
            print(f"   ❌ Error: {response.text}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    # Test risk assessment
    print("\n📡 Testing Risk Assessment...")
    try:
        response = requests.get(f"{base_url}?action=risk-assessment", timeout=10)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   ✅ Risk assessment working!")
            if 'risk_assessment' in data:
                risk = data['risk_assessment']
                print(f"   ⚠️ Overall Risk: {risk.get('overall_risk', 'unknown')}")
        else:
            print(f"   ❌ Error: {response.text}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")
    
    # Test forecast generation
    print("\n📡 Testing Forecast Generation...")
    try:
        response = requests.get(f"{base_url}?action=generate", timeout=30)
        print(f"   Status: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            print("   ✅ Forecast generation working!")
            print(f"   📊 Status: {data.get('status', 'unknown')}")
        else:
            print(f"   ❌ Error: {response.text}")
    except Exception as e:
        print(f"   ❌ Request failed: {e}")

if __name__ == "__main__":
    test_forecast_api()





