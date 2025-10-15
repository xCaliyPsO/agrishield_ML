#!/usr/bin/env python3
"""
Lightweight Flask API for multi-pest detection and counting

Endpoints:
- GET /health → status check
- POST /detect (multipart form-data: image=<file>) → per-class counts

Loads YOLO model once at startup for fast inference.
"""

from __future__ import annotations

import io
import os
import time
from typing import Dict, Any

from flask import Flask, request, jsonify
from PIL import Image
from ultralytics import YOLO


app = Flask(__name__)


# === Configuration ===
# Path to the trained model weights (NEW v2.0 model - 99.5% mAP50!)
MODEL_PATH = os.path.join("datasets", "best.pt")

# Class names must match the dataset order used for training
CLASS_NAMES = [
    "Rice_Bug",        # id 0
    "black-bug",       # id 1
    "brown_hopper",    # id 2 (Brown Plant Hopper)
    "green_hopper",    # id 3 (Green Leaf Hopper)
]


def load_model() -> YOLO:
    if not os.path.exists(MODEL_PATH):
        raise FileNotFoundError(
            f"Model weights not found at {MODEL_PATH}. Ensure training completed and path is correct."
        )
    model = YOLO(MODEL_PATH)
    return model


# Model will be loaded lazily on first request
model = None


@app.get("/health")
def health() -> Any:
    return jsonify({
        "status": "ok",
        "model": os.path.basename(MODEL_PATH),
        "classes": CLASS_NAMES,
    })


def aggregate_counts(pred) -> Dict[str, int]:
    """Aggregate per-class counts from a single prediction result."""
    counts: Dict[str, int] = {name: 0 for name in CLASS_NAMES}
    if pred is None or pred.boxes is None:
        return counts
    cls_tensor = pred.boxes.cls
    if cls_tensor is None:
        return counts
    for c in cls_tensor.tolist():
        idx = int(c)
        if 0 <= idx < len(CLASS_NAMES):
            counts[CLASS_NAMES[idx]] += 1
    return counts


@app.post("/detect")
def detect() -> Any:
    global model
    if model is None:
        model = load_model()
    
    if "image" not in request.files:
        return jsonify({"error": "missing file field 'image'"}), 400

    file = request.files["image"]
    if file.filename == "":
        return jsonify({"error": "empty filename"}), 400

    try:
        image_bytes = file.read()
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception as e:
        return jsonify({"error": f"invalid image: {e}"}), 400

    t0 = time.time()
    # Run inference; use slightly higher NMS to suppress duplicates
    results = model.predict(img, imgsz=512, conf=0.15, iou=0.50, device="cpu")
    dt = time.time() - t0

    # Force detection of other classes by making black-bug very restrictive
    # IMPORTANT: Names must match CLASS_NAMES exactly!
    class_conf_thresholds = {
        "Rice_Bug": 0.20,        # Lower threshold to catch more
        "black-bug": 0.80,       # Very high threshold to reduce black-bug bias
        "brown_hopper": 0.15,    # Lower threshold to catch more (smaller pests!)
        "green_hopper": 0.15,    # Lower threshold to catch more (smaller pests!)
    }

    # Optional: allow disabling black-bug via query param ?disable_black=1
    if request.args.get("disable_black") == "1":
        class_conf_thresholds["black-bug"] = 1.0

    # Aggregate counts with class-specific filtering
    counts: Dict[str, int] = {name: 0 for name in CLASS_NAMES}
    pred = results[0] if results else None
    if pred is not None and getattr(pred, "boxes", None) is not None:
        boxes = pred.boxes
        try:
            num = len(boxes)
        except Exception:
            num = 0
        for i in range(num):
            try:
                cls_idx = int(boxes.cls[i].item()) if hasattr(boxes.cls, 'shape') else int(boxes.cls.tolist()[i])
                conf = float(boxes.conf[i].item()) if hasattr(boxes.conf, 'shape') else float(boxes.conf.tolist()[i])
                if 0 <= cls_idx < len(CLASS_NAMES):
                    name = CLASS_NAMES[cls_idx]
                    # Apply class-specific confidence filtering
                    if conf >= class_conf_thresholds.get(name, 0.25):
                        counts[name] += 1
            except Exception:
                continue

    # Simple pesticide recommendations per pest (placeholder; consult local guidelines)
    # IMPORTANT: Names must match CLASS_NAMES exactly!
    pesticide_recs = {
        "Rice_Bug": "Use lambda-cyhalothrin or beta-cyfluthrin per label; avoid spraying near harvest.",
        "green_hopper": "Imidacloprid or dinotefuran early; rotate MoA to avoid resistance.",
        "brown_hopper": "Buprofezin or pymetrozine; reduce nitrogen; avoid broad-spectrum pyrethroids.",
        "black-bug": "Carbaryl dust or fipronil bait at tillering; field sanitation recommended."
    }

    # Known crop damages or diseases associated with each pest (high-level agronomy notes)
    # IMPORTANT: Names must match CLASS_NAMES exactly!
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

    # Filter recommendations to only detected pests (>0)
    recommendations = {k: v for k, v in pesticide_recs.items() if counts.get(k, 0) > 0}
    diseases = {k: pest_diseases.get(k, []) for k, v in counts.items() if v > 0}

    response_payload = {
        "status": "success",
        "pest_counts": counts,
        "diseases": diseases,
        "recommendations": recommendations,
        "inference_time_ms": round(dt * 1000, 1),
        "model": os.path.basename(MODEL_PATH),
    }

    # Optional debug: return raw detections with classes and confidences
    if request.args.get("debug") == "1" and results and results[0] and getattr(results[0], "boxes", None):
        dets = []
        try:
            boxes = results[0].boxes
            for i in range(len(boxes)):
                cls_idx = int(boxes.cls[i].item()) if hasattr(boxes.cls, 'shape') else int(boxes.cls.tolist()[i])
                conf = float(boxes.conf[i].item()) if hasattr(boxes.conf, 'shape') else float(boxes.conf.tolist()[i])
                name = CLASS_NAMES[cls_idx] if 0 <= cls_idx < len(CLASS_NAMES) else str(cls_idx)
                dets.append({"class": name, "conf": round(conf, 3)})
        except Exception:
            pass
        response_payload["detections"] = dets

    return jsonify(response_payload)


if __name__ == "__main__":
    print("Starting Flask API...")
    # Bind to all interfaces so mobile or LAN clients can reach it
    port = int(os.environ.get("PORT", "5001"))
    print(f"Running on port {port}")
    app.run(host="0.0.0.0", port=port, debug=False)


