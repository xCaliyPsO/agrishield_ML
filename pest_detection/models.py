"""
Models for pest detection system
"""
from django.db import models
from django.utils import timezone


class PestDetection(models.Model):
    """Record of pest detections"""
    image = models.ImageField(upload_to='pest_detections/')
    device_id = models.CharField(max_length=100, null=True, blank=True)
    parcel_ref = models.CharField(max_length=100, null=True, blank=True)
    
    # Detection results
    rice_bug_count = models.IntegerField(default=0)
    black_bug_count = models.IntegerField(default=0)
    brown_hopper_count = models.IntegerField(default=0)
    green_hopper_count = models.IntegerField(default=0)
    total_pests = models.IntegerField(default=0)
    
    # ML Model info
    model_version = models.CharField(max_length=50, default='best.pt')
    inference_time_ms = models.FloatField(null=True)
    confidence_avg = models.FloatField(null=True)
    
    # Detection metadata
    detection_json = models.TextField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True, db_index=True)
    
    class Meta:
        ordering = ['-created_at']
        
    def __str__(self):
        return f"Detection {self.id} - Total: {self.total_pests} pests"


class PestRecommendation(models.Model):
    """Pest-specific recommendations and information"""
    pest_name = models.CharField(max_length=100, unique=True)
    pesticide_recommendation = models.TextField()
    diseases = models.TextField(help_text='JSON array of diseases')
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        ordering = ['pest_name']
        
    def __str__(self):
        return self.pest_name
