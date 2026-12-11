# Data

Folder ini hanya menyimpan dokumentasi dataset dan file anotasi. Gambar dan arsip
dataset tidak di-commit (sudah dikecualikan di `.gitignore`). Simpan gambar lokal di
`data/images/`.

## Sumber dataset

Setiap dataset yang dipakai dicatat di sini sebelum dipakai di eksperimen.

| Dataset | Lisensi | Unduh dari | Dipakai untuk | Status |
|---|---|---|---|---|
| RDD2022 | (dicek saat dipilih) | https://doi.org/10.1002/gdj3.260 | Kandidat sumber gambar + kelas kerusakan | Belum dipilih |
| RDDC2024-ID (Endurance Challenge Indonesia) | MIT | https://github.com/endurancechallengeindonesia/RDDC2024-ID | Foto contoh demo di `examples/` (5 foto split train: `rddc_2956`, `rddc_4668`, `rddc_4709`, `rddc_7051`, `rddc_7198`) | Dipakai untuk demo |

## Anotasi

Anotasi disimpan di `data/annotations/`. Format dan protokol anotasi belum disepakati.
Setelah disepakati, tulis protokolnya di `docs/annotation-protocol.md`.

Yang dibutuhkan `src/evaluate.py`: setiap sampel adalah satu pasangan (gambar, query)
dengan tepat satu kotak ground truth dalam format `(x_min, y_min, x_max, y_max)` piksel.
Format penyimpanan (JSON, CSV, COCO) bebas, asalkan dikonversi ke bentuk itu saat dimuat.

## Pembagian data

Belum ditentukan. Test set dipisahkan sebelum tuning prompt dan ambang dimulai, agar
hasil evaluasi tidak bias.
