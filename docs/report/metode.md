# Draf Bagian Metode (Lutfi)

> Draf untuk digabung ke laporan. Angka akhir berasal dari `evaluate.py` Raffa
> (`docs/report/dataset-dan-evaluasi.md`).

## 3.1 Pemilihan model

Kami memakai **Grounding DINO** (Liu dkk., 2023) sebagai model grounding utama. Ada tiga alasan.

1. **Formulasi tugasnya sama.** Grounding DINO menerima pasangan citra dan teks, lalu mengeluarkan
   box beserta frasa teks yang cocok. Teks itu bisa berupa nama kelas maupun kalimat rujukan
   (*referring expression*), sama dengan alur aplikasi kami (foto + deskripsi → box).
2. **Bisa dipakai tanpa pelatihan (zero-shot).** Model dilatih pada data deteksi, grounding, dan
   caption berskala besar (Objects365, GoldG, Cap4M untuk varian Swin-T), sehingga dapat langsung
   dijadikan baseline pada data kami. Pada paper, varian Swin-T mencapai 48,4 AP zero-shot di COCO
   dan 22,3 AP rata-rata zero-shot di ODinW.
3. **Fusi bahasa-visual di tiga tahap.** *Feature enhancer*, *language-guided query selection*, dan
   *cross-modality decoder* membuat kalimat ikut menentukan area yang dipilih, bukan hanya
   mengklasifikasi box di akhir. Hal ini relevan untuk kalimat yang memuat posisi atau ukuran.

Keterbatasan yang sudah diperkirakan dari paper: performa REC zero-shot jauh di bawah hasil setelah
fine-tuning (RefCOCO val 50,41 tanpa data RefC, 89,19 setelah fine-tune), dan penulis mengakui adanya
*false positive*. Ringkasan paper lengkap ada di `docs/papers/grounding-dino.md`.

## 3.2 Model dan checkpoint

| Komponen | Pilihan |
|---|---|
| Implementasi | Hugging Face Transformers (`AutoProcessor`, `AutoModelForZeroShotObjectDetection`) |
| Checkpoint | `IDEA-Research/grounding-dino-tiny` (backbone Swin-T, text encoder BERT-base), lisensi Apache-2.0 |
| Pelatihan tambahan | Tidak ada (zero-shot) |
| Perangkat | Laptop Windows 11, NVIDIA GeForce RTX 3050 Laptop (4 GB), CUDA lewat PyTorch 2.11.0+cu128, Transformers 5.27.0 |
| Latensi per kalimat | val: rata-rata 474 ms (median 473); test: rata-rata 503 ms (median 508). Diukur di sekitar panggilan `predict()`, tanpa waktu memuat model. Run test pertama (rata-rata 736 ms) terganggu proses lain di GPU yang sama, lalu diulang dengan GPU bebas. Box dan skor kedua run identik. |

Implementasi Transformers dipilih karena repositori resmi IDEA-Research memerlukan kompilasi
operator CUDA, yang sulit dijalankan di Windows dan di Hugging Face Spaces (CPU). Model dimuat sekali
saat pemanggilan pertama `predict()` lalu disimpan di memori, sehingga aplikasi dan skrip evaluasi
memakai pipeline yang sama (`src/predict.py`).

## 3.3 Penyusunan prompt dan pemilihan box

Grounding DINO cocok untuk nama objek, tetapi pada data kami hampir tidak memahami kata posisi
dan ukuran: dengan kalimat utuh sebagai prompt, Acc@0.5 val untuk kalimat "paling kiri/kanan"
dan "terbesar/terkecil" hanya di bawah 6%. Karena itu kalimat dipecah menjadi dua bagian: nama
kelas untuk model, dan relasi posisi/ukuran sebagai aturan.

1. **Normalisasi** (`src/prompts.py`): huruf kecil, spasi ganda dirapikan, maksimal 200 karakter.
2. **Terjemahan** (kalimat Indonesia): istilah kerusakan dan frasa ukuran, jarak, serta posisi
   diganti padanan bahasa Inggris dan diurutkan ulang, misalnya "lubang yang paling kiri" →
   "leftmost pothole". Frasa disusun dari kalimat train dan val. Text encoder Grounding DINO
   adalah BERT-base berbahasa Inggris.
3. **Prompt**: nama kelas yang disebut kalimat, dalam format Grounding DINO (huruf kecil dan
   diakhiri titik), misalnya "alligator crack.". Kalimat tanpa nama kelas dikirim utuh.
