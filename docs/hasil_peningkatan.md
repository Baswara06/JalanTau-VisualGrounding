# Hasil peningkatan akurasi: detektor terlatih + aturan posisi

Penanggung jawab: Achmad Raffa Adhiyaksa. Angka berasal dari `dataset_eval/scripts/evaluate.py`:
`results/eval_val_hybrid-fallback/`, `results/eval_test_final/`, dan `results/eval_manual/`.

## Ringkasan

| Model (test, 217 kalimat positif) | Benar | Acc@0.5 [CI 95%] | Selisih dari Grounding DINO [CI 95%] |
|---|---|---|---|
| Grounding DINO zero-shot (model aplikasi) | 33 | 15,2 [10,2–20,6] | – |
| YOLO terlatih, tanpa kata posisi | 47 | 21,7 [15,7–27,5] | +6,5 [0,0–13,1] |
| **YOLO terlatih + aturan posisi + fallback** | **58** | **26,7 [20,3–33,5]** | **+11,5 [5,0–18,4]** |

Selisih dihitung dengan bootstrap berpasangan per citra (10.000 ulangan, seed 42). Kenaikan model terbaik
jelas di atas nol. Kenaikan ini datang dari pelatihan pada data jalan dan aturan tulisan tangan, bukan dari
pemahaman bahasa yang lebih baik. Pada 24 kalimat bebas, keunggulan itu tidak terbukti (lihat di bawah).

## Yang dicoba

1. **Data latih**: ekspor split train ke format YOLO (`dataset_eval/scripts/export_yolo.py`), 408 citra dan 1.270
   box. Tidak ada nama citra yang sama antara train, val, dan test.
2. **Detektor** (Ultralytics 8.4.239, bobot awal COCO, 960 piksel, seed 42, RTX 4050 Laptop 6 GB):
   - `yolo-v1`: YOLO11s, batch 8, berhenti di epoch 91 (early stopping);
   - `yolo-v2`: YOLO11m, batch otomatis, dibatasi 1,5 jam, 156 epoch.
3. **Cara menjawab kalimat** (`scripts/run_yolo_predictions.py`). Nama kelas dibaca dengan `src/prompts.py`:
   - `yolo`: semua box kelas itu, urut skor, kata posisi diabaikan;
   - `hybrid`: aturan posisi/ukuran yang sama dengan `src/predict.py`, box di bawah ambang dibuang;
   - `hybrid-fallback`: ambang hanya menyaring kandidat untuk aturan. Kalau tidak ada yang lolos, dipakai box
     skor tertinggi. Kalimat tanpa kata posisi dijawab seperti mode `yolo`.

## Pemilihan di val

| Konfigurasi (val, 209 kalimat positif) | Acc@0.5 [CI 95%] | Tanpa box |
|---|---|---|
| Grounding DINO | 17,2 [12,0–22,8] | 0,0 |
| `yolo`, yolo-v1 | 25,8 [19,3–32,3] | 4,3 |
| `yolo`, yolo-v2 | 26,8 [20,3–33,2] | 1,0 |
| `hybrid`, yolo-v2, ambang 0,1 | 24,9 [18,0–32,2] | 30,1 |
| `hybrid-fallback`, yolo-v2, ambang 0,07 | **30,6 [23,4–37,9]** | 1,0 |

Pada `hybrid`, 30% kalimat tidak terjawab karena semua kandidat di bawah ambang. Itu alasan fallback dibuat.
Ambang fallback dipilih dari sembilan nilai (0,01 sampai 0,3). Nilai di sekitarnya juga tinggi (0,05: 28,2;
0,1: 30,1), jadi hasilnya tidak bergantung pada satu ambang.

**Berapa kali test dipakai.** Dua kali, masing-masing sekali per konfigurasi: pertama untuk `yolo` dan `hybrid`
ambang 0,1, lalu untuk `hybrid-fallback` ambang 0,07. Konfigurasi kedua dirancang setelah hasil pertama terlihat,
tetapi masalah yang diperbaikinya sudah tampak di val dan ambangnya dipilih hanya di val. Semua hasil dilaporkan.

## Hasil test

| Model | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | RejAcc | Tanpa box |
|---|---|---|---|---|---|---|---|
| Grounding DINO | 23,0 | 15,2 | 8,3 | 16,9 | 20,3 | 0,0 | 0,0 |
| `yolo` | 39,6 | 21,7 | 4,1 | 23,2 | 59,9 | 0,0 | 3,2 |
| `hybrid`, ambang 0,1 | 39,6 | 21,7 | 4,1 | 22,4 | 23,5 | 66,7 | 30,4 |
| `hybrid-fallback` | 47,5 | 26,7 | 4,1 | 27,4 | 39,2 | 0,0 | 3,2 |

Acc@0.5 per tipe kalimat dan per kelas:

