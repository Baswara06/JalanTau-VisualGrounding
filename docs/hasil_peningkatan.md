# Hasil peningkatan akurasi: detektor terlatih sebagai pembanding

Penanggung jawab: Achmad Raffa Adhiyaksa. Semua angka dari `dataset_eval/scripts/evaluate.py`
(`results/eval_test_yolo-v2/summary.md`, `results/eval_val_yolo-v*/summary.md`). Pelatihan hanya memakai citra
split train (408 citra; tidak ada citra val atau test di data latih, dicek lewat daftar nama file). Ambang dan
pemilihan model dilakukan di val. Test dijalankan **satu kali** untuk konfigurasi yang dipilih di val.

## Ringkasan

Detektor YOLO yang dilatih di data jalan rusak mencapai Acc@0.5 test **21,7%** (CI 15,7-27,5), dibanding **15,2%**
(CI 10,2-20,6) untuk Grounding DINO zero-shot. Selisihnya 6,5 poin, dengan interval kepercayaan berpasangan per
citra 0,0 sampai 12,9: arahnya konsisten, tetapi bukti statistiknya batas, bukan kuat. Peningkatan terbesar ada di
lubang (D40: 22,0% vs 3,7%) dan kalimat jarak, ukuran, dan posisi relatif. Model ini belum memahami kalimat; ia hanya
memakai nama kelas dan aturan posisi/ukuran yang sama dengan aplikasi.

## Yang dicoba

1. **Ekspor dataset ke format YOLO** (`dataset_eval/scripts/export_yolo.py`): 408/87/88 citra, 1.270/261/261 box,
   total 1.792 box. Tidak ada nama citra yang sama antar split.
2. **`yolo-v1`**: Ultralytics 8.4.239, YOLO11s, bobot awal COCO, 960 px, batch 8, seed 42, early stopping dengan
   val. Berhenti di epoch 91 (training sempat dihentikan di epoch 48 lalu dilanjutkan dari `last.pt`).
3. **`yolo-v2`**: YOLO11m, 960 px, batch otomatis, seed 42, batas waktu 1,5 jam, berjalan 156 epoch (±87 menit).
4. **Dua cara menyusun jawaban per kalimat** (`scripts/run_yolo_predictions.py`):
   - *yolo*: semua box YOLO dari kelas yang disebut kalimat, diurutkan menurut skor (tanpa kata posisi/ukuran);
   - *hybrid*: box yang sama, lalu `_merge_overlaps` dan `_select` dari `src/predict.py` (aturan yang sama dengan
     Grounding DINO), sehingga satu-satunya beda adalah sumber kandidat box.

Perbandingan dengan model Lutfi memakai file prediksi `gdino-v2_val/test.json` apa adanya.

## Pemilihan di val

| Model (val, 218 kalimat) | Acc@0.5 [CI 95%] | AnyHit@0.5 |
|---|---|---|
| Grounding DINO (gdino-v2) | 17,2 [12,0-22,8] | 20,1 |
| yolo-v1 | 25,8 [19,3-32,3] | 53,1 |
| hybrid-yolo-v1, ambang 0,1 | 23,4 [17,2-29,5] | 24,4 |
| yolo-v2 | 26,8 [20,3-33,2] | 56,5 |
| hybrid-yolo-v2, ambang 0,1 | 24,9 [18,0-32,2] | 27,3 |

Ambang hibrida yang diuji 0,1 sampai 0,5; Acc@0.5 turun terus bila ambang naik (0,2: 18,2; 0,3: 12,0), karena box
yang dibuang tidak digantikan apa pun. Yang dipilih: `yolo-v2` dan `hybrid-yolo-v2` ambang 0,1. Selisih v1 dan v2
di val kecil dan jauh di dalam interval kepercayaan, jadi pemilihan v2 tidak kuat.

## Hasil test (satu kali)

| Model (test, 223 kalimat) | Acc@0.25 | Acc@0.5 [CI 95%] | Acc@0.75 | mIoU | AnyHit@0.5 | RejAcc | Tanpa box |
|---|---|---|---|---|---|---|---|
| Grounding DINO (gdino-v2) | 23,0 | 15,2 [10,2-20,6] | 8,3 | 16,9 | 20,3 | 0,0 | 0,0 |
| yolo-v2 | 39,6 | 21,7 [15,7-27,5] | 4,1 | 23,2 | 59,9 | 0,0 | 3,2 |
| hybrid-yolo-v2 (ambang 0,1) | 39,6 | 21,7 [15,7-27,6] | 4,1 | 22,4 | 23,5 | 66,7 | 30,4 |

Selisih terhadap Grounding DINO pada Acc@0.5 (bootstrap berpasangan per citra, 10.000 ulangan, seed 42):
yolo-v2 +6,5 poin [0,0 ; 12,9], hybrid-yolo-v2 +6,5 poin [0,9 ; 12,1].

Per tipe kalimat (Acc@0.5, test):

| Tipe | n | Grounding DINO | yolo-v2 | hybrid-yolo-v2 |
|---|---|---|---|---|
| class | 66 | 24,2 | 21,2 | 15,2 |
| abs_position | 28 | 28,6 | 25,0 | 32,1 |
| rel_position | 41 | 14,6 | 29,3 | 31,7 |
| distance | 45 | 4,4 | 20,0 | 17,8 |
| size | 37 | 2,7 | 13,5 | 18,9 |
| absent (RejAcc) | 6 | 0,0 | 0,0 | 66,7 |

Per kelas:

| Kelas | n | Grounding DINO | yolo-v2 | hybrid-yolo-v2 |
|---|---|---|---|---|
| D00 retak memanjang | 48 | 20,8 | 16,7 | 20,8 |
| D10 retak melintang | 22 | 22,7 | 9,1 | 13,6 |
| D20 retak kulit buaya | 65 | 23,1 | 29,2 | 36,9 |
| D40 lubang | 82 | 3,7 | 22,0 | 12,2 |

Per ukuran target: besar (>5%) 32,6 / 27,9 / 39,5; sedang (1-5%) 4,7 / 17,2 / 4,7; kecil (<1%) 3,0 / 17,9 / 14,9
(urutan: Grounding DINO / yolo-v2 / hybrid-yolo-v2).

## Yang naik, yang tidak

**Naik.** Lubang dan objek kecil, kelemahan terbesar Grounding DINO (D40 3,7% dan objek kecil 3,0%), naik jelas
karena detektor belajar dari data jalan. Kalimat jarak dan ukuran naik dari 4,4% dan 2,7% ke 17-20% dan 13-19%.
Box teratas yang meliputi hampir seluruh citra turun dari 7,4% kalimat (16 dari 217) menjadi 0 pada hybrid-yolo-v2
(`results/failure_analysis_yolo-v2/`).

**Tidak naik atau lebih buruk.**
- D10 (retak melintang) turun dari 22,7% ke 9,1% (yolo-v2). Hanya 119 box D10 di train, hampir seluruhnya dari data
  Indonesia, dan test hanya 22 kalimat, jadi angkanya sangat tidak stabil.
- Kalimat class sedikit lebih rendah (24,2 menjadi 21,2 untuk yolo-v2, dan 15,2 untuk hibrida karena ambang 0,1
  membuat 30,4% kalimat tidak dapat box sama sekali).
- Acc@0.75 turun (8,3 menjadi 4,1): box YOLO lebih sering ditemukan tetapi kurang pas.
- Hasil di test lebih rendah daripada di val (yolo-v2: 26,8 di val, 21,7 di test).

**Temuan paling penting untuk langkah berikutnya.** AnyHit@0.5 untuk yolo-v2 adalah 59,9%: pada sekitar 60%
kalimat, ada satu box benar di antara box yang dikembalikan, tetapi box teratas benar hanya pada 21,7%. Jadi
hambatan utamanya sekarang **memilih** box yang benar dari kandidat, bukan lagi menemukan kandidat. Pada Grounding
DINO situasinya berbeda: AnyHit-nya sendiri hanya 20,3%. Aturan hibrida menurunkan AnyHit ke 23,5% karena
membuang box dan memilih satu saja, sehingga tidak menutup selisih itu.

## Apa artinya bagi klaim "visual grounding"

Detektor terlatih ini memakai bahasa hanya untuk membaca nama kelas lalu menerapkan aturan posisi/ukuran yang
ditulis tangan. Ia tidak memahami kalimat. Perbandingannya juga tidak setara: YOLO dilatih pada data domain yang
sama dengan test (split train), sedangkan Grounding DINO dipakai zero-shot. Hasil ini menunjukkan bahwa untuk
kalimat yang sebagian besar tentang kelas dan posisi, detektor terlatih sederhana bisa lebih akurat daripada model
grounding zero-shot, tetapi belum menunjukkan pemahaman bahasa yang lebih baik. Class oracle (58,5%) menunjukkan
masih ada jarak besar yang belum tertutup oleh keduanya.

## Keterbatasan

- Test hanya 88 citra / 223 kalimat; interval kepercayaan lebar dan tumpang tindih antar model. Kalimat absent hanya 6
  (satu kalimat = 16,7 poin RejAcc), jadi RejAcc 66,7% tidak boleh ditafsirkan kuat.
- Satu seed, satu split. `yolo-v2` dihentikan oleh batas waktu, bukan oleh konvergensi; `yolo-v1` tidak dievaluasi
  di test.
- Dataset campuran India dan Indonesia; D10 hampir semua dari Indonesia.
- **Latensi dilaporkan terpisah dan tidak setara.** Pada val, yolo-v2 rata-rata 34 ms per citra; ini hampir pasti GPU laptop RTX 4050 (menurut latensinya; perangkat tidak tercatat andal di metadata) (Grounding DINO: 416 ms di file prediksi Lutfi, mesin lain). Pada test, prediksi dijalankan di CPU
  laptop yang sama: 582 ms (yolo-v2) dan 820 ms (hibrida). Angka CPU Grounding DINO yang ada (5,2 s) diukur Raihan di
  mesin berbeda, jadi tidak boleh dibandingkan langsung dengan angka ini. Kolom `device` di `*.meta.json` tidak dapat
  dipercaya (dibaca sebelum model dipindah ke GPU).
- Belum dikerjakan: fine-tuning model yang membaca kalimat (Florence-2 atau Grounding DINO), reranker di atas
  kandidat YOLO, dan integrasi ke aplikasi. Karena itu tidak ada perubahan pada `src/predict.py` atau ambang
  aplikasi. Fine-tuning Grounding DINO dikerjakan Lutfi.

## Mengulang

```powershell
# latih (data: format YOLO dari export_yolo.py, split train saja)
python -c "from ultralytics import YOLO; YOLO('yolo11m.pt').train(data='<data.yaml>', imgsz=960, seed=42, time=1.5, patience=30, batch=-1)"
# val lalu test (sekali), dari folder kerja:
.\jalankan_evaluasi_yolo.ps1 -Stage val  -Name yolo-v2
.\jalankan_evaluasi_yolo.ps1 -Stage test -Name yolo-v2 -Thr 0.1
```

Bobot hasil latih tidak di-commit. Ultralytics YOLO berlisensi AGPL-3.0 (tercantum di README bagian atribusi).