4. **Penggabungan box**: box yang tumpang tindih (IoU ≥ 0,5) digabung ke box berskor tertinggi.
5. **Aturan relasi**: paling kiri/kanan memakai pusat horizontal box, terbesar/terkecil memakai
   luas, terdekat/terjauh memakai tepi bawah box (kamera menghadap ke depan jalan, sehingga
   kerusakan yang dekat berada lebih bawah), dan sisi kiri/kanan/tengah memakai sepertiga lebar
   gambar. Untuk kalimat dengan relasi hanya satu box yang dikembalikan; tanpa relasi semua box
   di atas ambang dikembalikan, diurutkan menurut skor.

Di val, cara ini menaikkan Acc@0.5 dari 12,9% ke 17,2%. Variasi lain (sinonim prompt per kelas,
OWLv2 sebagai sumber kandidat, pembatasan luas box) diuji di val dan tidak menambah akurasi secara
berarti.

## 3.4 Skor dan ambang

Skor sebuah box adalah kemiripan maksimum antara box itu dan token teks (*box threshold* pada
Grounding DINO). *Text threshold* tetap 0,25; nilai ini hanya menentukan kata pada label box. Box
dipotong ke batas citra dan dikembalikan dalam piksel citra asli dengan format
(x_min, y_min, x_max, y_max).

Ambang dipilih bersama aturan di split val (grid 0,15–0,40), dengan kriteria Overall
`evaluate.py`. **τ = 0,20** memberi Overall val tertinggi (16,5%). Nilai ini menjadi
`DEFAULT_SCORE_THRESHOLD` di `predict()`, sehingga aplikasi dan file prediksi untuk evaluasi
memakai kode dan ambang yang sama. File prediksi Grounding DINO berisi keluaran `predict()` apa
adanya dan dievaluasi tanpa ambang tambahan.

## 3.5 Model pembanding

Dua model dijalankan pada kalimat yang sama, dengan normalisasi dan terjemahan yang sama.

- **Florence-2-large** (`florence-community/Florence-2-large`, MIT), model vision-language yang
  mengeluarkan box sebagai teks, dengan task `<CAPTION_TO_PHRASE_GROUNDING>` (dipilih di val). Model
  ini tidak menghasilkan skor, sehingga setiap box diberi skor 1,0 dan ambang tidak berpengaruh.
- **OWLv2** (`google/owlv2-base-patch16-ensemble`, Apache-2.0), detektor open-vocabulary. Kalimat
  utuh menjadi satu label teks, dan hanya 16 token pertama yang dibaca. Ambang dipilih di val.

Grounding DINO dipakai di aplikasi karena Overall val-nya tertinggi.

## 3.6 Penanganan edge case dan batasan

Input bukan gambar, deskripsi kosong atau terlalu panjang, dan gambar dengan sisi di bawah 32 px
ditolak dengan pesan yang jelas. Tidak ada deteksi menghasilkan daftar kosong. Box selalu dipotong
ke batas citra. Perilaku ini, termasuk banyak kerusakan dalam satu foto, box yang melebihi gambar,
gambar sangat kecil dan sangat besar, serta setiap aturan relasi, diuji di `tests/test_predict.py`.

Uji dengan model asli menunjukkan dua batasan. Foto yang blur menghasilkan box yang melebar.
Kalimat yang tidak relevan (misalnya "a red sports car" pada foto jalan) tetap mendapat box
dengan skor tinggi, sehingga ambang tidak bisa dipakai untuk menolaknya. Kalimat seperti ini
dideteksi dari teksnya (`mentions_road_damage()`), dan aplikasi memberi peringatan. Model juga
tidak menolak kalimat yang objeknya tidak ada di foto.

Angka akhir (test, 223 kalimat, ambang dipilih di val; dihitung Raffa dengan `evaluate.py`,
lihat Tabel 3 di `docs/report/dataset-dan-evaluasi.md`):

| Model | Acc@0.25 | Acc@0.5 [CI 95%] | mIoU | AnyHit@0.5 | RejAcc |
|---|---|---|---|---|---|
| Grounding DINO tiny (prompt nama kelas + aturan posisi) | 23,0 | 15,2 [10,2-20,6] | 16,9 | 20,3 | 0,0 |
| OWLv2 | 18,0 | 11,1 [6,6-16,0] | 13,5 | 30,4 | 0,0 |
| Florence-2 | 16,6 | 8,3 [4,8-12,1] | 12,4 | 10,1 | 0,0 |

Hasil kalimat Inggris dan Indonesia identik pada ke-223 kalimat. Penyebabnya, kalimat Indonesia
diterjemahkan lebih dulu, lalu hanya nama kelas yang dikirim ke model. Ini tidak berarti model
memahami bahasa Indonesia secara langsung. Tidak ada model yang menolak kalimat tentang kerusakan
yang tidak ada (RejAcc 0,0).
