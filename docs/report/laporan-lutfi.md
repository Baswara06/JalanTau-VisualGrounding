# Bagian laporan Lutfi: Bab 1, Bab 3.1–3.5, referensi, kontribusi

> Teks siap tempel ke Docs laporan (batas laporan 4–8 halaman, jadi ini versi ringkas dari
> `background.md` dan `metode.md`). Nama lengkap dan NIM diisi sendiri: `[NIM Lutfi]`.

**Nama:** Muhammad Lutfi Fitriansyah · **NIM:** `[NIM Lutfi]`

## Bab 1. Pendahuluan

### 1.1 Latar belakang dan masalah

Laporan kerusakan jalan umumnya berupa foto dengan keterangan singkat. JalanTau menerima foto jalan
dan satu kalimat, misalnya "lubang paling kiri" atau "the largest pothole", lalu mengembalikan
*bounding box* pada kerusakan yang dimaksud. Tugas ini disebut *visual grounding* atau
*Referring Expression Comprehension* (REC). Tugasnya lebih sulit daripada deteksi biasa karena
model harus memilih satu objek di antara beberapa objek sejenis berdasarkan posisi atau ukuran,
bukan hanya mengenali kelasnya.

Detektor *closed-set* hanya mengenali kategori yang ditetapkan saat pelatihan. Detektor
*open-set* menerima teks sebagai masukan, sehingga kategori atau kalimat baru bisa dipakai tanpa
pelatihan ulang. Grounding DINO (Liu dkk., 2024) adalah salah satu detektor open-set: ia
menggabungkan bahasa dan visual di tiga tahap detektor DINO dan, pada varian Swin-T, mencapai
48,4 AP zero-shot di COCO. Untuk REC, paper yang sama melaporkan RefCOCO val 50,41 tanpa data REC
dan 89,19 setelah fine-tuning, artinya kemampuan REC zero-shot masih jauh di bawah model yang
dilatih khusus. Domain kerusakan jalan tidak dibahas di paper tersebut.

### 1.2 Tujuan dan ruang lingkup

Tujuan proyek ini adalah membangun aplikasi web yang menunjuk lokasi kerusakan jalan dari foto dan
deskripsi bahasa Indonesia atau Inggris, lalu mengukur seberapa akurat hasilnya. Empat kelas
kerusakan dipakai: retak memanjang (D00), retak melintang (D10), retak kulit buaya (D20), dan
lubang (D40). Bagian model (Bab 3) menjawab pertanyaan: seberapa jauh Grounding DINO tanpa
pelatihan tambahan dapat dipakai, dan apa yang perlu ditambahkan di sekitarnya.

### 1.3 Pembagian kerja

Raihan mengerjakan aplikasi web. Raffa mengerjakan dataset, anotasi, evaluasi, dan detektor YOLO11m
yang menjadi model utama aplikasi bila bobotnya tersedia. Lutfi mengerjakan bagian model grounding
(Grounding DINO, Florence-2, OWLv2).

## Bab 3 (bagian model). 3.1–3.5

### 3.1 Pemilihan model

Kami memakai **Grounding DINO** sebagai model grounding utama dengan tiga alasan. Pertama,
formulasi tugasnya sama dengan aplikasi: pasangan citra dan teks menjadi box beserta frasa yang
cocok. Kedua, model dapat dipakai tanpa pelatihan (zero-shot), sehingga langsung menjadi baseline
pada data kami; varian Swin-T dilatih pada Objects365, GoldG, dan Cap4M dan mencapai 22,3 AP rata-rata
zero-shot di ODinW (Liu dkk., 2024). Ketiga, fusi bahasa-visual terjadi di tiga tahap (*feature
enhancer*, *language-guided query selection*, *cross-modality decoder*), sehingga kalimat ikut
menentukan area yang dipilih. Keterbatasan yang sudah diperkirakan dari paper: REC zero-shot jauh
di bawah hasil fine-tuning, dan penulis mengakui adanya *false positive*.

### 3.2 Model dan checkpoint

Kami memakai checkpoint `IDEA-Research/grounding-dino-tiny` (backbone Swin-T, text encoder
BERT-base, Apache-2.0) lewat Hugging Face Transformers, tanpa pelatihan tambahan. Implementasi
Transformers dipilih karena repositori resmi memerlukan kompilasi operator CUDA yang sulit dijalankan
di Windows. Model diuji di laptop Windows 11 dengan NVIDIA GeForce RTX 3050 Laptop (4 GB),
PyTorch 2.11.0+cu128, dan Transformers 5.27.0. Latensi per kalimat di GPU rata-rata 456 ms pada
konfigurasi akhir, diukur di sekitar panggilan `predict()` tanpa waktu memuat model.

### 3.3 Penyusunan prompt dan pemilihan box

Grounding DINO cocok untuk nama objek, tetapi pada data kami hampir tidak memahami kata posisi dan
ukuran: dengan kalimat utuh sebagai prompt, Acc@0.5 val untuk kalimat "paling kiri/kanan" dan
"terbesar/terkecil" di bawah 6%. Karena itu kalimat dipecah: nama kelas untuk model, relasi
posisi atau ukuran untuk aturan.

