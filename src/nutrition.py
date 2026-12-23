"""Pembacaan referensi gizi TKPI dan penyesuaian nilai terhadap berat porsi."""

from __future__ import annotations

import csv
import io
import math
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NUTRITION_PATH = PROJECT_ROOT / "data" / "tkpi_gizi.csv"
NUTRIENT_COLUMNS = ("energi", "protein", "lemak", "karbohidrat", "serat")
REQUIRED_COLUMNS = (
    "makanan",
    "kode_tkpi",
    "nama_bahan_tkpi",
    *NUTRIENT_COLUMNS,
)


def _to_float_or_none(raw: str | None) -> float | None:
    if raw is None:
        return None
    cleaned = raw.strip()
    if not cleaned:
        return None
    try:
        value = float(cleaned)
        return value if math.isfinite(value) else None
    except ValueError:
        return None


def load_nutrition_data(path: Path = NUTRITION_PATH) -> list[dict[str, str]]:
    """Baca tabel gizi CSV; baris komentar (diawali #) diabaikan."""
    text = path.read_text(encoding="utf-8")
    non_comment_lines = [line for line in text.splitlines() if line.strip() and not line.lstrip().startswith("#")]
    if not non_comment_lines:
        raise ValueError(f"Tabel gizi CSV kosong: {path}")

    reader = csv.DictReader(io.StringIO("\n".join(non_comment_lines)))
    fieldnames = set(reader.fieldnames or [])
    missing_columns = set(REQUIRED_COLUMNS).difference(fieldnames)
    if missing_columns:
        raise ValueError(
            "Kolom CSV gizi tidak lengkap: " + ", ".join(sorted(missing_columns))
        )
    return [dict(row) for row in reader]


def calculate_nutrition(
    food_name: str, portion_grams: float, path: Path = NUTRITION_PATH
) -> dict | None:
    """Kembalikan nilai gizi per 100 g dan porsi, atau None bila belum diisi."""
    if portion_grams <= 0:
        raise ValueError("Berat porsi harus lebih besar dari 0 gram.")

    rows = load_nutrition_data(path)
    match = next((row for row in rows if (row.get("makanan") or "").strip() == food_name), None)
    if match is None:
        return None

    nutrients: dict[str, dict[str, float | None]] = {}
    for column in NUTRIENT_COLUMNS:
        per_100g = _to_float_or_none(match.get(column))
        nutrients[column] = {
            "per_100g": per_100g,
            "portion": (None if per_100g is None else per_100g * portion_grams / 100.0),
        }

    return {
        "food": food_name,
        "kode_tkpi": (match.get("kode_tkpi") or "").strip(),
        "nama_bahan_tkpi": (match.get("nama_bahan_tkpi") or "").strip(),
        "portion_grams": portion_grams,
        "nutrients": nutrients,
    }
