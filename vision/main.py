
import hmac

from fastapi import Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from pathlib import Path

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from ultralytics import YOLO
from PIL import Image
from dotenv import load_dotenv

import io
import os

load_dotenv(Path(__file__).resolve().parent.parent / ".env")

app = FastAPI(title="Civic Digital Twin - Vision API")

bearer_scheme = HTTPBearer(auto_error=False)


def verify_vision_token(
    credentials: HTTPAuthorizationCredentials | None = Depends(
        bearer_scheme
    ),
):
    expected_token = os.getenv("VISION_SERVICE_TOKEN", "")

    if not expected_token or credentials is None:
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid service token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if credentials.scheme.lower() != "bearer":
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid service token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not hmac.compare_digest(
        credentials.credentials,
        expected_token
    ):
        raise HTTPException(
            status_code=401,
            detail="Missing or invalid service token",
            headers={"WWW-Authenticate": "Bearer"},
        )

# Allow communication with the frontend and other services
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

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
    return {
        "message": "Civic Digital Twin Vision API is running"
    }


@app.post("/detect")
async def detect(
    image: UploadFile = File(...),
    credentials: HTTPAuthorizationCredentials | None = Depends(
        verify_vision_token
    ),
):

    # Validate uploaded file
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="Please upload a valid image"
        )

    image_bytes = await image.read()

    # Convert uploaded file into a PIL image
    try:
        pil_image = Image.open(
            io.BytesIO(image_bytes)
        ).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    image_width, image_height = pil_image.size
    image_area = image_width * image_height

    # Run YOLO detection
    results = model.predict(
        source=pil_image,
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

            # Determine severity based on bounding-box area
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
                "severity": severity
            })

    # Return the contract's no-detection response
    if not detections:
        return {
            "class": "none",
            "confidence": 0.0,
            "bbox_area": 0,
            "image_area": image_area,
            "severity": "none"
        }

    # Select the detection with the highest confidence
    primary_detection = max(
        detections,
        key=lambda detection: detection["confidence"]
    )

    # Return only the five fields required by CONTRACTS.md
    return primary_detection
