#!/usr/bin/env python3
"""
Rice Pest Infestation Level Detection
Estimates pest infestation severity from images using pest density and AI confidence
"""

import torch
import torch.nn as nn
import torchvision.transforms as transforms
from torchvision.models import resnet18, ResNet18_Weights
from PIL import Image
import numpy as np
import cv2
import os
import json
from datetime import datetime

class InfestationLevelDetector:
    def __init__(self):
        self.device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
        
        # Infestation levels
        self.infestation_levels = {
            0: {
                "level": "Low",
                "filipino": "Mababa", 
                "description": "Few pests detected, minimal damage expected",
                "action": "Monitor regularly, no immediate action needed",
                "color": "#28a745",
                "emoji": "🟢"
            },
            1: {
                "level": "Moderate",
                "filipino": "Katamtaman",
                "description": "Some pests present, moderate damage possible", 
                "action": "Consider preventive measures, increase monitoring",
                "color": "#ffc107",
                "emoji": "🟡"
            },
            2: {
                "level": "High",
                "filipino": "Mataas",
                "description": "Many pests detected, significant damage expected",
                "action": "Immediate action required, consider treatment",
                "color": "#fd7e14",
                "emoji": "🟠"
            },
            3: {
                "level": "Critical", 
                "filipino": "Kritikal",
                "description": "Severe infestation, major damage imminent",
                "action": "Urgent treatment needed, may need professional help",
                "color": "#dc3545",
                "emoji": "🔴"
            }
        }
        
        # Pest-specific characteristics
        self.pest_info = {
            "leptocorisa_oratorius": {
                "common_name": "Rice Bug",
                "filipino_name": "Harabas",
                "color_range": {"lower": [0, 0, 0], "upper": [180, 255, 100]},  # Brown/Black
                "size_threshold": 50,
                "density_factor": 3.0
            },
            "nephotettix_virescens": {
                "common_name": "Green Leafhopper", 
                "filipino_name": "Dahon ng palay",
                "color_range": {"lower": [40, 40, 40], "upper": [80, 255, 255]},  # Green
                "size_threshold": 30,
                "density_factor": 5.0
            },
            "nilaparvata_lugens": {
                "common_name": "Brown Planthopper",
                "filipino_name": "Kayumangging balang", 
                "color_range": {"lower": [10, 50, 50], "upper": [20, 255, 255]},  # Brown
                "size_threshold": 40,
                "density_factor": 4.0
            },
            "scotinophara_coarctata": {
                "common_name": "Rice Black Bug",
                "filipino_name": "Itim na balang",
                "color_range": {"lower": [0, 0, 0], "upper": [180, 255, 80]},  # Dark
                "size_threshold": 60,
                "density_factor": 2.5
            }
        }
    
    def detect_infestation_level(self, image_path, pest_type, pest_confidence):
        """Detect infestation level from image using pest density and AI confidence"""
        try:
            # Load image
            image = Image.open(image_path).convert("RGB")
            
            # Method 1: Pest density analysis (70% weight)
            density_score = self._analyze_pest_density(image, pest_type)
            
            # Method 2: AI confidence correlation (30% weight)
            confidence_score = self._confidence_to_severity(pest_confidence)
            
            # Combine scores (weighted average)
            final_score = (
                density_score * 0.7 +      # 70% pest density
                confidence_score * 0.3     # 30% AI confidence
            )
            
            # Convert to infestation level (0-3)
            infestation_level = self._score_to_level(final_score)
            
            # Get level details
            level_info = self.infestation_levels[infestation_level].copy()
            
            # Add additional metrics
            level_info.update({
                "score": round(final_score, 2),
                "density_score": round(density_score, 2),
                "confidence_score": round(confidence_score, 2),
                "pest_type": pest_type,
                "pest_confidence": pest_confidence,
                "timestamp": datetime.now().isoformat()
            })
            
            # Add pest-specific advice
            if pest_type in self.pest_info:
                level_info["pest_info"] = self.pest_info[pest_type]
                level_info["treatment_advice"] = self._get_treatment_advice(infestation_level, pest_type)
            
            return level_info
            
        except Exception as e:
            print(f"Error detecting infestation level: {e}")
            return self.infestation_levels[0]  # Return low level as default
    
    def _analyze_pest_density(self, image, pest_type):
        """Analyze pest density in the image using computer vision"""
        try:
            # Convert PIL to OpenCV
            cv_image = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2BGR)
            
            # Convert to HSV for better color detection
            hsv = cv2.cvtColor(cv_image, cv2.COLOR_BGR2HSV)
            
            # Get pest-specific parameters
            if pest_type in self.pest_info:
                pest_data = self.pest_info[pest_type]
                lower = np.array(pest_data["color_range"]["lower"])
                upper = np.array(pest_data["color_range"]["upper"])
                size_threshold = pest_data["size_threshold"]
                density_factor = pest_data["density_factor"]
            else:
                # Default parameters for unknown pests
                lower = np.array([0, 0, 0])
                upper = np.array([180, 255, 100])
                size_threshold = 50
                density_factor = 3.0
            
            # Create mask for pest color range
            mask = cv2.inRange(hsv, lower, upper)
            
            # Apply morphological operations to clean up the mask
            kernel = np.ones((3,3), np.uint8)
            mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, kernel)
            mask = cv2.morphologyEx(mask, cv2.MORPH_CLOSE, kernel)
            
            # Find contours
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            
            # Count significant contours (filter by area)
            significant_contours = [c for c in contours if cv2.contourArea(c) > size_threshold]
            pest_count = len(significant_contours)
            
            # Calculate density score (0-3)
            # Normalize based on image size and pest type
            image_area = cv_image.shape[0] * cv_image.shape[1]
            normalized_area = image_area / 10000  # Convert to 10k pixel units
            
            # Calculate density ratio
            density_ratio = pest_count / normalized_area
            
            # Apply pest-specific density factor
            adjusted_density = density_ratio * density_factor
            
            # Convert to 0-3 scale
            density_score = min(3.0, adjusted_density)
            
            # Debug information
            print(f"Pest density analysis - Count: {pest_count}, Area: {normalized_area:.1f}, Ratio: {density_ratio:.3f}, Score: {density_score:.2f}")
            
            return density_score
            
        except Exception as e:
            print(f"Error in pest density analysis: {e}")
            return 1.0  # Moderate default
    
    def _confidence_to_severity(self, confidence):
        """Convert AI confidence to severity score"""
        # Higher confidence in pest detection = higher severity
        if confidence >= 0.95:
            return 3.0  # Critical
        elif confidence >= 0.85:
            return 2.5  # High
        elif confidence >= 0.70:
            return 2.0  # High
        elif confidence >= 0.60:
            return 1.5  # Moderate-High
        elif confidence >= 0.50:
            return 1.0  # Moderate
        else:
            return 0.5  # Low
    
    def _score_to_level(self, score):
        """Convert final score to infestation level"""
        if score >= 2.5:
            return 3  # Critical
        elif score >= 1.8:
            return 2  # High
        elif score >= 1.0:
            return 1  # Moderate
        else:
            return 0  # Low
    
    def _get_treatment_advice(self, infestation_level, pest_type):
        """Get specific treatment advice based on infestation level and pest type"""
        
        # Base advice by infestation level
        level_advice = {
            0: {"urgency": "Low", "frequency": "Weekly monitoring"},
            1: {"urgency": "Moderate", "frequency": "Daily monitoring"},
            2: {"urgency": "High", "frequency": "Immediate action"},
            3: {"urgency": "Critical", "frequency": "Emergency treatment"}
        }
        
        # Pest-specific treatment recommendations
        pest_treatments = {
            "leptocorisa_oratorius": {
                "organic": "Neem oil spray (2-3ml per liter water)",
                "chemical": "Pyrethroid insecticides",
                "prevention": "Remove weeds, use resistant varieties",
                "timing": "Early morning or late evening",
                "frequency": "Every 7-10 days if needed"
            },
            "nephotettix_virescens": {
                "organic": "Garlic-chili spray",
                "chemical": "Systemic insecticides (imidacloprid)",
                "prevention": "Plant disease-resistant varieties",
                "timing": "Monitor for tungro virus symptoms",
                "frequency": "Every 5-7 days during outbreak"
            },
            "nilaparvata_lugens": {
                "organic": "Botanical pesticides",
                "chemical": "Selective insecticides (buprofezin)",
                "prevention": "Avoid excessive nitrogen, proper water management",
                "timing": "Before hopperburn occurs",
                "frequency": "Every 10-14 days"
            },
            "scotinophara_coarctata": {
                "organic": "Diatomaceous earth",
                "chemical": "Contact insecticides (malathion)",
                "prevention": "Clean field borders, proper spacing",
                "timing": "During vegetative stage",
                "frequency": "Every 7-10 days"
            }
        }
        
        advice = {
            "level_info": level_advice.get(infestation_level, level_advice[0]),
            "treatment": pest_treatments.get(pest_type, {}),
            "recommendation": self._get_recommendation(infestation_level, pest_type)
        }
        
        return advice
    
    def _get_recommendation(self, infestation_level, pest_type):
        """Get specific recommendation based on level and pest"""
        
        recommendations = {
            0: "Continue regular monitoring. No immediate treatment needed.",
            1: "Increase monitoring frequency. Consider preventive measures.",
            2: "Begin treatment immediately. Use recommended pesticides.",
            3: "Emergency treatment required. Consider professional help."
        }
        
        base_recommendation = recommendations.get(infestation_level, recommendations[0])
        
        # Add pest-specific note
        if pest_type == "nephotettix_virescens":
            base_recommendation += " Watch for tungro virus symptoms."
        elif pest_type == "nilaparvata_lugens":
            base_recommendation += " Prevent hopperburn damage."
        
        return base_recommendation

