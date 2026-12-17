# Dataset dan Evaluasi

Penanggung jawab: Achmad Raffa Adhiyaksa. Semua angka berasal dari `dataset_eval/scripts/evaluate.py`
(`results/eval_test_semua/`, `results/eval_test_final/`, `results/eval_manual/`) dan `dataset_eval/results/`. Ambang skor dipilih di split val,
test dijalankan satu kali per konfigurasi.

## 1. Dataset

### Sumber

| Sumber | Asal | Isi | Lisensi |
|---|---|---|---|
| India | RDD2022 (Arya dkk., 2024), sampel 300 citra yang punya lebih dari satu kerusakan, seed 42 | 283 citra terpakai | lihat `data/README.md` |
| Indonesia | RDDC2024-ID (Endurance Challenge Indonesia), subset 300 citra | 300 citra terpakai | MIT |

Empat kelas dipakai: D00 retak memanjang, D10 retak melintang, D20 retak kulit buaya, D40 lubang.
Label lain (D01, D11, D43, D44, D50, `other`) dibuang karena jumlahnya sedikit dan tidak konsisten antar
negara. Box dibuang juga bila sisi terpendeknya kurang dari 8 piksel atau luasnya kurang dari 0,05% citra.
Hasil akhir: **583 citra, 1.792 box**. Rincian yang dibuang ada di `dataset_eval/results/dataset_stats/stats.md`.

### Dari deteksi menjadi visual grounding

Box dataset asli (dari RDD2022 dan RDDC2024-ID) dipakai apa adanya, lalu tiap citra diberi kalimat yang merujuk
tepat satu box. Aturan intinya: kalau sebuah kalimat bisa cocok ke lebih dari satu box, kalimat itu tidak dibuat.

| Tipe kalimat | Contoh | Syarat |
|---|---|---|
| class | "the pothole" | kelas itu hanya satu di citra |
| abs_position | "the pothole on the left side of the image" | pusat box di sepertiga kiri/tengah/kanan yang tidak dipakai box sekelas lain |
| rel_position | "the leftmost pothole" | selisih posisi x ke box sekelas berikutnya minimal 8% lebar |
| distance | "the pothole closest to the camera" | selisih tepi bawah minimal 6% tinggi (kamera dashcam: makin bawah makin dekat) |
| size | "the largest pothole" | rasio luas ke kandidat berikutnya minimal 1,5 kali |
| absent | "the pothole" pada citra tanpa lubang | target kosong, model seharusnya tidak menjawab |

Tiap kalimat punya versi Inggris (masukan model) dan Indonesia. Total **1.457 kalimat**. Di luar jumlah itu, ada
**24 kalimat bebas** untuk citra test yang ditulis Raffa (`data/annotations/queries_manual_only.json`) dan dievaluasi terpisah.
Aturan lengkap di `data/annotations/ANNOTATION_PROTOCOL.md`.

### Pembagian data

Split per citra (semua kalimat dari satu citra masuk split yang sama, jadi tidak ada citra yang sama di dua split), proporsi
70/15/15, distratifikasi menurut sumber dan kelas dominan, `seed = 42`.

| Split | Citra | Box | Kalimat |
|---|---|---|---|
| train | 408 | 1.270 | 1.016 |
| val | 87 | 261 | 218 |
| test | 88 | 261 | 223 |

Val dipakai untuk memilih ambang skor dan prompt. Test hanya dijalankan sekali per konfigurasi final.

### Masalah data dan penanganannya

Rincian dan angkanya ada di `dataset_eval/docs/data_issues.md`. Ringkasannya:

- **Kelas tidak seimbang.** D40 40,8% box, D10 hanya 9,5%, dan 165 dari 171 box D10 berasal dari data
  Indonesia. Penanganan: split distratifikasi, skor dilaporkan per kelas dan per sumber, interval
  kepercayaan 95% dihitung dengan bootstrap per citra.
- **Citra buram atau berkabut.** 59 citra ditandai (persentil ke-10 variansi Laplacian), 6 di antaranya di test.
  Citra tidak dibuang karena kabut dan kamera berguncang adalah kondisi lapangan, dan membuang citra setelah
  split mengubah test set.
- **Box saling tumpang tindih.** 143 dari 583 citra punya minimal sepasang box yang tumpang tindih lebih dari
  separuh luas box yang lebih kecil. Kalimat hanya dibuat bila targetnya bisa dibedakan.
- **Objek kecil.** 372 dari 1.792 box (20,8%) luasnya kurang dari 0,5% citra. Karena itu Acc@0.25 dan Acc@0.5
  dilaporkan berdampingan.

### Keterbatasan

