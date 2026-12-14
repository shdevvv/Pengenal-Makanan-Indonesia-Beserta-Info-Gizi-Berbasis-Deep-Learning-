# NusaGizi AI — Pengenal Makanan Indonesia & Info Gizi

Aplikasi web dengan antarmuka React dan API Python untuk mencoba pengenalan
10 makanan Indonesia, estimasi gizi TKPI, dan pencatatan umpan balik.

## Prasyarat

- Python 3.10–3.12
- Node.js 20 atau lebih baru

## Instalasi backend

Dari folder proyek:

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Di Windows, jika instalasi TensorFlow gagal karena panjang path file, pindahkan
proyek ke folder dengan path lebih pendek atau aktifkan dukungan Win32 Long
Paths, lalu ulangi instalasi dependensi.

Jalankan API:

```powershell
uvicorn backend.main:app --reload
```

API tersedia di `http://127.0.0.1:8000`; dokumentasi interaktif ada di
`http://127.0.0.1:8000/docs`.

## Instalasi frontend

Di terminal lain:

```powershell
cd frontend
npm install
npm run dev
```

Buka `http://127.0.0.1:5173`. Vite meneruskan permintaan `/api` ke backend
lokal di port 8000.

## Model inferensi

Taruh model Keras terlatih di `models/best_model.keras`. Urutan output model
harus sama dengan `models/class_names.json`, dan preprocessing di API harus
disesuaikan dengan preprocessing saat training. Jika model atau runtime
TensorFlow belum tersedia, API tetap berjalan dalam mode demo dan foto contoh
menghasilkan simulasi. Foto unggahan tidak diberi prediksi simulasi; API
mengembalikan pesan bahwa model belum siap sampai dependensi dan model tersedia.

## Data gizi

`data/tkpi_gizi.csv` adalah template per 100 g. Isi kode bahan dan angka zat
gizi, lalu verifikasi setiap nilai melalui [Panganku](https://panganku.org/)
sebelum dipakai. Nilai porsi dihitung secara proporsional dan merupakan
perkiraan, bukan hasil menimbang hidangan pada foto atau saran medis/diet.

## Dataset dan sitasi

- Dataset gambar: *Indonesian Food Image*, Mendeley Data, lisensi CC BY 4.0.
  Gunakan DOI dan versi dataset yang benar-benar dipakai pada eksperimen.
- Data komposisi pangan: Kementerian Kesehatan Republik Indonesia, *Tabel
  Komposisi Pangan Indonesia (TKPI)*, dirujuk melalui
  [Panganku](https://panganku.org/).

Dataset mentah berukuran besar disimpan lokal di `datasets/raw/` dan tidak
disertakan di Git. Pembagian train/validation/test dapat disimpan di
`datasets/processed/`.

## Arsitektur

- `frontend/`: React + Vite, UI responsif, unggah/kamera, pratinjau, hasil,
  tabel gizi, dan feedback.
- `backend/main.py`: FastAPI endpoints untuk health, kelas, inferensi,
  Grad-CAM, gizi, dan feedback.
- `src/`: logika Python inferensi, kalkulasi TKPI, dan pencatatan feedback.
- `models/`: model terlatih dan urutan nama kelas.
- `data/`: template TKPI dan `feedback_log.csv`.