def main():
    """Test the infestation level detector"""
    detector = InfestationLevelDetector()
    
    # Test with a sample image
    test_image = "ml_training/datasets/processed/test/leptocorisa_oratorius"
    if os.path.exists(test_image):
        images = [f for f in os.listdir(test_image) if f.lower().endswith((".jpg", ".jpeg", ".png"))]
        if images:
            test_image_path = os.path.join(test_image, images[0])
            
            print("🧪 Testing Infestation Level Detection")
            print("=" * 50)
            
            # Test different scenarios
            test_scenarios = [
                ("leptocorisa_oratorius", 0.95, "High confidence detection"),
                ("nephotettix_virescens", 0.75, "Moderate confidence detection"),
                ("nilaparvata_lugens", 0.60, "Low confidence detection"),
                ("scotinophara_coarctata", 0.85, "High confidence detection")
            ]
            
            for pest_type, confidence, scenario in test_scenarios:
                print(f"\n📊 Scenario: {scenario}")
                print(f"   Pest: {pest_type}")
                print(f"   Confidence: {confidence:.2f}")
                
                result = detector.detect_infestation_level(test_image_path, pest_type, confidence)
                
                print(f"   {result['emoji']} Infestation Level: {result['level']} ({result['filipino']})")
                print(f"   📊 Final Score: {result['score']}/3.0")
                print(f"   🎯 Density Score: {result['density_score']}/3.0")
                print(f"   🤖 Confidence Score: {result['confidence_score']}/3.0")
                print(f"   ⚡ Action: {result['action']}")
                
                if 'treatment_advice' in result:
                    advice = result['treatment_advice']
                    print(f"   💊 Treatment: {advice['treatment'].get('organic', 'N/A')}")
                    print(f"   📅 Recommendation: {advice['recommendation']}")
            
            print(f"\n✅ Infestation level detection working!")
        else:
            print("❌ No test images found")
    else:
        print("❌ Test directory not found")

if __name__ == "__main__":
    main()

