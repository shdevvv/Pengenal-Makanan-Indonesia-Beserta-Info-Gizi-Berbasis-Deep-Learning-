# Notebook training

`01_training_eksperimen.ipynb` — jalankan di Google Colab (GPU T4). Isinya:
data cleaning, split 70/15/15, baseline + 3-4 eksperimen, tabel perbandingan,
kurva training, confusion matrix, error analysis, analisis threshold, uji
robustness, Grad-CAM, dan ekspor `best_model.keras`.

Setelah selesai:
1. Salin `best_model.keras` dari folder output di Drive ke `models/`.
2. Samakan versi `tensorflow` di `requirements.txt` dengan versi yang dicetak notebook.
3. Simpan notebook beserta outputnya ke folder ini sebagai bukti eksperimen.

Model menerima gambar RGB 224x224 dengan piksel 0-1, sama dengan
`preprocess_image()` di `src/inference.py`; preprocessing khusus tiap
pretrained model sudah ada di dalam model.
