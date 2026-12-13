"""Aplikasi Streamlit NusaGizi AI."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np
import pandas as pd
import streamlit as st
from PIL import Image

from src.feedback import FEEDBACK_PATH, save_feedback
from src.inference import (
    CLASS_NAMES_PATH,
    load_class_names,
    load_model,
    make_gradcam_heatmap,
    predict_image,
)
from src.nutrition import calculate_nutrition

ROOT = Path(__file__).resolve().parent
SAMPLE_DIR = ROOT / "assets" / "samples"
SAMPLES = {
    "Rendang": ("sample_rendang.jpg", "Rendang", 0.924),
    "Soto": ("sample_soto.jpg", "Soto", 0.867),
    "Bakso": ("sample_bakso.jpg", "Bakso", 0.892),
    "Bukan Makanan": ("sample_nonfood.jpg", "Gado-gado", 0.34),
}
PORTIONS = (50, 100, 150, 200)


def _load_uploaded_image(uploaded_file: object) -> Image.Image:
    return Image.open(uploaded_file).convert("RGB")


def _render_classes() -> None:
    st.markdown("#### 10 kelas makanan yang dikenali")
    class_names = load_class_names(CLASS_NAMES_PATH)
    st.write(" · ".join(class_names))


def _render_nutrition(food_name: str) -> None:
    st.markdown("### Perkiraan nilai gizi")
    portion_choice = st.selectbox(
        "Berat porsi",
        options=[*PORTIONS, "Atur manual"],
        format_func=lambda value: (
            f"{value} g" if isinstance(value, int) else value
        ),
        index=1,
        key="portion_choice",
    )
    if portion_choice == "Atur manual":
        portion_grams = st.number_input(
            "Berat porsi dalam gram",
            min_value=10,
            max_value=1000,
            value=100,
            step=10,
            key="custom_portion",
        )
    else:
        portion_grams = int(portion_choice)

    nutrition = calculate_nutrition(food_name, float(portion_grams))
    if nutrition is None:
        st.warning("Data gizi untuk makanan ini belum tersedia di CSV TKPI.")
        return

    st.caption(
        f"Referensi TKPI Kemenkes · "
        f"Kode bahan: {nutrition['kode_tkpi'] or 'belum diisi'}"
    )
    labels = {
        "energi": ("Energi", "kkal"),
        "protein": ("Protein", "g"),
        "lemak": ("Lemak", "g"),
        "karbohidrat": ("Karbohidrat", "g"),
        "serat": ("Serat", "g"),
    }
    table_rows = []
    for key, (label, unit) in labels.items():
        values = nutrition["nutrients"][key]
        per_100g = values["per_100g"]
        portion_value = values["portion"]
        table_rows.append(
            {
                "Kandungan gizi": label,
                "Per 100 g": "Belum diisi" if per_100g is None else f"{per_100g:.1f} {unit}",
                f"Porsi dipilih ({portion_grams:g} g)": (
                    "Belum diisi"
                    if portion_value is None
                    else f"{portion_value:.1f} {unit}"
                ),
            }
        )
    st.dataframe(
        pd.DataFrame(table_rows),
        hide_index=True,
        use_container_width=True,
    )
    st.caption(
        "Angka gizi hanya perkiraan berdasarkan TKPI Kemenkes, bukan hasil "
        "menimbang hidangan pada foto. Resep dan ukuran porsi dapat berbeda."
    )


def _render_feedback(result: dict, source: str) -> None:
    st.markdown("### Umpan balik pengguna")
    st.write("Apakah tebakan model sudah sesuai dengan makanan di foto?")
    yes_column, no_column = st.columns(2)
    if yes_column.button("Ya, Benar", use_container_width=True):
        save_feedback(
            source=source,
            prediction=result["label"],
            confidence=result["confidence"],
            correct=True,
        )
        st.success("Terima kasih! Umpan balik tersimpan di data/feedback_log.csv.")

    if no_column.button("Tidak, Salah", use_container_width=True):
        st.session_state["show_feedback_correction"] = True

    if st.session_state.get("show_feedback_correction", False):
        with st.form("feedback_correction"):
            actual_label = st.selectbox(
                "Makanan sebenarnya",
                [*load_class_names(), "Lainnya"],
            )
            comment = st.text_input("Komentar (opsional)")
            submitted = st.form_submit_button("Kirim Umpan Balik")
        if submitted:
            save_feedback(
                source=source,
                prediction=result["label"],
                confidence=result["confidence"],
                correct=False,
                actual_label=actual_label,
                comment=comment,
            )
            st.session_state["show_feedback_correction"] = False
            st.success("Koreksi tersimpan di data/feedback_log.csv.")

    # Di Streamlit Cloud file lokal bisa hilang saat aplikasi restart,
    # jadi unduh log secara berkala selama user testing.
    if FEEDBACK_PATH.is_file() and FEEDBACK_PATH.stat().st_size > 0:
        st.download_button(
            "Unduh log umpan balik (CSV)",
            data=FEEDBACK_PATH.read_bytes(),
            file_name="feedback_log.csv",
            mime="text/csv",
            key="download_feedback",
        )


def main() -> None:
    st.set_page_config(
        page_title="NusaGizi AI — Pengenal Makanan Indonesia",
        page_icon="🍲",
        layout="wide",
        initial_sidebar_state="collapsed",
    )
    st.markdown(
        """
        <style>
        .stApp { background: #F6FBF5; color: #181D1A; }
        [data-testid="stHeader"] { background: rgba(246, 251, 245, .92); }
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-color: #BDC9C1; border-radius: 12px;
        }
        div.stButton > button[kind="primary"] {
            background: linear-gradient(110deg, #005F41, #007A55);
            border: 0; color: white; font-weight: 700;
        }
        div.stButton > button { border-radius: 8px; }
        .ng-subtitle { color: #436654; margin-top: -.5rem; }
        </style>
        """,
        unsafe_allow_html=True,
    )

    title_col, classes_col = st.columns([5, 2])
    with title_col:
        st.title("🍲 NusaGizi AI")
        st.markdown(
            '<p class="ng-subtitle">Pengenal Makanan Indonesia & '
            "Perkiraan Gizi TKPI</p>",
            unsafe_allow_html=True,
        )
    with classes_col:
        st.markdown("")
        if st.button("Lihat Daftar 10 Makanan", key="show_classes_button"):
            st.session_state["show_classes"] = not st.session_state.get(
                "show_classes", False
            )
    if st.session_state.get("show_classes", False):
        with st.container(border=True):
            _render_classes()

    model_available = load_model() is not None
    if model_available:
        st.success("Model terlatih aktif.")
    else:
        st.info(
            "Mode simulasi aktif: `models/best_model.keras` belum tersedia. "
            "Prediksi demo bukan hasil pengenalan model."
        )

    left, right = st.columns([5, 7], gap="large")
    with left:
        with st.container(border=True):
            st.subheader("Unggah Foto Makanan")
            st.write(
                "Pilih foto hidangan dari galeri, kamera, atau gunakan salah "
                "satu skenario demo."
            )
            uploaded_photo = st.file_uploader(
                "Pilih foto makanan",
                type=["jpg", "jpeg", "png"],
                key="photo_upload",
            )
            camera_photo = None
            # Kamera hanya dibuka bila diminta, agar browser HP tidak langsung meminta izin kamera.
            if st.toggle("Ambil foto dari kamera", key="use_camera"):
                camera_photo = st.camera_input("Ambil dari Kamera", key="camera_photo")

            sample_choice = st.selectbox(
                "Foto contoh cepat",
                options=list(SAMPLES),
                key="sample_choice",
            )
            if st.button("Gunakan foto contoh", key="use_sample"):
                st.session_state["active_sample"] = sample_choice
                st.session_state.pop("analysis_result", None)
                st.session_state.pop("show_feedback_correction", None)

            sample_key = st.session_state.get("active_sample")
            selected_image: Image.Image | None = None
            source = ""
            simulation_label: str | None = None
            simulation_confidence = 0.76
            if uploaded_photo is not None:
                selected_image = _load_uploaded_image(uploaded_photo)
                source = f"unggah:{uploaded_photo.name}"
            elif camera_photo is not None:
                selected_image = _load_uploaded_image(camera_photo)
                source = "kamera"
            elif sample_key in SAMPLES:
                sample_file, simulation_label, simulation_confidence = SAMPLES[
                    sample_key
                ]
                sample_path = SAMPLE_DIR / sample_file
                source = f"contoh:{sample_key}"
                if sample_path.is_file():
                    selected_image = Image.open(sample_path).convert("RGB")
                else:
                    st.info(
                        f"Contoh {sample_key} belum memiliki foto. "
                        "Alur akan memakai prediksi demo; simpan fotonya di "
                        f"`assets/samples/{sample_file}` untuk pratinjau."
                    )

            if selected_image is not None:
                st.image(selected_image, caption="Pratinjau foto", use_container_width=True)
            elif sample_key not in SAMPLES:
                st.info(
                    "Belum ada foto dipilih. Unggah gambar, gunakan kamera, "
                    "atau pilih skenario foto contoh."
                )
            if st.button(
                "Analisis Makanan",
                type="primary",
                use_container_width=True,
                disabled=(
                    (selected_image is None and sample_key not in SAMPLES)
                    or (model_available and selected_image is None)
                ),
            ):
                st.session_state["analysis_result"] = predict_image(
                    selected_image,
                    simulation_label=simulation_label,
                    simulation_confidence=simulation_confidence,
                )
                st.session_state["analysis_source"] = source
                st.session_state.pop("show_feedback_correction", None)

        with st.container(border=True):
            st.subheader("Petunjuk foto")
            st.write(
                "Fokus pada satu hidangan utama dan gunakan pencahayaan yang "
                "cukup. Foto buram atau lebih dari satu hidangan dapat "
                "menurunkan keyakinan prediksi."
            )

    with right:
        with st.container(border=True):
            st.subheader("Hasil identifikasi")
            result = st.session_state.get("analysis_result")
            if result is None:
                st.info("Pilih foto lalu tekan **Analisis Makanan**.")
            elif result["is_simulation"]:
                st.caption("Hasil simulasi untuk pengujian alur aplikasi.")

            if result is not None and result["is_confident"]:
                name_col, confidence_col = st.columns([3, 1])
                with name_col:
                    st.success(f"Prediksi yakin: **{result['label']}**")
                with confidence_col:
                    st.metric("Keyakinan", f"{result['confidence']:.1f}%")

                st.markdown("#### Tiga prediksi teratas")
                for rank, prediction in enumerate(result["top3"], start=1):
                    st.write(
                        f"{rank}. **{prediction['label']}** — "
                        f"{prediction['score']:.1f}%"
                    )
                    st.progress(min(prediction["score"] / 100, 1.0))

                if selected_image is not None and not result["is_simulation"]:
                    if st.checkbox("Tampilkan Grad-CAM", key="show_gradcam"):
                        try:
                            heatmap = make_gradcam_heatmap(selected_image)
                        except ValueError as error:
                            st.warning(str(error))
                        else:
                            resized_heatmap = cv2.resize(
                                heatmap,
                                (selected_image.width, selected_image.height),
                            )
                            colored_heatmap = cv2.applyColorMap(
                                np.uint8(resized_heatmap * 255),
                                cv2.COLORMAP_JET,
                            )
                            colored_heatmap = cv2.cvtColor(
                                colored_heatmap, cv2.COLOR_BGR2RGB
                            )
                            overlay = Image.blend(
                                selected_image,
                                Image.fromarray(colored_heatmap),
                                alpha=0.38,
                            )
                            st.image(overlay, caption="Visualisasi Grad-CAM")

                _render_nutrition(result["label"])
                _render_feedback(
                    result,
                    st.session_state.get("analysis_source", "tidak diketahui"),
                )
            elif result is not None:
                st.warning(
                    "Makanan tidak dikenali dengan yakin "
                    f"(keyakinan tertinggi {result['confidence']:.1f}%, "
                    "di bawah ambang batas 50%)."
                )
                if st.button(
                    "Lihat Daftar 10 Kelas Makanan",
                    key="uncertain_classes",
                ):
                    st.session_state["show_classes"] = True
                    st.rerun()


if __name__ == "__main__":
    main()