1. **Normalisasi dan terjemahan.** Teks dirapikan, lalu istilah dan frasa Indonesia diganti padanan
   Inggris (misalnya "lubang yang paling kiri" menjadi "leftmost pothole"), karena text encoder
   berbahasa Inggris.
2. **Prompt nama kelas.** Hanya nama kelas yang dikirim ke model, misalnya "alligator crack.".
3. **Penggabungan box.** Box dengan IoU ≥ 0,5 digabung ke box berskor tertinggi.
4. **Aturan relasi.** Paling kiri/kanan memakai pusat horizontal box, terbesar/terkecil memakai
   luas, terdekat/terjauh memakai tepi bawah box (kamera menghadap ke depan), dan sisi
   kiri/kanan/tengah memakai sepertiga lebar gambar. Untuk kalimat berelasi hanya satu box
   dikembalikan.

Di val, cara ini menaikkan Acc@0.5 dari 12,9% ke 17,2%. Konsekuensinya, hasil kalimat Inggris dan
Indonesia identik di ke-223 kalimat test: kalimat diterjemahkan lebih dulu dan hanya nama kelas yang
sampai ke model. Ini tidak berarti model memahami bahasa Indonesia secara langsung.

### 3.4 Skor dan ambang

Skor sebuah box adalah kemiripan maksimum antara box dan token teks (*box threshold*); *text
threshold* tetap 0,25. Ambang dipilih di split val (grid 0,15–0,40) dengan kriteria Overall dari
`evaluate.py`; **τ = 0,20** memberi Overall val tertinggi (16,5%) dan menjadi nilai bawaan
`predict()`. Test dijalankan satu kali setelah konfigurasi dikunci. Hasil akhir Grounding DINO di
test (223 kalimat): Acc@0.5 15,2% (CI 95% 10,2–20,6), mIoU 16,9, RejAcc 0,0.

### 3.5 Model pembanding

Dua model dijalankan pada kalimat dan terjemahan yang sama. **Florence-2-large** (Xiao dkk., 2023)
mengeluarkan box sebagai teks dengan task `<CAPTION_TO_PHRASE_GROUNDING>` dan tidak menghasilkan
skor, sehingga setiap box diberi skor 1,0. **OWLv2** (Minderer dkk., 2023), detektor
open-vocabulary, membaca 16 token pertama kalimat; ambangnya dipilih di val. Di test, Acc@0.5
Grounding DINO 15,2%, OWLv2 11,1%, dan Florence-2 8,3%. Selain itu Raffa melatih YOLO11m sebagai
detektor tanpa bahasa (Bab 4); dengan aturan posisi yang sama ia mencapai 36,9% (CI 30,6–43,4)
pada versi yolo-v3 dan menjadi model utama aplikasi bila bobotnya tersedia. Kenaikan ini datang dari
pelatihan pada data jalan dan aturan posisi, bukan dari pemahaman bahasa yang lebih baik. Karena
arsitektur kedua model berbeda dan Grounding DINO tidak di-fine-tune, hasil ini tidak mengukur
pengaruh fine-tuning pada Grounding DINO.

## Referensi

1. S. Liu, Z. Zeng, T. Ren, F. Li, H. Zhang, J. Yang, Q. Jiang, C. Li, J. Yang, H. Su, J. Zhu, L. Zhang,
   "Grounding DINO: Marrying DINO with Grounded Pre-Training for Open-Set Object Detection,"
   ECCV 2024, arXiv:2303.05499.
2. M. Minderer, A. Gritsenko, N. Houlsby, "Scaling Open-Vocabulary Object Detection,"
   arXiv:2306.09683, 2023 (OWLv2).
3. B. Xiao, H. Wu, W. Xu, X. Dai, H. Hu, Y. Lu, M. Zeng, C. Liu, L. Yuan, "Florence-2: Advancing a
   Unified Representation for a Variety of Vision Tasks," arXiv:2311.06242, 2023.

(Referensi dataset RDD2022, RDDC2024-ID, dan Ultralytics YOLO ditambahkan oleh Raffa di Bab 2 dan 4.)

## Paragraf kontribusi individu

Saya bertanggung jawab atas bagian model grounding. Saya memilih Grounding DINO dan
menyambungkannya ke antarmuka `predict()` yang dipakai aplikasi; melengkapi terjemahan istilah dan
frasa posisi bahasa Indonesia ke bahasa Inggris; merancang prompt nama kelas dan aturan
posisi/ukuran untuk memilih box, serta memilih ambang skor di split val; menjalankan dan
membandingkan Grounding DINO, Florence-2, dan OWLv2 lalu menyerahkan file prediksinya untuk
dievaluasi; dan menulis tes untuk modul model, catatan model, ringkasan paper, serta draf Bab 1 dan
bagian metode. Aplikasi web dikerjakan Raihan, sedangkan dataset, anotasi, skrip evaluasi, dan YOLO
dikerjakan Raffa.
