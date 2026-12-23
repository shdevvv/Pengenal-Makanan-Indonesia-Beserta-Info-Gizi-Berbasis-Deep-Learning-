"""Pencatatan umpan balik pengujian ke CSV lokal atau /tmp saat filesystem read-only (Vercel)."""

from __future__ import annotations

import csv
import os
import shutil
import tempfile
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
FEEDBACK_PATH = PROJECT_ROOT / "data" / "feedback_log.csv"
TMP_FEEDBACK_PATH = Path(tempfile.gettempdir()) / "feedback_log.csv"
FEEDBACK_COLUMNS = (
    "waktu",
    "sumber_foto",
    "prediksi",
    "keyakinan",
    "benar",
    "label_asli",
    "komentar",
)


def _writable_feedback_path(path: Path) -> Path:
    """Gunakan path bawaan jika bisa ditulis, atau fallback ke /tmp di serverless read-only."""
    if path == FEEDBACK_PATH and os.environ.get("VERCEL"):
        target = TMP_FEEDBACK_PATH
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() and path.is_file() and path.stat().st_size > 0:
            shutil.copyfile(path, target)
        return target
    return path


def read_feedback_csv(path: Path = FEEDBACK_PATH) -> str:
    """Ambil isi CSV feedback aktif (dari /tmp di Vercel bila sudah ada, atau file bawaan)."""
    active = _writable_feedback_path(path)
    if active.is_file() and active.stat().st_size > 0:
        return active.read_text(encoding="utf-8")
    if path.is_file() and path.stat().st_size > 0:
        return path.read_text(encoding="utf-8")
    return ",".join(FEEDBACK_COLUMNS) + "\n"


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
    target = _writable_feedback_path(path)

    def _append(dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        has_content = dest.is_file() and dest.stat().st_size > 0
        if has_content:
            with dest.open("r", encoding="utf-8", newline="") as feedback_file:
                existing_header = next(csv.reader(feedback_file), [])
            if tuple(existing_header) != FEEDBACK_COLUMNS:
                raise ValueError(f"Header CSV umpan balik tidak sesuai: {dest}")

        record = {
            "waktu": datetime.now().astimezone().isoformat(timespec="seconds"),
            "sumber_foto": source,
            "prediksi": prediction,
            "keyakinan": f"{confidence:.1f}",
            "benar": "Ya" if correct else "Tidak",
            "label_asli": actual_label,
            "komentar": comment,
        }
        with dest.open("a", encoding="utf-8", newline="") as feedback_file:
            writer = csv.DictWriter(feedback_file, fieldnames=FEEDBACK_COLUMNS)
            if not has_content:
                writer.writeheader()
            writer.writerow(record)

    try:
        _append(target)
    except OSError:
        # Fallback aman jika direktori proyek berstatus read-only
        if target != TMP_FEEDBACK_PATH:
            TMP_FEEDBACK_PATH.parent.mkdir(parents=True, exist_ok=True)
            if not TMP_FEEDBACK_PATH.is_file() and path.is_file() and path.stat().st_size > 0:
                shutil.copyfile(path, TMP_FEEDBACK_PATH)
            _append(TMP_FEEDBACK_PATH)
        else:
            raise
