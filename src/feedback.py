"""Pencatatan umpan balik pengujian ke CSV lokal."""

from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEEDBACK_PATH = PROJECT_ROOT / "data" / "feedback_log.csv"
FEEDBACK_COLUMNS = (
    "waktu",
    "sumber_foto",
    "prediksi",
    "keyakinan",
    "benar",
    "label_asli",
    "komentar",
)


def save_feedback(
    source: str,
    prediction: str,
    confidence: float,
    correct: bool,
    actual_label: str = "",
    comment: str = "",
    path: Path = FEEDBACK_PATH,
) -> None:
    """Tambahkan satu umpan balik, dengan header bila berkas masih kosong."""
    path.parent.mkdir(parents=True, exist_ok=True)
    has_content = path.is_file() and path.stat().st_size > 0

    if has_content:
        with path.open("r", encoding="utf-8", newline="") as feedback_file:
            existing_header = next(csv.reader(feedback_file), [])
        if tuple(existing_header) != FEEDBACK_COLUMNS:
            raise ValueError(f"Header CSV umpan balik tidak sesuai: {path}")

    record = {
        "waktu": datetime.now().astimezone().isoformat(timespec="seconds"),
        "sumber_foto": source,
        "prediksi": prediction,
        "keyakinan": f"{confidence:.1f}",
        "benar": "Ya" if correct else "Tidak",
        "label_asli": actual_label,
        "komentar": comment,
    }
    with path.open("a", encoding="utf-8", newline="") as feedback_file:
        writer = csv.DictWriter(feedback_file, fieldnames=FEEDBACK_COLUMNS)
        if not has_content:
            writer.writeheader()
        writer.writerow(record)
