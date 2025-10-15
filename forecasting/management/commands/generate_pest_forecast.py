"""
Django management command to generate pest forecasts
Integrates the existing forecasting engine
"""
import sys
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Generate pest forecast using weather data and ML models'

    def add_arguments(self, parser):
        parser.add_argument(
            '--days',
            type=int,
            default=7,
            help='Number of days to forecast (default: 7)'
        )

    def handle(self, *args, **options):
        days = options['days']
        
        self.stdout.write(self.style.SUCCESS('🌾 AgriShield Pest Forecasting Engine'))
        self.stdout.write('=' * 50)
        
        try:
            # Import the forecasting engine
            engine_path = Path(settings.BASE_DIR) / 'pest_forecasting_system' / 'engines'
            sys.path.insert(0, str(engine_path))
            
            from pest_forecasting_engine import PestForecastingEngine
            
            # Initialize and run forecasting
            engine = PestForecastingEngine()
            
            self.stdout.write('Training models...')
            engine.train_models()
            
            self.stdout.write(f'Generating {days}-day forecast...')
            forecast = engine.generate_forecast(days)
            
            if 'error' in forecast:
                self.stdout.write(self.style.ERROR(f"❌ Error: {forecast['error']}"))
                return
            
            # Display results
            self.stdout.write(self.style.SUCCESS(f"\n📊 Pest Forecast Generated: {forecast['generated_at']}"))
            self.stdout.write(f"📅 Forecast Period: {forecast['forecast_days']} days")
            
            for day in forecast['daily_forecasts']:
                self.stdout.write(f"\n📅 {day['date']}:")
                self.stdout.write(f"   🌡️ Temperature: {day['weather']['temperature']:.1f}°C")
                self.stdout.write(f"   💧 Humidity: {day['weather']['humidity']:.1f}%")
                self.stdout.write(f"   🌧️ Rainfall: {day['weather']['rainfall']:.1f}mm")
                self.stdout.write(f"   ⚠️ Overall Risk: {day['overall_risk']['level'].upper()} ({day['overall_risk']['score']})")
                
                self.stdout.write("   🐛 Pest Risks:")
                for pest, risk in day['pest_risks'].items():
                    self.stdout.write(f"      - {pest}: {risk['risk_level']} ({risk['risk_score']})")
                
                if day['recommendations']:
                    self.stdout.write("   💡 Recommendations:")
                    for rec in day['recommendations'][:3]:
                        self.stdout.write(f"      • {rec}")
            
            # Save to database
            engine.save_forecast_to_database(forecast)
            
            self.stdout.write(self.style.SUCCESS(f"\n✅ Forecast complete! Data saved to database."))
            self.stdout.write("📊 Use the API endpoints to access forecast data.")
            
        except ImportError as e:
            self.stdout.write(self.style.ERROR(f"❌ Failed to import forecasting engine: {e}"))
            self.stdout.write("Make sure the pest_forecasting_system is in the project directory.")
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error generating forecast: {e}"))
            import traceback
            traceback.print_exc()

