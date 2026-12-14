# Draf Bagian Metode (Lutfi)

> Draf untuk digabung ke laporan. Isian `[...]` diisi setelah `evaluate.py` dijalankan pada
> prediksi di `preds/`. Jangan mengisi angka sebelum hasilnya ada.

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

## 3.3 Penyusunan prompt

Setiap kalimat diproses dengan langkah yang sama sebelum masuk ke model:

1. **Normalisasi** (`src/prompts.py`): huruf kecil, spasi ganda dirapikan, maksimal 200 karakter.
2. **Terjemahan istilah** (hanya berpengaruh pada kalimat bahasa Indonesia): istilah kerusakan serta
   frasa ukuran, jarak, dan posisi yang dikenal diganti padanan bahasa Inggris dan diurutkan ulang,
   misalnya "lubang yang paling kiri" → "leftmost pothole" dan "retak kulit buaya di sisi kanan
   gambar" → "alligator crack on the right side of the image". Kata lain dibiarkan. Langkah ini
   diperlukan karena text encoder Grounding DINO adalah BERT-base berbahasa Inggris. Frasa disusun
   dari kalimat train dan val.
3. **Format Grounding DINO** (`to_grounding_dino_prompt`): kalimat diakhiri titik, sesuai format
   yang dipakai saat pelatihan model (frasa dipisah titik). Contoh: "the leftmost pothole" →
   "the leftmost pothole.".

Kalimat dimasukkan utuh sebagai satu frasa, tidak dipecah menjadi nama kelas. Tujuannya agar kata
posisi, jarak, dan ukuran ikut diproses model.

## 3.4 Skor dan ambang

Skor sebuah box adalah kemiripan maksimum antara box itu dan token teks (*box threshold* pada
Grounding DINO). Untuk evaluasi, semua box dengan skor ≥ 0,05 disimpan. Ambang dipilih dari sweep
di split val (0,0 sampai 0,5). *Text threshold* tetap 0,25. Nilai ini hanya menentukan kata yang
muncul di label box, tidak menentukan box mana yang dipilih. Box dipotong ke batas citra dan
dikembalikan dalam piksel citra asli dengan format (x_min, y_min, x_max, y_max).

Ambang akhir **τ = 0,30**, dipakai sama di `predict()`, aplikasi, dan evaluasi. Di val, Overall
kalimat Inggris seri (12,4%) untuk τ 0,0 sampai 0,35, sehingga Overall saja tidak menentukan nilai.
Kami memilih nilai terbesar yang tidak menurunkan Acc@0.5 val pada kalimat Inggris (12,9%) maupun
Indonesia (8,6%). Nilai itu membuat aplikasi menampilkan median 1 box per kalimat, sedangkan tanpa
ambang median 54 box.

## 3.5 Model pembanding

Dua model dijalankan pada kalimat yang sama, dengan normalisasi dan terjemahan yang sama.

- **Florence-2-large** (`florence-community/Florence-2-large`, MIT), model vision-language yang
  mengeluarkan box sebagai teks, dengan task `<CAPTION_TO_PHRASE_GROUNDING>` (dipilih di val). Model
  ini tidak menghasilkan skor, sehingga setiap box diberi skor 1,0 dan ambang tidak berpengaruh.
- **OWLv2** (`google/owlv2-base-patch16-ensemble`, Apache-2.0), detektor open-vocabulary. Kalimat
  utuh menjadi satu label teks, dan hanya 16 token pertama yang dibaca.

Grounding DINO dipakai di aplikasi karena Overall val-nya tertinggi (12,4%; Florence-2 10,6%; OWLv2
10,1%).

## 3.6 Penanganan edge case dan batasan

Input bukan gambar, deskripsi kosong atau terlalu panjang, dan gambar dengan sisi di bawah 32 px
ditolak dengan pesan yang jelas. Tidak ada deteksi menghasilkan daftar kosong. Box selalu dipotong
ke batas citra, dan semua box di atas ambang dikembalikan, diurutkan menurun menurut skor. Perilaku
ini diuji di `tests/test_predict.py`. Uji dengan model asli menunjukkan dua batasan: foto yang blur
menghasilkan box yang melebar, dan kalimat yang tidak relevan (misalnya "a red sports car" pada foto
jalan) tetap mendapat box dengan skor tinggi, sehingga sistem tidak bisa diandalkan untuk menolak
kalimat yang objeknya tidak ada.

Angka akhir (Tabel 3): [diisi dari `evaluate.py` Raffa; GDINO dengan `--thr 0.3`].
