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
ONNX_MODEL_PATH = PROJECT_ROOT / "models" / "best_model.onnx"
GRADCAM_HEAD_PATH = PROJECT_ROOT / "models" / "gradcam_head.npz"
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
def _load_onnx_session(model_path: str) -> Any | None:
    path = Path(model_path)
    if not path.is_file():
        return None
    try:
        import onnxruntime as ort
    except ModuleNotFoundError as error:
        logger.warning("ONNX Runtime belum terpasang: %s", error)
        return None

    return ort.InferenceSession(str(path), providers=["CPUExecutionProvider"])


@lru_cache(maxsize=1)
def _load_gradcam_head(head_path: str) -> dict[str, np.ndarray] | None:
    path = Path(head_path)
    if not path.is_file():
        return None
    with np.load(path) as data:
        return {key: data[key] for key in data.files}


@lru_cache(maxsize=1)
def _load_keras_model(model_path: str) -> Any | None:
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
            "Runtime inferensi belum terpasang (onnxruntime/tensorflow). "
            "Jalankan pip install -r requirements.txt, lalu mulai ulang API."
        )
        logger.warning("Model tidak dapat dimuat: %s", error)
        return None

    return tf.keras.models.load_model(path)


def load_model(model_path: Path = MODEL_PATH) -> Any | None:
    """Muat sesi ONNX (prioritas) atau model Keras sebagai cadangan."""
    global MODEL_LOAD_ERROR
    MODEL_LOAD_ERROR = None

    if model_path == MODEL_PATH and ONNX_MODEL_PATH.is_file():
        session = _load_onnx_session(str(ONNX_MODEL_PATH.resolve()))
        if session is not None:
            return session

    resolved_path = model_path.resolve()
    if resolved_path.suffix == ".onnx":
        return _load_onnx_session(str(resolved_path))
    if not resolved_path.is_file():
        if not ONNX_MODEL_PATH.is_file():
            MODEL_LOAD_ERROR = "Berkas model (best_model.onnx / best_model.keras) belum tersedia."
        return None
    return _load_keras_model(str(resolved_path))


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


def _run_onnx(session: Any, image_batch: np.ndarray) -> dict[str, np.ndarray]:
    input_name = session.get_inputs()[0].name
    output_names = [out.name for out in session.get_outputs()]
    results = session.run(output_names, {input_name: image_batch})
    return dict(zip(output_names, results))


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

    batch = preprocess_image(image)
    if hasattr(model, "get_inputs"):
        outputs = _run_onnx(model, batch)
        output = outputs["probabilities"]
    else:
        output = model.predict(batch, verbose=0)

    scores = _probabilities(output, len(class_names))
    return _format_result(scores, class_names, is_simulation=False)


def make_gradcam_heatmap(
    image: Image.Image, model: Any | None = None, class_index: int | None = None
) -> np.ndarray:
    """Buat heatmap Grad-CAM dari layer konvolusi terakhir model."""
    active_model = model if model is not None else load_model()
    if active_model is None:
        raise ValueError("Grad-CAM tidak tersedia dalam mode simulasi.")

    image_batch = preprocess_image(image)

    # Jalur cepat & identik untuk ONNX Runtime tanpa ketergantungan TensorFlow
    if hasattr(active_model, "get_inputs"):
        head = _load_gradcam_head(str(GRADCAM_HEAD_PATH.resolve()))
        if head is None:
            raise ValueError("Parameter kepala Grad-CAM (gradcam_head.npz) belum tersedia.")

        outputs = _run_onnx(active_model, image_batch)
        if "top_conv" not in outputs:
            raise ValueError("Model ONNX tidak mengekspor output top_conv untuk Grad-CAM.")

        probs = outputs["probabilities"][0].astype(np.float32)
        conv_map = outputs["top_conv"][0].astype(np.float32)
        target_index = int(np.argmax(probs)) if class_index is None else int(class_index)

        gamma = head["gamma"]
        beta = head["beta"]
        mean = head["mean"]
        var = head["var"]
        eps = float(head["eps"][0])

        inv_std = gamma / np.sqrt(var + eps)
        z = (conv_map - mean) / np.sqrt(var + eps) * gamma + beta
        sig = 1.0 / (1.0 + np.exp(-np.clip(z, -60.0, 60.0)))
        dswish = sig + z * sig * (1.0 - sig)

        dp_dlogit = -probs[target_index] * probs
        dp_dlogit[target_index] += probs[target_index]
        dgap = head["dense_w"] @ dp_dlogit

        spatial_size = float(conv_map.shape[0] * conv_map.shape[1])
        grads = (dgap[None, None, :] / spatial_size) * dswish * inv_std
        pooled_gradients = np.mean(grads, axis=(0, 1))
        heatmap = np.maximum(np.sum(conv_map * pooled_gradients, axis=-1), 0.0)
        maximum = float(np.max(heatmap))
        if maximum == 0.0:
            return np.zeros(heatmap.shape, dtype=np.float32)
        return (heatmap / maximum).astype(np.float32)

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
