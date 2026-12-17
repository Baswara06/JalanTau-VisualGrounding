# Hasil peningkatan akurasi: detektor terlatih + aturan posisi

Penanggung jawab: Achmad Raffa Adhiyaksa. Angka berasal dari `dataset_eval/scripts/evaluate.py`:
`results/eval_val_hybrid-fallback/`, `results/eval_test_final/`, `results/eval_manual/` (yolo-v2) serta
`results/eval_val_yolo-v3/`, `results/eval_test_yolo-v3/`, `results/eval_manual_yolo-v3/`, dan
`results/failure_analysis_yolo-v3/` (yolo-v3).

## Ringkasan

| Model (test, 217 kalimat positif) | Benar | Acc@0.5 [CI 95%] | Selisih dari Grounding DINO [CI 95%] |
|---|---|---|---|
| Grounding DINO zero-shot (model aplikasi) | 33 | 15,2 [10,2–20,6] | – |
| YOLO terlatih, tanpa kata posisi | 47 | 21,7 [15,7–27,5] | +6,5 [0,0–13,1] |
| YOLO terlatih (yolo-v2, 408 citra) + aturan posisi + fallback | 58 | 26,7 [20,3–33,5] | +11,5 [5,0–18,4] |
| **yolo-v3 (data latih diperluas) + aturan posisi + fallback** | **80** | **36,9 [30,6–43,4]** | **+21,7 [14,4–28,9]** |

Selisih dihitung dengan bootstrap berpasangan per citra (10.000 ulangan, seed 42). Selisih yolo-v3 dari yolo-v2
adalah +10,1 [3,1–17,2]. Kenaikan model terbaik jelas di atas nol. Kenaikan ini datang dari pelatihan pada data jalan dan aturan tulisan tangan, bukan dari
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

**Berapa kali test dipakai.** Tiga kali, masing-masing sekali per konfigurasi: pertama untuk `yolo` dan `hybrid`
ambang 0,1, lalu untuk `hybrid-fallback` ambang 0,07 (yolo-v2), lalu untuk yolo-v3 ambang 0,03. Konfigurasi kedua dirancang setelah hasil pertama terlihat,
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

## yolo-v3: data latih diperluas

**Data.** yolo-v2 dilatih pada 408 citra. Untuk yolo-v3 ditambahkan citra berlabel dari RDDC2024-ID (lisensi MIT,
sumber sama dengan 300 citra Indonesia yang sudah dipakai), hanya ke data latih; val (87 citra) dan test (88 citra)
tidak berubah. Dari 7.101 citra berlabel di RDDC2024-ID, 300 dibuang karena sudah dipakai, 2.006 karena mirip
citra val atau test Indonesia (kosinus fitur ResNet-18 grid 3x3 di atas 0,60 atau jarak dHash di bawah ambang),
153 karena nyaris kembar dengan citra lain yang dipertahankan, dan 388 karena tidak punya box sah (sisi pendek
< 8 piksel atau luas < 0,05% citra). Sisanya **4.254 citra baru**, digabung dengan 408 citra latih lama (citra India
diulang 4 kali): 5.256 baris per epoch. Skripnya `dataset_eval/scripts/extend_train_rddc.py`; daftar id yang
dipakai tersimpan di `selection.json` hasil skrip.

**Pemeriksaan kebocoran.** Tidak ada nama berkas data latih yang sama dengan citra val atau test (diperiksa dari
`train.txt`). Pasangan citra dengan skor kemiripan di atas sekitar 0,75 diperiksa mata dan memang jalan yang sama,
sehingga ambang 0,60 dipilih konservatif. Penyaringan hanya membandingkan dengan val dan test Indonesia, jadi ia
**tidak menjamin** tidak ada lokasi yang sama, dan tidak memeriksa citra India.

**Pelatihan.** YOLO11m, bobot awal COCO, 960 piksel, seed 42, AdamW otomatis, batas waktu 6 jam, berhenti sendiri
di epoch 58 (target epoch menyusut dari 100 karena batas waktu; early stopping tidak aktif), batch otomatis 2
(memori GPU), satu proses pembaca data (laptop 11,7 GB RAM). mAP50 val `best.pt` 0,287 (yolo-v2 terbaik 0,180,
yolo-v1 0,197). Skripnya `dataset_eval/scripts/train_yolo_v3.py`. Bobot yang dievaluasi
punya SHA256 `3a4e75e681106d4049df6c092dd42b6838514f026232cc6e420b5ca4a8546112`.

**Pemilihan di val** (hibrida-fallback, Acc@0.5 val, 209 kalimat positif; aturan: test hanya dijalankan bila
terbaik di val melampaui yolo-v2, 30,6):

