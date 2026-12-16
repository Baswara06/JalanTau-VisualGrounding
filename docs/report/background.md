# Background (Lutfi): draf bagian model

> Draf untuk digabung ke laporan. Semua angka paper berasal dari `docs/papers/grounding-dino.md`
> (arXiv 2303.05499 v5). Angka hasil proyek berasal dari `docs/model-notes.md` dan akan diganti
> dengan Tabel 3 resmi (Raffa) setelah dicek silang.

## 1. Masalah

Laporan kerusakan jalan umumnya berupa foto dan keterangan singkat. Sistem JalanTau menerima foto
jalan beserta satu kalimat, misalnya "lubang paling kiri" atau "the largest pothole", lalu
mengembalikan bounding box pada kerusakan yang dimaksud. Tugas ini disebut *visual grounding* atau
*Referring Expression Comprehension* (REC). Tugasnya lebih sulit daripada deteksi biasa, karena
model harus memilih satu objek di antara beberapa objek sejenis berdasarkan posisi atau ukuran,
bukan hanya mengenali kelasnya.

## 2. Pendekatan open-set

Detektor *closed-set* hanya mengenali kategori yang ditetapkan saat pelatihan. Detektor *open-set*
menerima teks sebagai input, sehingga kategori atau kalimat baru bisa dipakai tanpa pelatihan ulang.
Grounding DINO (Liu dkk., 2024) adalah salah satu detektor open-set. Model ini berbasis DINO
(detektor Transformer mirip DETR) dan menggabungkan bahasa dan visual di tiga fase detektor:
*feature enhancer*, *language-guided query selection*, dan *cross-modality decoder*. Backbone-nya
Swin Transformer untuk gambar dan BERT-base untuk teks. Output-nya pasangan box dan frasa dari teks
input; untuk REC, box dengan skor tertinggi dipakai sebagai jawaban.

Angka dari paper: varian Swin-T mencapai 48,4 AP zero-shot di COCO dan 22,3 AP rata-rata di ODinW.
Untuk REC, RefCOCO val berada di 50,41 tanpa data REC, 73,98 dengan data REC, dan 89,19 setelah
fine-tune. Artinya, kemampuan REC zero-shot jauh di bawah model yang dilatih khusus. Penulis juga
mencatat adanya false positive.

## 3. Kenapa Grounding DINO untuk proyek ini

- Bentuk input dan output sama dengan kebutuhan aplikasi: foto + teks menjadi box + skor.
- Bisa dijalankan zero-shot, jadi tersedia sebagai baseline tanpa data latih sendiri.
- Varian tiny berjalan di GPU 4 GB dan di CPU (lebih lambat). Model dipakai lewat Hugging Face
  Transformers.

Keterbatasan yang kami hadapi, sejalan dengan catatan paper:
- Domain kerusakan jalan (lubang, retak) tidak termasuk benchmark paper. Hasil ODinW dan LVIS-rare
  yang rendah menjadi sinyal bahwa akurasi zero-shot di domain khusus terbatas.
- Text encoder berbahasa Inggris, sehingga kalimat bahasa Indonesia perlu diterjemahkan lebih dulu.
- Kata posisi dan ukuran ("paling kiri", "terbesar") sering tidak dipahami model. Karena itu kami
  memberi nama kelas sebagai prompt dan memilih box dengan aturan posisi dan ukuran setelah deteksi.
- Model tidak dapat menolak kalimat yang tidak ada objeknya. Box tetap keluar (RejAcc 0%).

## 4. Model pembanding

Kami juga menjalankan Florence-2-large (tugas *caption to phrase grounding*, tanpa skor) dan OWLv2
(detektor open-vocabulary berbasis CLIP) dengan dataset dan metrik evaluasi yang sama, sebagai
pembanding Grounding DINO. Hasilnya ada di Bab Evaluasi.

## 5. Posisi proyek

Proyek memakai Grounding DINO tiny secara zero-shot, lalu menambahkan lapisan di sekitarnya:
terjemahan istilah Indonesia, prompt nama kelas, ambang skor 0,20 yang dipilih di val, penggabungan
box yang tumpang tindih, dan pemilihan box berdasarkan posisi atau ukuran. Fine-tuning penuh
Grounding DINO tidak kami lakukan; Raffa menjalankan YOLO11m fine-tune sebagai jalur terpisah.

## Referensi

S. Liu dkk., "Grounding DINO: Marrying DINO with Grounded Pre-Training for Open-Set Object
Detection," ECCV 2024, arXiv:2303.05499.
