"""
Admin interface for pest detection models
"""
from django.contrib import admin
from .models import PestDetection, PestRecommendation


@admin.register(PestDetection)
class PestDetectionAdmin(admin.ModelAdmin):
    list_display = ['id', 'device_id', 'parcel_ref', 'total_pests', 'rice_bug_count', 
                    'black_bug_count', 'brown_hopper_count', 'green_hopper_count', 'created_at']
    list_filter = ['device_id', 'created_at']
    search_fields = ['device_id', 'parcel_ref']
    date_hierarchy = 'created_at'
    ordering = ['-created_at']
    readonly_fields = ['created_at', 'inference_time_ms']


@admin.register(PestRecommendation)
class PestRecommendationAdmin(admin.ModelAdmin):
    list_display = ['pest_name', 'created_at', 'updated_at']
    search_fields = ['pest_name']
    ordering = ['pest_name']
