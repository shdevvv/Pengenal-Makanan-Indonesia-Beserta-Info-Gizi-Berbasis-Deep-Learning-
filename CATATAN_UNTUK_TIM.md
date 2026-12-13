# Catatan untuk tim

## Yang baru ditambahkan
1. **`notebooks/01_training_eksperimen.ipynb`**: notebook Colab untuk seluruh bagian data, model, dan eksperimen:
   - data cleaning (gambar rusak & duplikat), distribusi kelas, split 70/15/15
   - BASE (CNN dari nol), E1 (+augmentation), E2 (MobileNetV2 beku), E3 (EfficientNetB0 fine-tune), E4 (learning rate)
   - tabel perbandingan (accuracy, precision, recall, F1, waktu training, waktu inferensi GPU dan CPU, parameter, ukuran file)
   - kurva loss/accuracy, confusion matrix, error analysis, analisis threshold, uji robustness, Grad-CAM
   - ekspor `best_model.keras` yang langsung cocok dengan `src/inference.py` (input 0-1, 224x224) dan Grad-CAM di aplikasi
2. **`app.py`**:
   - tombol **Unduh log umpan balik (CSV)**. Di Streamlit Cloud, file lokal bisa hilang saat aplikasi restart, jadi log perlu diunduh selama user testing.
   - kamera hanya dibuka lewat toggle, supaya browser HP tidak langsung meminta izin kamera.
3. **`.gitignore`**: `models/best_model.keras` tidak lagi diabaikan, supaya model ikut ter-push ke GitHub dan ter-deploy.

## Langkah berikutnya
- [ ] Jalankan notebook di Colab (GPU T4), lalu salin `best_model.keras` ke `models/`.
- [x] `requirements.txt` sudah memakai `tensorflow==2.21.0` (sama dengan versi training di Colab).
- [ ] Isi `data/tkpi_gizi.csv` dari panganku.org (kode bahan + angka asli).
- [ ] Tambahkan 4 foto contoh di `assets/samples/`.
- [ ] Deploy ke Streamlit Community Cloud, lalu coba di HP.
- [ ] User testing 10-15 orang, unduh `feedback_log.csv`.
- [ ] `code.html` hanya mockup desain, tidak dipakai aplikasi. Boleh dihapus atau dipindah ke folder `docs/`.

## Kontrak antara notebook dan aplikasi (jangan diubah salah satu pihak saja)
- Input model: gambar RGB 224x224, piksel 0-1 (sama dengan `preprocess_image()` di `src/inference.py`).
- Output model: 10 probabilitas (softmax) dengan urutan sesuai `models/class_names.json`.
- File model: `models/best_model.keras` (dari folder `outputs/models` di Drive). Ukurannya sekitar 33 MB, jadi upload lewat git (VS Code / GitHub Desktop), bukan lewat tombol upload di website GitHub yang dibatasi 25 MB.
