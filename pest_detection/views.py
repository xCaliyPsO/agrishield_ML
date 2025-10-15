"""
Pest Detection API Views - Converted from Flask to Django
"""
import io
import os
import time
import json
from typing import Dict

from django.conf import settings
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from rest_framework.decorators import api_view
from rest_framework.response import Response
from rest_framework import status

from PIL import Image

# Lazy load YOLO model
_model = None


def get_model():
    """Lazy load YOLO model"""
    global _model
    if _model is None:
        try:
            from ultralytics import YOLO
            model_path = settings.ML_MODEL_PATH
            if not os.path.exists(model_path):
                raise FileNotFoundError(f"Model not found at {model_path}")
            _model = YOLO(str(model_path))
        except Exception as e:
            raise Exception(f"Failed to load YOLO model: {e}")
    return _model


@api_view(['GET'])
def health_check(request):
    """Health check endpoint"""
    return Response({
        'status': 'ok',
        'model': os.path.basename(str(settings.ML_MODEL_PATH)),
        'classes': settings.PEST_CLASS_NAMES,
    })


@api_view(['POST'])
def detect_pests(request):
    """
    Pest detection endpoint
    Accepts image upload and returns pest counts
    """
    # Check if image is provided
    if 'image' not in request.FILES:
        return Response(
            {'error': "missing file field 'image'"},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    image_file = request.FILES['image']
    
    if not image_file.name:
        return Response(
            {'error': 'empty filename'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Read and process image
        image_bytes = image_file.read()
        img = Image.open(io.BytesIO(image_bytes)).convert('RGB')
    except Exception as e:
        return Response(
            {'error': f'invalid image: {str(e)}'},
            status=status.HTTP_400_BAD_REQUEST
        )
    
    try:
        # Load model
        model = get_model()
        
        # Run inference
        t0 = time.time()
        results = model.predict(img, imgsz=512, conf=0.15, iou=0.50, device='cpu')
        inference_time = time.time() - t0
        
        # Get confidence thresholds
        class_conf_thresholds = settings.PEST_CONFIDENCE_THRESHOLDS.copy()
        
        # Optional: disable black-bug via query param
        if request.GET.get('disable_black') == '1':
            class_conf_thresholds['black-bug'] = 1.0
        
        # Aggregate counts with class-specific filtering
        counts = {name: 0 for name in settings.PEST_CLASS_NAMES}
        pred = results[0] if results else None
        
        if pred is not None and hasattr(pred, 'boxes') and pred.boxes is not None:
            boxes = pred.boxes
            try:
                num_boxes = len(boxes)
            except Exception:
                num_boxes = 0
                
            for i in range(num_boxes):
                try:
                    cls_idx = int(boxes.cls[i].item()) if hasattr(boxes.cls, 'shape') else int(boxes.cls.tolist()[i])
                    conf = float(boxes.conf[i].item()) if hasattr(boxes.conf, 'shape') else float(boxes.conf.tolist()[i])
                    
                    if 0 <= cls_idx < len(settings.PEST_CLASS_NAMES):
                        name = settings.PEST_CLASS_NAMES[cls_idx]
                        # Apply class-specific confidence filtering
                        if conf >= class_conf_thresholds.get(name, 0.25):
                            counts[name] += 1
                except Exception:
                    continue
        
        # Pesticide recommendations
        pesticide_recs = {
            "Rice_Bug": "Use lambda-cyhalothrin or beta-cyfluthrin per label; avoid spraying near harvest.",
            "green_hopper": "Imidacloprid or dinotefuran early; rotate MoA to avoid resistance.",
            "brown_hopper": "Buprofezin or pymetrozine; reduce nitrogen; avoid broad-spectrum pyrethroids.",
            "black-bug": "Carbaryl dust or fipronil bait at tillering; field sanitation recommended."
        }
        
        # Known diseases
        pest_diseases = {
            "Rice_Bug": [
                "Grain discoloration and shriveling (sucking damage)",
                "Reduced grain filling leading to yield loss"
            ],
            "green_hopper": [
                "Transmits rice tungro virus (RTV)",
                "Hopperburn under high populations"
            ],
            "brown_hopper": [
                "Hopperburn (sudden plant wilting)",
                "Can facilitate sooty mold via honeydew"
            ],
            "black-bug": [
                "Tillering stage damage (sucking), resulting in stunted growth",
                "White earheads in severe infestations"
            ]
        }
        
        # Filter to only detected pests
        recommendations = {k: v for k, v in pesticide_recs.items() if counts.get(k, 0) > 0}
        diseases = {k: pest_diseases.get(k, []) for k, v in counts.items() if v > 0}
        
        response_payload = {
            'status': 'success',
            'pest_counts': counts,
            'diseases': diseases,
            'recommendations': recommendations,
            'inference_time_ms': round(inference_time * 1000, 1),
            'model': os.path.basename(str(settings.ML_MODEL_PATH)),
        }
        
        # Optional debug mode
        if request.GET.get('debug') == '1' and results and results[0] and hasattr(results[0], 'boxes'):
            detections = []
            try:
                boxes = results[0].boxes
                for i in range(len(boxes)):
                    cls_idx = int(boxes.cls[i].item()) if hasattr(boxes.cls, 'shape') else int(boxes.cls.tolist()[i])
                    conf = float(boxes.conf[i].item()) if hasattr(boxes.conf, 'shape') else float(boxes.conf.tolist()[i])
                    name = settings.PEST_CLASS_NAMES[cls_idx] if 0 <= cls_idx < len(settings.PEST_CLASS_NAMES) else str(cls_idx)
                    detections.append({'class': name, 'conf': round(conf, 3)})
            except Exception:
                pass
            response_payload['detections'] = detections
        
        return Response(response_payload)
        
    except Exception as e:
        return Response(
            {'error': f'Detection failed: {str(e)}'},
            status=status.HTTP_500_INTERNAL_SERVER_ERROR
        )
