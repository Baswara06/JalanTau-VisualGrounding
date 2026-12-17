# Data

Folder ini hanya menyimpan dokumentasi dataset dan file anotasi. Gambar dan arsip
dataset tidak di-commit (sudah dikecualikan di `.gitignore`). Simpan gambar lokal di
`data/images/`.

## Sumber dataset

Setiap dataset yang dipakai dicatat di sini sebelum dipakai di eksperimen.

| Dataset | Lisensi | Unduh dari | Dipakai untuk | Status |
|---|---|---|---|---|
| RDD2022 | Tidak tercantum; dipakai untuk keperluan akademik nonkomersial dan disitasi (Arya dkk., 2024) | https://doi.org/10.1002/gdj3.260 | 300 citra India; 2 foto contoh demo di `examples/` (`India_004065`, `India_007611`, split train) | Dipakai |
| RDDC2024-ID (Endurance Challenge Indonesia) | MIT | https://github.com/endurancechallengeindonesia/RDDC2024-ID | 300 citra Indonesia untuk evaluasi dan pelatihan detektor; 4.254 citra berlabel tambahan hanya untuk data latih yolo-v3 (setelah membuang citra yang mirip val/test Indonesia, nyaris kembar, atau tanpa box sah; daftar id di `selection.json` hasil `dataset_eval/scripts/extend_train_rddc.py`; gambar tidak ada di repositori); foto contoh demo di `examples/` (8 foto split train: `rddc_1060`, `rddc_2078`, `rddc_2956`, `rddc_3872`, `rddc_4668`, `rddc_4709`, `rddc_7051`, `rddc_7198`; 3 foto split val untuk pasangan demo YOLO: `rddc_277`, `rddc_2367`, `rddc_6787`) | Dipakai |
| Wikimedia Commons, [Rambu Hati Hati Banyak Jalan Berlubang di Ambal Kebumen](https://commons.wikimedia.org/wiki/File:Rambu_Hati_Hati_Banyak_Jalan_Berlubang_Di_Ambal_Kebumen.jpg) oleh SATELIT BM9 | CC0 | tautan di kolom pertama | Contoh demo `examples/kebumen_rambu.jpg` (diperkecil) | Dipakai |
| Wikimedia Commons, [Foto Jalan Rusak di Suatu Daerah Kota Surabaya](https://commons.wikimedia.org/wiki/File:Foto_Jalan_Rusak_di_Suatu_Daerah_Kota_Surabaya.jpg) oleh MR Bang Jago | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | tautan di kolom pertama | Contoh demo `examples/surabaya_retak.jpg` (diperkecil) | Dipakai |
| Wikimedia Commons, [Schlagloch zwischen Friedrichsfeld und Grenzhof.JPG](https://commons.wikimedia.org/wiki/File:Schlagloch_zwischen_Friedrichsfeld_und_Grenzhof.JPG) oleh 4028mdk09 | CC BY-SA 3.0 | tautan di kolom pertama | Foto di bagian "Kenapa JalanTau" (`assets/pothole.jpg`, diperkecil) | Dipakai |
| RDDC2024-ID (potongan foto) | MIT | https://github.com/endurancechallengeindonesia/RDDC2024-ID | Foto empat jenis kerusakan di halaman muka: `assets/jenis-lubang.jpg` (dari `rddc_7705.jpg`), `assets/jenis-memanjang.jpg` (dari `rddc_4585.jpg`), `assets/jenis-melintang.jpg` (dari `rddc_4061.jpg`), `assets/jenis-buaya.jpg` (dari `rddc_5733.jpg`) | Dipakai |

## Anotasi

Anotasi disimpan di `data/annotations/` dalam dua file:

- `annotations.json`
- `queries.json`

Protokol anotasinya ada di `ANNOTATION_PROTOCOL.md`.

Yang dibutuhkan `src/evaluate.py`: setiap sampel adalah satu pasangan (gambar, query)
dengan tepat satu kotak ground truth dalam format `(x_min, y_min, x_max, y_max)` piksel.
Format penyimpanan (JSON, CSV, COCO) bebas, asalkan dikonversi ke bentuk itu saat dimuat.

## Pembagian data

Pembagian dilakukan per citra dengan rasio 70/15/15, distratifikasi berdasarkan negara dan
kelas dominan, dengan seed 42:

| Split | Jumlah citra |
|---|---|
| Train | 408 |
| Val | 87 |
| Test | 88 |

Test set dipisahkan sebelum tuning prompt dan ambang dimulai, agar hasil evaluasi tidak bias.
