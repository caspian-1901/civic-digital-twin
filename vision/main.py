
from fastapi import FastAPI, UploadFile, File, HTTPException
from ultralytics import YOLO
from PIL import Image
import io
import os

app = FastAPI(title="Civic Digital Twin - Vision API")

# Load the trained YOLO model
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODEL_PATH = os.path.join(BASE_DIR, "models", "best.pt")

model = YOLO(MODEL_PATH)

# Detection settings
CONFIDENCE_THRESHOLD = 0.20
IMAGE_SIZE = 640

CLASS_NAMES = {
    0: "garbage",
    1: "pothole",
    2: "waterlogging"
}


@app.get("/")
def home():
    return {"message": "Civic Digital Twin Vision API is running"}


@app.post("/detect")
async def detect(file: UploadFile = File(...)):
    if not file.content_type or not file.content_type.startswith("image/"):
        raise HTTPException(status_code=400, detail="Please upload a valid image")

    image_bytes = await file.read()

    try:
        image = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except Exception:
        raise HTTPException(status_code=400, detail="Invalid image file")

    image_width, image_height = image.size
    image_area = image_width * image_height

    results = model.predict(
        source=image,
        imgsz=IMAGE_SIZE,
        conf=CONFIDENCE_THRESHOLD,
        verbose=False
    )

    detections = []

    for result in results:
        for box in result.boxes:
            class_id = int(box.cls[0])
            confidence = float(box.conf[0])

            if class_id not in CLASS_NAMES:
                continue

            x1, y1, x2, y2 = box.xyxy[0].tolist()

            bbox_area = max(0, x2 - x1) * max(0, y2 - y1)
            area_ratio = bbox_area / image_area

            if area_ratio < 0.05:
                severity = "low"
            elif area_ratio <= 0.15:
                severity = "medium"
            else:
                severity = "high"

            detections.append({
                "class": CLASS_NAMES[class_id],
                "confidence": round(confidence, 4),
                "bbox_area": round(bbox_area, 2),
                "image_area": image_area,
                "severity": severity,
                "bbox": [
                    round(x1, 2),
                    round(y1, 2),
                    round(x2, 2),
                    round(y2, 2)
                ]
            })

    if not detections:
        return {
            "class": "none",
            "confidence": 0.0,
            "bbox_area": 0,
            "image_area": image_area,
            "severity": "none",
            "detections": []
        }

    # Return the highest-confidence detection as the primary result
    primary_detection = max(
        detections,
        key=lambda detection: detection["confidence"]
    )

    return {
        **primary_detection,
        "detections": detections
    }
