# NusaGizi AI — Pengenal Makanan Indonesia & Info Gizi

Aplikasi web Streamlit untuk mencoba pengenalan 10 makanan Indonesia dan
melihat perkiraan nilai gizi berdasarkan data TKPI yang Anda lengkapi.

## Instalasi

Gunakan Python 3.10 atau yang lebih baru, buat lingkungan virtual, lalu pasang
dependensi:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Jalankan aplikasi dari folder proyek:

```powershell
streamlit run app.py
```

Tanpa `models/best_model.keras`, aplikasi memakai prediksi simulasi yang
ditandai di antarmuka. Untuk inferensi sebenarnya, letakkan model Keras yang
outputnya mengikuti urutan kelas di `models/class_names.json`. Foto contoh
opsional dapat diletakkan di `assets/samples/` sesuai nama pada README folder
tersebut.

## Data gizi

`data/tkpi_gizi.csv` adalah template kosong per 100 g. Isi kode bahan dan
angka zat gizi, lalu verifikasi setiap nilai melalui [Panganku](https://panganku.org/)
sebelum dipakai. Nilai porsi dihitung secara proporsional dari nilai per 100 g;
hasilnya perkiraan dan dapat berbeda dari resep atau porsi hidangan sebenarnya.

## Dataset dan sitasi

- Dataset gambar: *Indonesian Food Image*, Mendeley Data, lisensi CC BY 4.0.
  Cantumkan sitasi/DOI dan versi dataset yang benar-benar digunakan pada
  eksperimen atau publikasi proyek.
- Data komposisi pangan: Kementerian Kesehatan Republik Indonesia, *Tabel
  Komposisi Pangan Indonesia (TKPI)*, dirujuk melalui
  [Panganku](https://panganku.org/). Verifikasi kode bahan dan angka terhadap
  sumber tersebut sebelum mengisi CSV.

## Struktur ringkas

- `app.py`: antarmuka dua kolom, alur analisis, tabel gizi, dan umpan balik.
- `src/inference.py`: preprocessing 224×224, inferensi Top-3, threshold 50%,
  simulasi, dan Grad-CAM opsional.
- `src/nutrition.py`: pembacaan template TKPI dan kalkulasi porsi.
- `src/feedback.py`: penambahan umpan balik ke `data/feedback_log.csv`.
