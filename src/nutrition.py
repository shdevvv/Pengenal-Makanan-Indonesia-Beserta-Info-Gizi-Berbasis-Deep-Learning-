"""Pembacaan referensi gizi TKPI dan penyesuaian nilai terhadap berat porsi."""

from __future__ import annotations

from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parents[1]
NUTRITION_PATH = PROJECT_ROOT / "data" / "tkpi_gizi.csv"
NUTRIENT_COLUMNS = ("energi", "protein", "lemak", "karbohidrat", "serat")
REQUIRED_COLUMNS = (
    "makanan",
    "kode_tkpi",
    "nama_bahan_tkpi",
    *NUTRIENT_COLUMNS,
)


def load_nutrition_data(path: Path = NUTRITION_PATH) -> pd.DataFrame:
    """Baca tabel gizi; baris komentar CSV (diawali #) diabaikan."""
    frame = pd.read_csv(path, comment="#")
    missing_columns = set(REQUIRED_COLUMNS).difference(frame.columns)
    if missing_columns:
        raise ValueError(
            "Kolom CSV gizi tidak lengkap: " + ", ".join(sorted(missing_columns))
        )
    return frame


def calculate_nutrition(
    food_name: str, portion_grams: float, path: Path = NUTRITION_PATH
) -> dict | None:
    """Kembalikan nilai gizi per 100 g dan porsi, atau None bila belum diisi."""
    if portion_grams <= 0:
        raise ValueError("Berat porsi harus lebih besar dari 0 gram.")

    matches = load_nutrition_data(path)
    matches = matches.loc[matches["makanan"] == food_name]
    if matches.empty:
        return None

    row = matches.iloc[0]
    nutrients: dict[str, dict[str, float | None]] = {}
    for column in NUTRIENT_COLUMNS:
        value = pd.to_numeric(pd.Series([row[column]]), errors="coerce").iloc[0]
        per_100g = None if pd.isna(value) else float(value)
        nutrients[column] = {
            "per_100g": per_100g,
            "portion": (
                None if per_100g is None else per_100g * portion_grams / 100
            ),
        }

    code = row["kode_tkpi"]
    ingredient_name = row["nama_bahan_tkpi"]
    return {
        "food": food_name,
        "kode_tkpi": "" if pd.isna(code) else str(code),
        "nama_bahan_tkpi": (
            "" if pd.isna(ingredient_name) else str(ingredient_name)
        ),
        "portion_grams": portion_grams,
        "nutrients": nutrients,
    }
