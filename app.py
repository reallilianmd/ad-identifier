
from base64 import b64encode
from io import BytesIO
from pathlib import Path

import os
import httpx

import cv2
import numpy as np

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from google import genai
from google.genai.errors import ServerError

from PIL import Image, ImageOps
from pydantic import BaseModel, Field

from fastapi.staticfiles import StaticFiles

app = FastAPI()

from fastapi.staticfiles import StaticFiles

app.mount("/static", StaticFiles(directory="static"), name="static")
# --------------------------------------------------
# INITIALIZATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")
TAVILY_API_KEY = os.getenv("TAVILY_API_KEY")
# DEBUG
client = genai.Client()


MODELS = [
    "gemini-3.8-flash",
    "gemini-3.5-flash-lite"
]


# --------------------------------------------------
# DATA MODELS
# --------------------------------------------------

class DetectedAd(BaseModel):
    brand_or_title: str = Field(
        description="Brand, company, or advertisement title"
    )

    box_2d: list[int] = Field(
        description="Bounding box [ymin, xmin, ymax, xmax], normalized 0-1000"
    )


class AdAnalysisReport(BaseModel):
    advertisements: list[DetectedAd]

#DEBUG

# --------------------------------------------------
# GEMINI PROMPT
# --------------------------------------------------

PROMPT = """
Analyze this image and detect visible advertisements.

Look for:
- Billboards
- Posters
- Digital advertisements
- Banners
- Storefront advertisements
- Vehicle advertisements
- Visible brand logos

Return each advertisement separately.

For each detection provide:
1. Brand or advertisement title.
2. Tight bounding box [ymin, xmin, ymax, xmax].
3. Coordinates normalized from 0 to 1000.

Do not invent advertisements.
Ignore ordinary objects without advertising content.
"""


# --------------------------------------------------
# GEMINI ANALYSIS
# --------------------------------------------------


def analyze_with_fallback(image):
    errors = []

    for model in MODELS:
        try:
            response = client.models.generate_content(
                model=model,
                contents=[image, PROMPT],
                config={
                    "response_mime_type": "application/json",
                    "response_schema": AdAnalysisReport
                }
            )

            return response.parsed

        except ServerError as error:
            errors.append(f"{model}: {error}")

            if "503" not in str(error):
                continue

        except Exception as error:
            errors.append(f"{model}: {error}")

    raise HTTPException(
        status_code=503,
        detail={
            "code": "AI_MODELS_UNAVAILABLE",
            "message": "All available AI models are currently unavailable.",
            "errors": errors
        }
    )


# --------------------------------------------------
# DETECTION
# --------------------------------------------------

def detect_ads(image):
    # DEBUG
    # report = DEBUG_REPORT
    report = analyze_with_fallback(image)

    boxes = []

    for ad in report.advertisements:

        if len(ad.box_2d) != 4:
            continue

        ymin, xmin, ymax, xmax = [
            min(max(int(v), 0), 1000)
            for v in ad.box_2d
        ]

        x1 = round(xmin / 1000 * image.width)
        y1 = round(ymin / 1000 * image.height)

        x2 = round(xmax / 1000 * image.width)
        y2 = round(ymax / 1000 * image.height)

        if x2 <= x1 or y2 <= y1:
            continue

        boxes.append({
            "x": x1,
            "y": y1,
            "w": x2 - x1,
            "h": y2 - y1,
            "title": ad.brand_or_title
        })

    return boxes


# --------------------------------------------------
# IMAGE PROCESSING
# --------------------------------------------------

def analyze(data: bytes):

    try:
        image = ImageOps.exif_transpose(
            Image.open(BytesIO(data))
        ).convert("RGB")

    except Exception:
        raise HTTPException(
            status_code=400,
            detail="Invalid image."
        )

    # Resize large images
    image.thumbnail((1536, 1536))

    # Detect advertisements
    boxes = detect_ads(image)

    # Draw bounding boxes
    canvas = cv2.cvtColor(
        np.array(image),
        cv2.COLOR_RGB2BGR
    )

    thickness = max(2, round(image.width / 500))

    for box in boxes:

        x1 = box["x"]
        y1 = box["y"]

        x2 = x1 + box["w"]
        y2 = y1 + box["h"]

        cv2.rectangle(
            canvas,
            (x1, y1),
            (x2, y2),
            (0, 255, 0),
            thickness
        )

    # Encode image
    success, buffer = cv2.imencode(
        ".jpg",
        canvas,
        [cv2.IMWRITE_JPEG_QUALITY, 90]
    )

    if not success:
        raise HTTPException(
            status_code=500,
            detail="Could not encode image."
        )

    return {
        "image": (
            "data:image/jpeg;base64,"
            + b64encode(buffer.tobytes()).decode()
        ),
        "boxes": boxes
    }


# --------------------------------------------------
# ROUTES
# --------------------------------------------------

@app.get("/")
def index():

    return FileResponse(
        BASE_DIR / "index.html"
    )


@app.post("/detect")
async def detect(request: Request):
    data = await request.body()

    if not data:
        raise HTTPException(status_code=400, detail="No image uploaded.")

    try:
        return await run_in_threadpool(analyze, data)

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=str(error)
        )

@app.post("/research")
async def research(request: Request):

    body = await request.json()
    query = body.get("query", "").strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Missing search query."
        )

    if not TAVILY_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Tavily API key is missing."
        )

    try:
        async with httpx.AsyncClient(timeout=25) as http:

            response = await http.post(
                "https://api.tavily.com/search",
                headers={
                    "Authorization": f"Bearer {TAVILY_API_KEY}"
                },
                json={
                    "query": query,
                    "search_depth": "basic",
                    "max_results": 6,
                    "include_answer": True
                }
            )

            response.raise_for_status()
            data = response.json()

        return {
            "answer": data.get("answer"),
            "results": [
                {
                    "title": item.get("title"),
                    "url": item.get("url"),
                    "content": item.get("content")
                }
                for item in data.get("results", [])
            ]
        }

    except httpx.HTTPStatusError as e:
        raise HTTPException(
            status_code=502,
            detail=f"Search API error: {e.response.text[:500]}"
        )

    except httpx.RequestError:
        raise HTTPException(
            status_code=502,
            detail="Could not connect to search provider."
        )