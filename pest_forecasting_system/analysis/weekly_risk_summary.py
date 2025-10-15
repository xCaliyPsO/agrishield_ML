#!/usr/bin/env python3
"""
Weekly Risk Summary Generator for AgriShield
Analyzes pest detection data and generates SMS-friendly summaries
"""

import pymysql
import json
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class WeeklyRiskSummaryGenerator:
    """Generates weekly pest risk summaries for farmers"""
    
    def __init__(self):
        self.db_config = {
            'host': 'localhost',
            'user': 'root',
            'password': '',
            'database': 'asdb',
            'charset': 'utf8mb4'
        }
        
        # Pest severity weights (for overall risk calculation)
        self.pest_weights = {
            'green_leaf_hopper': 2.0,  # Highest - virus vector
            'brown_plant_hopper': 1.5,  # High - rapid damage
            'black_bug': 1.2,           # Moderate
            'rice_bug': 1.0             # Standard
        }
        
        # Infestation level thresholds
        self.thresholds = {
            'safe': 2,
            'low': 5,
            'moderate': 10,
            'high': 20
        }
    
    def get_weekly_pest_data(self) -> List[Dict]:
        """Get pest detection data from the past 7 days"""
        try:
            connection = pymysql.connect(**self.db_config)
            
            query = """
            SELECT 
                DATE(created_at) as detection_date,
                device_id,
                parcel_ref,
                classification_json,
                created_at
            FROM images_inbox 
            WHERE created_at >= DATE_SUB(NOW(), INTERVAL 7 DAY)
            AND classification_json IS NOT NULL 
            AND classification_json != ''
            ORDER BY created_at DESC
            """
            
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            cursor.execute(query)
            results = cursor.fetchall()
            connection.close()
            
            return results
            
        except Exception as e:
            logger.error(f"Error getting weekly pest data: {e}")
            return []
    
    def parse_pest_counts(self, classification_json: str) -> Dict:
        """Parse pest counts from classification JSON"""
        try:
            data = json.loads(classification_json)
            
            if 'pest_counts' in data:
                return data['pest_counts']
            
            # Alternative format: count detections
            pest_counts = {
                'rice_bug': 0,
                'green_leaf_hopper': 0,
                'black_bug': 0,
                'brown_plant_hopper': 0
            }
            
            if 'detections' in data:
                for detection in data['detections']:
                    pest_type = detection.get('class', '').lower().replace(' ', '_')
                    if pest_type in pest_counts:
                        pest_counts[pest_type] += 1
            
            return pest_counts
            
        except Exception as e:
            logger.error(f"Error parsing classification JSON: {e}")
            return {}
    
    def calculate_risk_level(self, pest_counts: Dict) -> Tuple[str, int]:
        """
        Calculate overall risk level based on weighted pest counts
        Returns: (risk_level, weighted_score)
        """
        # Calculate weighted score
        weighted_score = 0
        for pest_type, count in pest_counts.items():
            weight = self.pest_weights.get(pest_type, 1.0)
            weighted_score += count * weight
        
        weighted_score = int(weighted_score)
        
        # Determine risk level
        if weighted_score <= self.thresholds['safe']:
            risk_level = 'SAFE'
        elif weighted_score <= self.thresholds['low']:
            risk_level = 'LOW'
        elif weighted_score <= self.thresholds['moderate']:
            risk_level = 'MODERATE'
        elif weighted_score <= self.thresholds['high']:
            risk_level = 'HIGH'
        else:
            risk_level = 'CRITICAL'
        
        return risk_level, weighted_score
    
    def get_dominant_pest(self, pest_counts: Dict) -> str:
        """Get the most detected pest type"""
        if not pest_counts:
            return 'None'
        
        max_pest = max(pest_counts.items(), key=lambda x: x[1])
        if max_pest[1] > 0:
            return max_pest[0].replace('_', ' ').title()
        return 'None'
    
    def generate_area_summary(self) -> Dict:
        """Generate summary of pest activity across all monitored areas"""
        pest_data = self.get_weekly_pest_data()
        
        if not pest_data:
            return {
                'total_detections': 0,
                'devices_monitored': 0,
                'risk_level': 'UNKNOWN',
                'dominant_pest': 'None',
                'pest_totals': {},
                'high_risk_areas': 0
            }
        
        # Aggregate data
        total_pests = {
            'rice_bug': 0,
            'green_leaf_hopper': 0,
            'black_bug': 0,
            'brown_plant_hopper': 0
        }
        
        devices = set()
        high_risk_count = 0
        total_detections = 0
        
        for record in pest_data:
            devices.add(record['device_id'])
            pest_counts = self.parse_pest_counts(record['classification_json'])
            
            # Aggregate pest counts
            for pest_type, count in pest_counts.items():
                if pest_type in total_pests:
                    total_pests[pest_type] += count
                    total_detections += count
            
            # Check if this is a high-risk detection
            risk_level, _ = self.calculate_risk_level(pest_counts)
            if risk_level in ['HIGH', 'CRITICAL']:
                high_risk_count += 1
        
        # Calculate overall area risk
        overall_risk, risk_score = self.calculate_risk_level(total_pests)
        dominant_pest = self.get_dominant_pest(total_pests)
        
        return {
            'total_detections': total_detections,
            'devices_monitored': len(devices),
            'risk_level': overall_risk,
            'risk_score': risk_score,
            'dominant_pest': dominant_pest,
            'pest_totals': total_pests,
            'high_risk_areas': high_risk_count,
            'detection_count': len(pest_data)
        }
    
    def get_weekly_forecast(self) -> Dict:
        """Get pest forecast for the upcoming week from pest_forecasts table"""
        try:
            connection = pymysql.connect(**self.db_config)
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            
            # Get all forecasts for the next 7 days
            query = """
            SELECT 
                forecast_date,
                pest_type,
                risk_level,
                risk_score,
                weather_temperature,
                weather_humidity
            FROM pest_forecasts
            WHERE forecast_date >= CURDATE()
            AND forecast_date <= DATE_ADD(CURDATE(), INTERVAL 7 DAY)
            ORDER BY forecast_date ASC, risk_score DESC
            """
            
            cursor.execute(query)
            forecasts = cursor.fetchall()
            connection.close()
            
            if not forecasts:
                return None
            
            # Calculate weekly statistics (like pest_forecast_dashboard.php)
            forecasts_by_date = {}
            for forecast in forecasts:
                date = str(forecast['forecast_date'])
                if date not in forecasts_by_date:
                    forecasts_by_date[date] = []
                forecasts_by_date[date].append(forecast)
            
            # Calculate risk days
            high_risk_days = 0
            medium_risk_days = 0
            low_risk_days = 0
            high_risk_pests = set()
            
            for date, day_forecasts in forecasts_by_date.items():
                # Calculate average risk for the day
                avg_risk = sum(f['risk_score'] for f in day_forecasts) / len(day_forecasts)
                
                if avg_risk >= 0.7:
                    high_risk_days += 1
                    # Collect high risk pests
                    for f in day_forecasts:
                        if f['risk_level'] == 'high':
                            high_risk_pests.add(f['pest_type'])
                elif avg_risk >= 0.4:
                    medium_risk_days += 1
                else:
                    low_risk_days += 1
            
            # Determine overall week risk (same logic as dashboard)
            total_days = len(forecasts_by_date)
            overall_week_risk = 'medium'
            if high_risk_days >= 4:
                overall_week_risk = 'high'
            elif high_risk_days <= 1 and medium_risk_days <= 2:
                overall_week_risk = 'low'
            
            # Get dominant high-risk pest
            dominant_pest = None
            if high_risk_pests:
                # Get the pest with highest risk score
                high_risk_forecast = max(
                    [f for f in forecasts if f['risk_level'] == 'high'],
                    key=lambda x: x['risk_score'],
                    default=None
                )
                if high_risk_forecast:
                    dominant_pest = high_risk_forecast['pest_type'].replace('_', ' ').title()
            
            return {
                'overall_risk': overall_week_risk.upper(),
                'high_risk_days': high_risk_days,
                'medium_risk_days': medium_risk_days,
                'low_risk_days': low_risk_days,
                'total_forecast_days': total_days,
                'high_risk_pests': list(high_risk_pests),
                'dominant_pest': dominant_pest,
                'has_forecast': True
            }
                
        except Exception as e:
            logger.error(f"Error getting forecast: {e}")
            return None
    
    def generate_sms_message(self, summary: Dict) -> str:
        """
        Generate SMS-friendly message based on historical data AND forecasts
        (max 160 chars for single SMS)
        """
        risk_level = summary['risk_level']
        total = summary['total_detections']
        dominant = summary['dominant_pest']
        high_risk = summary['high_risk_areas']
        
        # Get forecast data
        forecast = self.get_weekly_forecast()
        
        # Risk emoji
        risk_emoji = {
            'SAFE': '✅',
            'LOW': '⚠️',
            'MODERATE': '🟠',
            'HIGH': '🚨',
            'CRITICAL': '🔴'
        }.get(risk_level, 'ℹ️')
        
        # If we have forecast data, use it to enhance the message
        if forecast and forecast['has_forecast']:
            forecast_risk = forecast['overall_risk']
            forecast_emoji = {
                'HIGH': '🚨',
                'MEDIUM': '⚠️',
                'LOW': '✅'
            }.get(forecast_risk, 'ℹ️')
            
            # Build message with forecast
            if total == 0:
                # No current detections but check forecast
                message = f"{risk_emoji} AgriShield Weekly Report:\n"
                message += f"Current: SAFE (No pests)\n"
                message += f"Next Week: {forecast_emoji} {forecast_risk} RISK\n"
                
                if forecast_risk == 'HIGH':
                    message += f"⚠️ {forecast['high_risk_days']} high-risk days ahead\n"
                    if forecast['dominant_pest']:
                        message += f"Watch for: {forecast['dominant_pest']}\n"
                    message += "ACTION: Increase monitoring"
                else:
                    message += "ACTION: Continue monitoring"
            else:
                # Have current detections
                message = f"{risk_emoji} AgriShield Weekly Alert:\n"
                message += f"Current: {risk_level} ({total} pests)\n"
                message += f"Next Week: {forecast_emoji} {forecast_risk}\n"
                
                if high_risk > 0:
                    message += f"⚠️ {high_risk} high-risk areas\n"
                
                # Action based on current AND forecast
                if risk_level in ['CRITICAL', 'HIGH'] or forecast_risk == 'HIGH':
                    message += "ACTION: Treat IMMEDIATELY"
                elif risk_level == 'MODERATE' or forecast_risk == 'MEDIUM':
                    message += "ACTION: Prepare treatment"
                else:
                    message += "ACTION: Monitor closely"
        else:
            # No forecast data, use historical only
            if total == 0:
                return f"{risk_emoji} AgriShield Weekly Update: SAFE - No pests detected this week. Continue monitoring. Stay vigilant!"
            
            message = f"{risk_emoji} AgriShield Weekly Alert:\n"
            message += f"Risk: {risk_level}\n"
            message += f"Pests Detected: {total}\n"
            message += f"Top Threat: {dominant}\n"
            
            if high_risk > 0:
                message += f"⚠️ {high_risk} high-risk detection(s)\n"
            
            # Add action recommendation
            if risk_level == 'CRITICAL':
                message += "ACTION: Treat fields IMMEDIATELY!"
            elif risk_level == 'HIGH':
                message += "ACTION: Treat within 24-48 hours"
            elif risk_level == 'MODERATE':
                message += "ACTION: Prepare treatment plan"
            elif risk_level == 'LOW':
                message += "ACTION: Monitor daily"
            else:
                message += "Continue regular monitoring"
        
        return message
    
    def generate_detailed_message(self, summary: Dict) -> str:
        """Generate detailed multi-SMS message with forecast integration"""
        risk_level = summary['risk_level']
        pest_totals = summary['pest_totals']
        
        message = f"📊 AGRISHIELD WEEKLY SUMMARY\n"
        message += f"Period: {(datetime.now() - timedelta(days=7)).strftime('%b %d')} - {datetime.now().strftime('%b %d')}\n\n"
        
        # CURRENT STATUS (from historical detections)
        message += f"📍 CURRENT STATUS:\n"
        message += f"Risk Level: {risk_level}\n"
        message += f"Total Detections: {summary['total_detections']}\n"
        message += f"Devices Monitored: {summary['devices_monitored']}\n"
        message += f"High-Risk Areas: {summary['high_risk_areas']}\n\n"
        
        if summary['total_detections'] > 0:
            message += "🐛 PESTS DETECTED:\n"
            for pest_type, count in pest_totals.items():
                if count > 0:
                    pest_name = pest_type.replace('_', ' ').title()
                    message += f"• {pest_name}: {count}\n"
            message += "\n"
        
        # FORECAST (from pest_forecasts table - like dashboard)
        forecast = self.get_weekly_forecast()
        if forecast and forecast['has_forecast']:
            message += f"🔮 NEXT 7 DAYS FORECAST:\n"
            message += f"Overall Risk: {forecast['overall_risk']}\n"
            message += f"High Risk Days: {forecast['high_risk_days']}\n"
            message += f"Medium Risk Days: {forecast['medium_risk_days']}\n"
            message += f"Low Risk Days: {forecast['low_risk_days']}\n"
            
            if forecast['high_risk_pests']:
                message += f"\nHigh-Risk Pests:\n"
                for pest in forecast['high_risk_pests']:
                    pest_name = pest.replace('_', ' ').title()
                    message += f"• {pest_name}\n"
            message += "\n"
        
        # RECOMMENDATIONS (based on both current and forecast)
        message += f"💡 RECOMMENDATIONS:\n"
        
        if forecast and forecast['has_forecast']:
            # Recommendations based on forecast
            if forecast['overall_risk'] == 'HIGH' or risk_level in ['HIGH', 'CRITICAL']:
                message += "• HIGH RISK - Apply treatment immediately\n"
                message += "• Inspect all fields daily\n"
                message += "• Prepare pesticides and equipment\n"
            elif forecast['overall_risk'] == 'MEDIUM' or risk_level == 'MODERATE':
                message += "• MEDIUM RISK - Increase monitoring\n"
                message += "• Prepare treatment plan\n"
                message += "• Watch for early symptoms\n"
            else:
                message += "• LOW RISK - Continue regular monitoring\n"
                message += "• Check fields 2-3 times weekly\n"
                message += "• Maintain field sanitation\n"
        else:
            # Fallback recommendations without forecast
            if risk_level in ['HIGH', 'CRITICAL']:
                message += "• Apply pesticide treatment immediately\n"
                message += "• Inspect all fields thoroughly\n"
                message += "• Contact agricultural office if needed\n"
            elif risk_level == 'MODERATE':
                message += "• Prepare treatment plan\n"
                message += "• Increase monitoring frequency\n"
                message += "• Watch for symptoms\n"
            else:
                message += "• Continue regular monitoring\n"
                message += "• Check devices weekly\n"
                message += "• Report any unusual activity\n"
        
        message += f"\n📱 AgriShield Pest Monitoring\n"
        message += f"Report: {datetime.now().strftime('%Y-%m-%d %H:%M')}"
        
        return message
    
    def get_farmer_contacts(self) -> List[Dict]:
        """Get list of farmers with their contact information"""
        try:
            connection = pymysql.connect(**self.db_config)
            cursor = connection.cursor(pymysql.cursors.DictCursor)
            
            query = """
            SELECT 
                f.farm_id,
                f.Phone_Number as phone,
                p.Firstname as first_name,
                p.Surname as last_name,
                p.Middlename as middle_name,
                p.status as approval_status
            FROM farmer f
            LEFT JOIN profile p ON f.profile_id = p.profile_id
            WHERE f.Phone_Number IS NOT NULL 
            AND f.Phone_Number != ''
            AND p.status = 'approved'
            ORDER BY p.Surname, p.Firstname
            """
            
            cursor.execute(query)
            farmers = cursor.fetchall()
            connection.close()
            
            # Format results
            contacts = []
            for farmer in farmers:
                name = f"{farmer['first_name']} {farmer['last_name']}"
                contacts.append({
                    'farmer_id': farmer['farm_id'],
                    'phone': farmer['phone'],
                    'name': name,
                    'status': farmer.get('approval_status', 'unknown')
                })
            
            logger.info(f"Retrieved {len(contacts)} approved farmer contacts")
            return contacts
            
        except Exception as e:
            logger.error(f"Error getting farmer contacts: {e}")
            return []
    
    def generate_and_display_summary(self) -> Dict:
        """Generate summary and display it (for testing/preview)"""
        print("\n" + "="*60)
        print("📊 AGRISHIELD - WEEKLY RISK SUMMARY")
        print("="*60)
        
        summary = self.generate_area_summary()
        
        print(f"\n📅 Report Period: Last 7 Days")
        print(f"🕒 Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"\n{'─'*60}")
        
        print(f"\n🎯 OVERALL RISK LEVEL: {summary['risk_level']}")
        print(f"   Risk Score: {summary.get('risk_score', 0)}")
        print(f"\n📊 DETECTION STATISTICS:")
        print(f"   • Total Pests Detected: {summary['total_detections']}")
        print(f"   • Devices Monitored: {summary['devices_monitored']}")
        print(f"   • Detection Events: {summary['detection_count']}")
        print(f"   • High-Risk Detections: {summary['high_risk_areas']}")
        
        if summary['total_detections'] > 0:
            print(f"\n🐛 PEST BREAKDOWN:")
            for pest_type, count in summary['pest_totals'].items():
                if count > 0:
                    pest_name = pest_type.replace('_', ' ').title()
                    print(f"   • {pest_name}: {count}")
            
            print(f"\n⚠️ DOMINANT THREAT: {summary['dominant_pest']}")
        
        # Show forecast (from pest_forecasts table - like dashboard)
        forecast = self.get_weekly_forecast()
        if forecast and forecast['has_forecast']:
            print(f"\n🔮 UPCOMING WEEK FORECAST (Next 7 Days):")
            print(f"   Overall Risk: {forecast['overall_risk']}")
            print(f"   📊 Risk Day Breakdown:")
            print(f"      • High Risk Days: {forecast['high_risk_days']}")
            print(f"      • Medium Risk Days: {forecast['medium_risk_days']}")
            print(f"      • Low Risk Days: {forecast['low_risk_days']}")
            print(f"   Total Forecast Days: {forecast['total_forecast_days']}")
            
            if forecast['high_risk_pests']:
                print(f"\n   ⚠️ High-Risk Pests to Watch:")
                for pest in forecast['high_risk_pests']:
                    pest_name = pest.replace('_', ' ').title()
                    print(f"      • {pest_name}")
            
            if forecast['dominant_pest']:
                print(f"\n   🎯 Dominant Threat: {forecast['dominant_pest']}")
        else:
            print(f"\n🔮 UPCOMING WEEK FORECAST:")
            print(f"   ⚠️ No forecast data available")
            print(f"   Generate forecast in dashboard first")
        
        print(f"\n{'─'*60}")
        print("\n📱 SMS MESSAGES:\n")
        
        # Short message
        print("SHORT MESSAGE (Single SMS):")
        print("─" * 60)
        short_msg = self.generate_sms_message(summary)
        print(short_msg)
        print(f"Length: {len(short_msg)} characters")
        
        # Detailed message
        print("\n" + "─" * 60)
        print("DETAILED MESSAGE (Multi-SMS):")
        print("─" * 60)
        detailed_msg = self.generate_detailed_message(summary)
        print(detailed_msg)
        print(f"Length: {len(detailed_msg)} characters")
        print(f"Estimated SMS count: {(len(detailed_msg) // 160) + 1}")
        
        print("\n" + "="*60)
        
        # Get farmer count
        farmers = self.get_farmer_contacts()
        print(f"\n👨‍🌾 RECIPIENTS: {len(farmers)} approved farmers")
        print(f"   ✅ Only approved farmers will receive SMS")
        print(f"   ℹ️ Pending/rejected farmers are excluded")
        
        return {
            'summary': summary,
            'short_message': short_msg,
            'detailed_message': detailed_msg,
            'recipient_count': len(farmers),
            'farmers': farmers
        }


def main():
    """Main function to generate and preview weekly summary"""
    generator = WeeklyRiskSummaryGenerator()
    result = generator.generate_and_display_summary()
    
    print("\n✅ Weekly summary generated successfully!")
    print("\n💡 To send SMS blast:")
    print("   Run: python sms_blast_sender.py")


if __name__ == "__main__":
    main()