| Kelompok | n | Grounding DINO | `yolo` | `hybrid` | `hybrid-fallback` |
|---|---|---|---|---|---|
| class | 66 | 24,2 | 21,2 | 15,2 | 21,2 |
| abs_position | 28 | 28,6 | 25,0 | 32,1 | 39,3 |
| rel_position | 41 | 14,6 | 29,3 | 31,7 | 36,6 |
| distance | 45 | 4,4 | 20,0 | 17,8 | 20,0 |
| size | 37 | 2,7 | 13,5 | 18,9 | 24,3 |
| D00 retak memanjang | 48 | 20,8 | 16,7 | 20,8 | 22,9 |
| D10 retak melintang | 22 | 22,7 | 9,1 | 13,6 | 18,2 |
| D20 retak kulit buaya | 65 | 23,1 | 29,2 | 36,9 | 36,9 |
| D40 lubang | 82 | 3,7 | 22,0 | 12,2 | 23,2 |
| target kecil (<1% citra) | 67 | 3,0 | 17,9 | 14,9 | 22,4 |

### Kalimat bebas (24 kalimat test, ditulis manual)

| Model | Benar | Acc@0.5 [CI 95%] |
|---|---|---|
| Florence-2 | 6 dari 24 | 25,0 [8,7–41,7] |
| `hybrid-fallback` | 5 dari 24 | 20,8 [4,5–37,0] |
| `yolo` | 5 dari 24 | 20,8 [4,5–37,0] |
| `hybrid`, ambang 0,1 | 4 dari 24 | 16,7 [4,3–28,0] |
| Grounding DINO | 3 dari 24 | 12,5 [0,0–30,4] |
| OWLv2 | 1 dari 24 | 4,2 [0,0–12,0] |

Satu kalimat bernilai 4,2 poin, jadi urutan ini tidak bisa dianggap pasti. Pada 8 dari 24 kalimat, metode berbasis
YOLO tidak menjawab karena kalimatnya tidak menyebut nama kelas yang dikenal, misalnya "the rough crumbling
surface". Semua model dijalankan tanpa ambang tambahan.

## Yang naik dan yang tidak

- **Naik**: lubang (3,7 ke 23,2), target kecil (3,0 ke 22,4), kalimat jarak, ukuran, dan posisi relatif. Box
  teratas yang menutupi hampir seluruh citra turun dari 16 kalimat menjadi 0
  (`results/failure_analysis_final/`).
- **Tidak naik**: kalimat class (24,2 ke 21,2) dan D10 (22,7 ke 18,2; train hanya punya 119 box D10).
- **Lebih buruk**: Acc@0.75 turun dari 8,3 ke 4,1, artinya box lebih sering kena tetapi kurang pas.
- **Penolakan**: `hybrid-fallback` selalu menjawab, sehingga RejAcc 0,0. `hybrid` menolak 4 dari 6 kalimat absent,
  tetapi juga tidak menjawab 30% kalimat yang objeknya ada.

## Arti untuk klaim "visual grounding"

Metode ini memakai bahasa hanya untuk nama kelas dan sembilan relasi posisi/ukuran. Perbandingannya juga tidak
setara: YOLO dilatih pada data sedomain, sedangkan Grounding DINO zero-shot. Kesimpulan yang didukung data: untuk
kalimat kelas dan posisi yang terstruktur, detektor terlatih kecil ditambah aturan lebih akurat daripada model
grounding zero-shot. Untuk kalimat bebas, buktinya belum cukup.

## Keterbatasan

- Split dipisah per citra, bukan per lokasi. Karena sebagian citra berasal dari rekaman jalan yang sama, beberapa citra val/test Indonesia punya kembaran lokasi di data latih: 6 dari 90 punya kemiripan kosinus fitur ResNet-18 di atas 0,75 dengan citra train (3 di atas 0,80). Skor model yang di-fine-tune bisa sedikit terlalu optimistis.
- Test hanya 88 citra, satu seed, satu split. Kalimat absent hanya 6.
- Val dipakai untuk memilih checkpoint, model, dan ambang, jadi angka val cenderung terlalu optimistis.
- Kalimat template dibuat dengan aturan geometri yang mirip dengan aturan pemilihan box, sehingga kalimat posisi
  di test menguntungkan metode berbasis aturan (termasuk Grounding DINO versi aplikasi).
- D10 hampir semua berasal dari data Indonesia.
- Latensi: `yolo-v2` rata-rata 34 ms per citra saat run val dan 582–893 ms saat run test di CPU. Run val
  kemungkinan besar memakai GPU, tetapi perangkatnya salah tercatat di `*.meta.json` versi lama. Angka ini belum
  boleh dibandingkan dengan latensi model lain, yang diukur di mesin berbeda.
- Belum dipakai di aplikasi. Angka di laporan untuk aplikasi tetap angka Grounding DINO.

## Mengulang

```bash
python dataset_eval/scripts/export_yolo.py --ann data/annotations/annotations.json --data <folder gambar> --out yolo_export
python -c "from ultralytics import YOLO; YOLO('yolo11m.pt').train(data='yolo_export/data.yaml', imgsz=960, epochs=200, time=1.5, patience=30, batch=-1, seed=42)"
python scripts/run_yolo_predictions.py --weights best.pt --queries data/annotations/queries.json --images-root <folder gambar> \
    --split val --mode hybrid-fallback --min-score 0.01 --select-thr 0.07 --out preds/hybrid-fallback-yolo-v2_val.json
python dataset_eval/scripts/evaluate.py --queries data/annotations/queries.json --split val --gallery 0 \
    --pred hybrid-fallback=preds/hybrid-fallback-yolo-v2_val.json --out results/eval_val_hybrid-fallback
```

Bobot tidak di-commit. Ultralytics YOLO berlisensi AGPL-3.0 (lihat atribusi di README).
