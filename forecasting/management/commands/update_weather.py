"""
Django management command to update weather data
"""
import sys
from pathlib import Path
from django.core.management.base import BaseCommand
from django.conf import settings


class Command(BaseCommand):
    help = 'Update current weather data from API'

    def handle(self, *args, **options):
        self.stdout.write(self.style.SUCCESS('🌤️ Weather Update Service'))
        self.stdout.write('=' * 50)
        
        try:
            # Import weather updater
            weather_path = Path(settings.BASE_DIR) / 'pest_forecasting_system' / 'weather'
            sys.path.insert(0, str(weather_path))
            
            from update_weather_now import main as update_weather_main
            
            self.stdout.write('Fetching latest weather data...')
            update_weather_main()
            
            self.stdout.write(self.style.SUCCESS('✅ Weather data updated successfully!'))
            
        except ImportError as e:
            self.stdout.write(self.style.ERROR(f"❌ Failed to import weather updater: {e}"))
        except Exception as e:
            self.stdout.write(self.style.ERROR(f"❌ Error updating weather: {e}"))
            import traceback
            traceback.print_exc()