- Split dipisah per citra, bukan per lokasi. Karena sebagian citra berasal dari rekaman jalan yang sama, beberapa citra val/test Indonesia punya kembaran lokasi di data latih: 6 dari 90 punya kemiripan kosinus fitur ResNet-18 di atas 0,75 dengan citra train (3 di atas 0,80). Skor model yang di-fine-tune bisa sedikit terlalu optimistis.
- Box berasal dari dataset publik, bukan anotasi kami, jadi IoU antar-anotator untuk box tidak dihitung.
  Yang dicek silang adalah kalimat manual (`dataset_eval/scripts/crosscheck.py`). **Pemeriksaan silang 10
  kalimat belum dilakukan**, jadi belum ada angka kesepakatan.
- Dataset India dan Indonesia punya kondisi jalan berbeda. D10 hampir seluruhnya dari Indonesia, sehingga
  angka D10 pada dasarnya angka untuk citra Indonesia.
- Kalimat absent hanya 6 di test, jadi satu kalimat mengubah RejAcc 16,7 poin.

## 2. Evaluasi

### Metrik

Acc@0.5: kalimat dianggap benar bila box teratas punya IoU minimal 0,5 dengan target (Acc@0.25 dan Acc@0.75
juga dilaporkan). mIoU: rata-rata IoU box teratas. AnyHit@0.5: ada tidaknya box benar di antara semua
box yang dikembalikan. RejAcc: pada kalimat absent, proporsi kalimat yang
dijawab dengan tidak ada box. Interval kepercayaan 95% memakai bootstrap per citra (1.000 ulangan).

### Tabel hasil (test, 223 kalimat, ambang dipilih di val)

| Model | Acc@0.25 | Acc@0.5 [CI 95%] | Acc@0.75 | mIoU | AnyHit@0.5 | RejAcc | Latensi GPU (ms) |
|---|---|---|---|---|---|---|---|
| Grounding DINO tiny (prompt nama kelas + aturan posisi) | 23,0 | 15,2 [10,2-20,6] | 8,3 | 16,9 | 20,3 | 0,0 | 456 |
| Grounding DINO, kalimat Indonesia | 23,0 | 15,2 [10,2-20,6] | 8,3 | 16,9 | 20,3 | 0,0 | 512 |
| OWLv2 | 18,0 | 11,1 [6,6-16,0] | 4,1 | 13,5 | 30,4 | 0,0 | 660 |
| Florence-2 | 16,6 | 8,3 [4,8-12,1] | 3,2 | 12,4 | 10,1 | 0,0 | 768 |
| YOLO terlatih yolo-v3 + aturan posisi + fallback (`docs/hasil_peningkatan.md`) | 56,7 | 36,9 [30,6-43,4] | 11,5 | 35,1 | 42,4 | 0,0 | 48 (GPU, lihat catatan) |
| YOLO terlatih yolo-v2 (408 citra) + aturan posisi + fallback | 47,5 | 26,7 [20,3-33,5] | 4,1 | 27,4 | 39,2 | 0,0 | belum sebanding |
| Acak | 0,9 | 0,0 | 0,0 | 1,3 | 0,0 | 0,0 | - |
| Center prior | 5,5 | 0,5 [0,0-1,5] | 0,0 | 7,0 | 0,5 | 0,0 | - |
| Class oracle (box dan kelas sempurna, tanpa kata posisi) | 59,0 | 58,5 [52,0-65,6] | 58,5 | 58,8 | 58,5 | 100,0 | - |

Baris YOLO dilatih pada split train; model lain zero-shot. Baseline dievaluasi tanpa ambang
(`dataset_eval/results/eval_baselines/`). Latensi GPU dari kolom `latency_ms` file prediksi Lutfi. Latensi CPU belum masuk tabel ini:
rata-rata 5,2 detik per pencarian di laptop Raihan (i7-13700H, tanpa GPU), lihat `docs/model-notes.md`.

Dua hal yang perlu dibaca bersama tabel:

1. Hasil Grounding DINO untuk kalimat Inggris dan Indonesia **sama persis** pada ke-223 kalimat (box dan skor
   identik). Ini wajar karena kalimat Indonesia diterjemahkan lebih dulu, lalu hanya nama kelas yang dikirim
   ke model dan aturan posisi/ukuran diterapkan sesudahnya. Bukan berarti model memahami bahasa Indonesia
   secara langsung.
2. RejAcc 0,0 untuk semua model dan baseline selain class oracle: tidak ada yang menolak kalimat tentang kerusakan yang tidak ada.

### Rincian per kelompok (Acc@0.5, test)

Per tipe kalimat:

| Tipe | n | Grounding DINO | OWLv2 | Florence-2 | Class oracle |
|---|---|---|---|---|---|
| class | 66 | 24,2 | 18,2 | 15,2 | 100,0 |
| abs_position | 28 | 28,6 | 14,3 | 17,9 | 50,0 |
| rel_position | 41 | 14,6 | 12,2 | 4,9 | 36,6 |
| distance | 45 | 4,4 | 2,2 | 2,2 | 33,3 |
| size | 37 | 2,7 | 5,4 | 0,0 | 45,9 |

Per kelas kerusakan:

