"""Preprocessing gambar dan inferensi model NusaGizi AI."""

from __future__ import annotations

import json
import logging
from functools import lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from PIL import Image

PROJECT_ROOT = Path(__file__).resolve().parents[1]
MODEL_PATH = PROJECT_ROOT / "models" / "best_model.keras"
CLASS_NAMES_PATH = PROJECT_ROOT / "models" / "class_names.json"
IMAGE_SIZE = (224, 224)
CONFIDENCE_THRESHOLD = 0.50
MODEL_LOAD_ERROR: str | None = None
logger = logging.getLogger(__name__)


def load_class_names(path: Path = CLASS_NAMES_PATH) -> list[str]:
    """Muat urutan kelas yang harus sama dengan urutan output model."""
    with path.open(encoding="utf-8") as class_file:
        class_names = json.load(class_file)
    if not isinstance(class_names, list) or not all(
        isinstance(name, str) for name in class_names
    ):
        raise ValueError(f"Daftar kelas tidak valid: {path}")
    if len(class_names) < 3 or len(set(class_names)) != len(class_names):
        raise ValueError(f"Daftar kelas harus unik dan berisi minimal 3 kelas: {path}")
    return class_names


def preprocess_image(image: Image.Image) -> np.ndarray:
    """Ubah gambar menjadi batch RGB 224x224 dengan nilai piksel 0 sampai 1."""
    resized = image.convert("RGB").resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
    pixels = np.asarray(resized, dtype=np.float32) / 255.0
    return np.expand_dims(pixels, axis=0)


@lru_cache(maxsize=1)
def _load_model(model_path: str) -> Any | None:
    path = Path(model_path)
    if not path.is_file():
        return None

    try:
        import tensorflow as tf
    except ModuleNotFoundError as error:
        if error.name not in {"tensorflow", "tensorflow.python"}:
            raise
        global MODEL_LOAD_ERROR
        MODEL_LOAD_ERROR = (
            "TensorFlow belum terpasang atau instalasinya tidak lengkap. "
            "Jalankan pip install -r requirements.txt, lalu mulai ulang API."
        )
        logger.warning("Model tidak dapat dimuat: %s", error)
        return None

    return tf.keras.models.load_model(path)


def load_model(model_path: Path = MODEL_PATH) -> Any | None:
    """Muat model Keras; kembalikan None bila model atau runtime belum tersedia."""
    resolved_path = model_path.resolve()
    if not resolved_path.is_file():
        return None
    return _load_model(str(resolved_path))


def model_load_error() -> str | None:
    """Jelaskan kenapa runtime model tidak tersedia, jika diketahui."""
    return MODEL_LOAD_ERROR


def _probabilities(output: Any, class_count: int) -> np.ndarray:
    values = np.asarray(output, dtype=np.float32)
    if values.ndim == 2:
        if values.shape[0] != 1:
            raise ValueError("Model harus menghasilkan prediksi untuk satu gambar.")
        values = values[0]
    if values.ndim != 1 or values.size != class_count:
        raise ValueError(
            f"Output model harus memiliki {class_count} nilai kelas; "
            f"diterima bentuk {values.shape}."
        )
    if not np.all(np.isfinite(values)):
        raise ValueError("Output model berisi nilai yang tidak valid.")

    if np.all(values >= 0) and np.all(values <= 1) and np.isclose(
        values.sum(), 1.0, atol=1e-3
    ):
        return values

    shifted = values - np.max(values)
    exponentials = np.exp(shifted)
    return exponentials / exponentials.sum()


def _format_result(scores: np.ndarray, class_names: list[str], is_simulation: bool) -> dict:
    order = np.argsort(scores)[::-1][:3]
    top3 = [
        {"label": class_names[index], "score": float(scores[index] * 100)}
        for index in order
    ]
    return {
        "label": top3[0]["label"],
        "confidence": top3[0]["score"],
        "top3": top3,
        "is_simulation": is_simulation,
        "is_confident": top3[0]["score"] >= CONFIDENCE_THRESHOLD * 100,
    }


def simulate_prediction(
    class_names: list[str], label: str, confidence: float
) -> dict:
    if label not in class_names:
        raise ValueError(f"Kelas simulasi tidak terdaftar: {label}")
    if not 0 <= confidence <= 1:
        raise ValueError("Keyakinan simulasi harus berada di antara 0 dan 1.")

    scores = np.full(len(class_names), (1.0 - confidence) / (len(class_names) - 1))
    scores[class_names.index(label)] = confidence
    return _format_result(scores, class_names, is_simulation=True)


def predict_image(
    image: Image.Image | None,
    simulation_label: str | None = None,
    simulation_confidence: float = 0.76,
) -> dict:
    """Prediksi Top-3 dengan model, atau hasil simulasi bila model belum ada."""
    class_names = load_class_names()
    model = load_model()
    if model is None:
        label = simulation_label or "Rendang"
        return simulate_prediction(class_names, label, simulation_confidence)
    if image is None:
        raise ValueError("Gambar diperlukan untuk menjalankan model terlatih.")

    output = model.predict(preprocess_image(image), verbose=0)
    scores = _probabilities(output, len(class_names))
    return _format_result(scores, class_names, is_simulation=False)


def make_gradcam_heatmap(
    image: Image.Image, model: Any | None = None, class_index: int | None = None
) -> np.ndarray:
    """Buat heatmap Grad-CAM dari layer konvolusi terakhir model."""
    active_model = model if model is not None else load_model()
    if active_model is None:
        raise ValueError("Grad-CAM tidak tersedia dalam mode simulasi.")

    import tensorflow as tf

    conv_layers = [
        layer
        for layer in active_model.layers
        if isinstance(layer, tf.keras.layers.Conv2D)
    ]
    if not conv_layers:
        raise ValueError("Model tidak memiliki layer Conv2D untuk Grad-CAM.")

    grad_model = tf.keras.Model(
        inputs=active_model.inputs,
        outputs=[conv_layers[-1].output, active_model.output],
    )
    image_batch = preprocess_image(image)
    with tf.GradientTape() as tape:
        conv_output, predictions = grad_model(image_batch, training=False)
        target_index = (
            int(tf.argmax(predictions[0]).numpy())
            if class_index is None
            else class_index
        )
        target_score = predictions[:, target_index]

    gradients = tape.gradient(target_score, conv_output)
    if gradients is None:
        raise ValueError("Gradien Grad-CAM tidak dapat dihitung untuk model ini.")
    pooled_gradients = tf.reduce_mean(gradients, axis=(0, 1, 2))
    activation = conv_output[0]
    heatmap = tf.reduce_sum(activation * pooled_gradients, axis=-1)
    heatmap = tf.maximum(heatmap, 0)
    maximum = tf.reduce_max(heatmap)
    if float(maximum.numpy()) == 0:
        return np.zeros(heatmap.shape, dtype=np.float32)
    return (heatmap / maximum).numpy().astype(np.float32)