| Ambang | 0,01 | 0,02 | 0,03 | 0,05 | 0,07 | 0,1 | 0,15 | 0,2 | 0,3 |
|---|---|---|---|---|---|---|---|---|---|
| Acc@0.5 val | 30,1 | 33,0 | **33,5** | 31,1 | 32,5 | 32,5 | 31,6 | 30,6 | 29,2 |

Terbaik 0,03 (33,5 [26,3–41,1]). Semua ambang berada dalam rentang 4,3 poin, jadi pemilihan ambang tidak
menentukan hasil; ambang 0,07 yang dipakai yolo-v2 akan memberi 32,5. Test dijalankan satu kali dengan ambang 0,03.

**Hasil test** (217 kalimat positif, 6 absent; lihat `results/eval_test_yolo-v3/summary.md`):

| Model | Acc@0.25 | Acc@0.5 [CI 95%] | Acc@0.75 | mIoU | AnyHit@0.5 | RejAcc | Tanpa box |
|---|---|---|---|---|---|---|---|
| yolo-v3, hibrida-fallback, ambang 0,03 | 56,7 | **36,9 [30,6–43,4]** | 11,5 | 35,1 | 42,4 | 0,0 | 2,3 |

Per tipe kalimat (yolo-v3 vs yolo-v2): class 50,0 vs 21,2; abs_position 53,6 vs 39,3; distance 20,0 vs 20,0;
size 32,4 vs 24,3; **rel_position 26,8 vs 36,6 (turun)**. Per kelas: D00 41,7 vs 22,9; D10 40,9 vs 18,2; D20 47,7
vs 36,9; D40 (lubang) 24,4 vs 23,2. Per sumber: India 36,5 vs 22,1; Indonesia 37,2 vs 31,0.
Kegagalan (dari 137 gagal): menunjuk area tanpa kerusakan 56, box meleset 64, menunjuk kerusakan lain 12, tanpa
box 5 (yolo-v2: 69, 67, 16, 7). Box top-1 yang menutupi hampir seluruh citra: 2 (0,9%); box sangat kecil
(< 0,2% citra): 23 (10,6%), terutama lubang. Pada 24 kalimat bebas: 6 benar (25,0 [12,5–36,4]), setara dengan
Florence-2, dan 10 dari 24 tidak dijawab karena tidak menyebut nama kelas (41,7%).

**Yang belum dijelaskan.** Citra India naik dari 22,1 ke 36,5 padahal data baru seluruhnya Indonesia. Kami tidak
menyelidikinya. Kemungkinannya detektor secara umum lebih baik karena data 11 kali lebih banyak, tetapi
kemiripan lokasi antar citra India (yang tidak kami periksa) belum bisa dikesampingkan. Turunnya rel_position
juga belum diselidiki. Latensi yolo-v3 (48 ms test, GPU) tidak boleh dibandingkan dengan 582–893 ms milik
yolo-v2 yang tercatat di CPU atau dengan perangkat yang salah tercatat.

**Varian "objek tidak ditemukan"** (box dibuang bila skor teratas < ambang), diukur di val saja: Acc@0.5 32,5
(asli 33,5), RejAcc 44,4 (asli 33,3), kalimat tanpa jawaban 12,4% (asli 3,3%). Varian ini belum diuji di test dan
belum dipakai.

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
- Aplikasi memakai yolo-v3 bila bobotnya ada (`src/yolo_backend.py`), selain itu Grounding DINO. Angka aplikasi
  adalah angka konfigurasi yang dipakai.

## Mengulang

```bash
python dataset_eval/scripts/export_yolo.py --ann data/annotations/annotations.json --data <folder gambar> --out yolo_export
python -c "from ultralytics import YOLO; YOLO('yolo11m.pt').train(data='yolo_export/data.yaml', imgsz=960, epochs=200, time=1.5, patience=30, batch=-1, seed=42)"
# yolo-v3: perluas data latih dan latih (path di dua skrip ini khusus laptop Raffa; lihat --help dan konstanta di atas file)
python dataset_eval/scripts/extend_train_rddc.py --help
python dataset_eval/scripts/train_yolo_v3.py
python scripts/run_yolo_predictions.py --weights best.pt --queries data/annotations/queries.json --images-root <folder gambar> \
    --split val --mode hybrid-fallback --min-score 0.01 --select-thr 0.07 --out preds/hybrid-fallback-yolo-v2_val.json
python dataset_eval/scripts/evaluate.py --queries data/annotations/queries.json --split val --gallery 0 \
    --pred hybrid-fallback=preds/hybrid-fallback-yolo-v2_val.json --out results/eval_val_hybrid-fallback
```

Bobot tidak di-commit. Ultralytics YOLO berlisensi AGPL-3.0 (lihat atribusi di README).