| Kelas | n | Grounding DINO | OWLv2 | Florence-2 |
|---|---|---|---|---|
| D00 retak memanjang | 48 | 20,8 | 18,8 | 16,7 |
| D10 retak melintang | 22 | 22,7 | 18,2 | 9,1 |
| D20 retak kulit buaya | 65 | 23,1 | 4,6 | 10,8 |
| D40 lubang | 82 | 3,7 | 9,8 | 1,2 |

Per ukuran box target:

| Ukuran | n | Grounding DINO | OWLv2 | Florence-2 |
|---|---|---|---|---|
| besar (>5% citra) | 86 | 32,6 | 14,0 | 18,6 |
| sedang (1-5%) | 64 | 4,7 | 10,9 | 3,1 |
| kecil (<1%) | 67 | 3,0 | 7,5 | 0,0 |

Per sumber: India 9,6% (n=104), Indonesia 20,4% (n=113) untuk Grounding DINO.

Pada 24 kalimat bebas: Florence-2 benar 6, yolo-v3 + aturan 6, yolo-v2 + aturan 5, Grounding DINO 3, OWLv2 1. Sampelnya terlalu kecil
untuk menentukan urutan model (satu kalimat = 4,2 poin).

Grafik akurasi terhadap ambang skor per model: `results/eval_test_semua/threshold_<model>.png`.

### Kategori kegagalan (Grounding DINO, kalimat positif yang gagal pada Acc@0.5)

| Kategori | Jumlah | Arti |
|---|---|---|
| wrong_region | 123 | box menunjuk area tanpa kerusakan |
| poor_localization | 38 | objek benar tetapi box meleset (IoU 0,1 sampai 0,5) |
| wrong_instance | 23 | menunjuk kerusakan lain di citra yang sama |
| no_prediction | 0 | |

AnyHit@0.5 hanya 20,3%: pada sekitar 80% kalimat tidak ada satu pun box yang dikembalikan model yang benar. Jadi kegagalan lebih banyak datang dari kandidat box yang salah atau terlalu luas daripada dari kata posisi saja. Angka ini dihitung pada box keluaran akhir (setelah aturan posisi), jadi bukan angka kandidat mentah. Lubang (D40) dan
objek kecil adalah kelemahan terbesar: 3,7% untuk D40 dan 3,0% untuk objek di bawah 1% citra.

### Contoh sukses dan gagal (Grounding DINO, test)

Gambar overlay ada di `results/contoh_sukses_gagal/`. Hijau: target, kuning: kerusakan lain di citra,
merah: box yang dikembalikan model.

**Sukses**

1. `img000501_q2`, "the longitudinal crack on the road surface" (Indonesia). IoU 0,99, skor 0,69. Retak memanjang besar (26% citra) dan jelas, model mengembalikan satu box yang hampir sama dengan target, sehingga prompt nama kelas sudah cukup.
2. `img000003_q0`, "the rightmost longitudinal crack" (India). IoU 0,90, skor 0,29. Citra ini punya dua retak memanjang dan model mengembalikan satu box, tepat di retak yang paling kanan. Ini contoh aturan posisi menghasilkan jawaban benar bila kandidat yang dipilih sudah benar.
3. `img000566_q1`, "the pothole" (Indonesia). IoU 0,95, skor 0,53, padahal target hanya 0,3% citra. Box
   teratas pas di lubang kecil. Box kedua (skor 0,33) menutupi seluruh citra, tapi tidak dihitung karena
   evaluasi memakai box teratas. Keberhasilan seperti ini jarang: Acc@0.5 untuk target di bawah 1% citra hanya 3,0%.

**Gagal**

1. `img000053_q0`, "the biggest pothole" (India), wrong_instance, IoU 0,07. Box teratas (skor 0,41) menutupi
   seluruh badan jalan, sekitar 68% citra, bukan satu lubang. Aturan "terbesar" mengutamakan box terluas, jadi satu kandidat sebesar jalan sudah cukup untuk menggagalkan kalimat ini.
2. `img000068_q0`, "the rightmost alligator crack" (India), poor_localization, IoU 0,18. Box yang dikembalikan lebar (sekitar 695 x 325 piksel pada citra 720 x 720) dan menutupi target sekaligus retak kulit buaya lain di citra yang sama. Karena kandidat sudah terlalu luas, aturan "paling kanan" tidak membantu: box yang dikembalikan tidak memisahkan kedua retak.
3. `img000001_q0`, "the pothole" (India), wrong_region, IoU 0,00. Lubangnya sangat kecil (0,6% citra) dan
   samar. Model mengembalikan empat box di aspal depan dan di bagian bawah citra, termasuk satu strip tipis di
   tepi bawah. Tidak ada kandidat yang menutupi lubang, dan box yang salah tetap mendapat skor 0,48.

## 3. Yang belum dikerjakan

- Cek silang 10 kalimat manual (menunggu pemeriksa).
- Latensi CPU tiap model; baru ada pengukuran Grounding DINO oleh Raihan.
- Latensi detektor YOLO di mesin yang sama dengan model lain.
