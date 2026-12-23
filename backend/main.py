"""FastAPI service untuk inferensi, gizi TKPI, dan feedback NusaGizi AI."""

from __future__ import annotations

import base64
import io
import os
from pathlib import Path
from typing import Annotated

import numpy as np
from fastapi import FastAPI, File, Form, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse, Response
from PIL import Image, UnidentifiedImageError
from pydantic import BaseModel, Field

from src.feedback import read_feedback_csv, save_feedback
from src.inference import (
    CONFIDENCE_THRESHOLD,
    load_class_names,
    load_model,
    make_gradcam_heatmap,
    model_load_error,
    predict_image,
    simulate_prediction,
)
from src.nutrition import calculate_nutrition

PROJECT_ROOT = Path(__file__).resolve().parents[1]
SAMPLE_DIR = PROJECT_ROOT / "assets" / "samples"
SAMPLE_FILES: dict[str, tuple[str, str, float]] = {
    "rendang": ("sample_rendang.jpg", "Rendang", 0.924),
    "soto": ("sample_soto.jpg", "Soto", 0.867),
    "bakso": ("sample_bakso.jpg", "Bakso", 0.892),
    "nonfood": ("sample_nonfood.jpg", "Gado-gado", 0.34),
}

app = FastAPI(
    title="NusaGizi AI API",
    description="API pengenalan makanan, estimasi gizi TKPI, dan umpan balik.",
    version="1.0.0",
)

_allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*").strip()
_allowed_origins = (
    ["*"]
    if _allowed_origins_env == "*"
    else [o.strip() for o in _allowed_origins_env.split(",") if o.strip()]
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


class NutritionRequest(BaseModel):
    food_name: str
    portion_grams: float = Field(gt=0, le=5000)


class FeedbackRequest(BaseModel):
    source: str = Field(min_length=1, max_length=500)
    prediction: str
    confidence: float = Field(ge=0, le=100)
    correct: bool
    actual_label: str = Field(default="", max_length=120)
    comment: str = Field(default="", max_length=1000)


async def _decode_image(upload: UploadFile) -> Image.Image:
    if upload.content_type not in {"image/jpeg", "image/png"}:
        raise HTTPException(
            status_code=415,
            detail="Format foto harus JPG, JPEG, atau PNG.",
        )
    try:
        image_bytes = await upload.read()
        if not image_bytes:
            raise HTTPException(status_code=400, detail="File foto kosong.")
        return Image.open(io.BytesIO(image_bytes)).convert("RGB")
    except UnidentifiedImageError as error:
        raise HTTPException(
            status_code=400,
            detail="File yang diunggah bukan gambar yang valid.",
        ) from error
    finally:
        await upload.close()


@app.get("/api/health")
def health() -> dict:
    model = load_model()
    model_error = model_load_error()
    if model is None and model_error is None:
        model_error = "Berkas models/best_model.keras belum tersedia."
    return {
        "status": "ok",
        "model_available": model is not None,
        "model_error": model_error,
        "threshold": CONFIDENCE_THRESHOLD,
        "classes": load_class_names(),
    }


@app.get("/api/classes")
def classes() -> dict:
    return {"classes": load_class_names()}


def _get_sample_info(sample_id: str) -> tuple[Path, str, float]:
    entry = SAMPLE_FILES.get(sample_id)
    if entry is None:
        raise HTTPException(status_code=404, detail="Foto contoh tidak ditemukan.")
    filename, fallback_food, fallback_confidence = entry
    return SAMPLE_DIR / filename, fallback_food, fallback_confidence


@app.get("/api/samples/{sample_id}")
def get_sample_image(sample_id: str) -> FileResponse:
    sample_path, _, _ = _get_sample_info(sample_id)
    if not sample_path.is_file():
        raise HTTPException(status_code=404, detail="File foto contoh belum tersedia.")
    media_type = "image/png" if sample_path.suffix.lower() == ".png" else "image/jpeg"
    return FileResponse(sample_path, media_type=media_type)


@app.post("/api/analyze")
async def analyze(
    image: Annotated[UploadFile | None, File()] = None,
    sample_id: Annotated[str | None, Form()] = None,
    demo_food: Annotated[str | None, Form()] = None,
    demo_confidence: Annotated[float | None, Form(ge=0, le=1)] = None,
) -> dict:
    if image is None:
        if sample_id is not None:
            sample_path, fallback_food, fallback_confidence = _get_sample_info(sample_id)
            if sample_path.is_file():
                with Image.open(sample_path) as sample_file:
                    sample_image = sample_file.convert("RGB")
                return predict_image(
                    sample_image,
                    simulation_label=fallback_food,
                    simulation_confidence=fallback_confidence,
                )
            return simulate_prediction(
                load_class_names(),
                fallback_food,
                fallback_confidence,
            )
        if demo_food is None:
            raise HTTPException(
                status_code=400,
                detail="Unggah foto atau pilih skenario foto contoh.",
            )
        try:
            return simulate_prediction(
                load_class_names(),
                demo_food,
                0.76 if demo_confidence is None else demo_confidence,
            )
        except ValueError as error:
            raise HTTPException(status_code=400, detail=str(error)) from error

    decoded_image = await _decode_image(image)
    if load_model() is None:
        detail = model_load_error() or "Berkas model terlatih belum tersedia."
        raise HTTPException(
            status_code=503,
            detail=f"Foto unggahan belum dapat dianalisis. {detail}",
        )
    try:
        return predict_image(decoded_image)
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error


@app.post("/api/nutrition")
def nutrition(request: NutritionRequest) -> dict:
    try:
        data = calculate_nutrition(
            request.food_name,
            request.portion_grams,
        )
    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error)) from error

    if data is None:
        return {
            "available": False,
            "food": request.food_name,
            "portion_grams": request.portion_grams,
            "nutrients": {},
        }
    available = any(
        nutrient["per_100g"] is not None
        for nutrient in data["nutrients"].values()
    )
    return {"available": available, **data}


