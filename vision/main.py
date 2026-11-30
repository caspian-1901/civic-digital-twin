
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from PIL import Image
import io

app = FastAPI(title="Civic Digital Twin - Vision API")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
def home():
    return {"message": "Vision API is running"}


@app.post("/detect")
async def detect(image: UploadFile = File(...)):

    # Validate uploaded image
    try:
        contents = await image.read()
        img = Image.open(io.BytesIO(contents)).convert("RGB")
    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image file"
        )

    # Get image dimensions
    width, height = img.size
    image_area = width * height

    # Temporary placeholder until YOLO model is integrated
    return {
        "class": "none",
        "confidence": 0.0,
        "bbox_area": 0,
        "image_area": image_area,
        "severity": "low"
    }