@app.post("/api/feedback")
def feedback(request: FeedbackRequest) -> dict:
    if not request.correct and not request.actual_label.strip():
        raise HTTPException(
            status_code=422,
            detail="Label makanan sebenarnya wajib diisi jika prediksi salah.",
        )
    save_feedback(
        source=request.source,
        prediction=request.prediction,
        confidence=request.confidence,
        correct=request.correct,
        actual_label=request.actual_label.strip(),
        comment=request.comment.strip(),
    )
    return {"saved": True}


@app.get("/api/feedback/export")
def export_feedback(admin: str | None = Query(default=None)) -> Response:
    if admin != "1":
        raise HTTPException(status_code=403, detail="Akses khusus admin.")
    content = read_feedback_csv()
    return Response(
        content=content,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="feedback_log.csv"'},
    )


def _apply_jet_colormap(heatmap_01: np.ndarray) -> np.ndarray:
    """Konversi array 2D [0..1] menjadi RGB JET tanpa bergantung pada OpenCV."""
    v = np.clip(heatmap_01, 0.0, 1.0)
    r = np.clip(1.5 - np.abs(4.0 * v - 3.0), 0.0, 1.0)
    g = np.clip(1.5 - np.abs(4.0 * v - 2.0), 0.0, 1.0)
    b = np.clip(1.5 - np.abs(4.0 * v - 1.0), 0.0, 1.0)
    return np.uint8(np.stack([r, g, b], axis=-1) * 255.0)


@app.post("/api/gradcam")
async def gradcam(
    image: Annotated[UploadFile | None, File()] = None,
    sample_id: Annotated[str | None, Form()] = None,
) -> JSONResponse:
    if image is not None:
        decoded_image = await _decode_image(image)
    elif sample_id is not None:
        sample_path, _, _ = _get_sample_info(sample_id)
        if not sample_path.is_file():
            raise HTTPException(status_code=404, detail="File foto contoh belum tersedia.")
        with Image.open(sample_path) as sample_file:
            decoded_image = sample_file.convert("RGB")
    else:
        raise HTTPException(status_code=400, detail="Foto diperlukan untuk Grad-CAM.")

    try:
        heatmap = make_gradcam_heatmap(decoded_image)
    except ValueError as error:
        raise HTTPException(status_code=422, detail=str(error)) from error

    heatmap_img = Image.fromarray(np.uint8(np.clip(heatmap, 0.0, 1.0) * 255.0), mode="L")
    resized_heatmap = (
        np.asarray(
            heatmap_img.resize(
                (decoded_image.width, decoded_image.height),
                Image.Resampling.BILINEAR,
            ),
            dtype=np.float32,
        )
        / 255.0
    )
    colored = _apply_jet_colormap(resized_heatmap)
    overlay = Image.blend(
        decoded_image,
        Image.fromarray(colored),
        alpha=0.38,
    )
    output = io.BytesIO()
    overlay.save(output, format="JPEG", quality=90)
    encoded = base64.b64encode(output.getvalue()).decode("ascii")
    return JSONResponse({"image_base64": encoded})
