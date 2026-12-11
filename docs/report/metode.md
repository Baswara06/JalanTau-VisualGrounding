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
2. **Terjemahan istilah** (hanya berpengaruh pada kalimat bahasa Indonesia): istilah kerusakan yang
   dikenal diganti padanan bahasa Inggris, misalnya "lubang" → "pothole" dan "retak buaya" →
   "alligator crack". Kata lain dibiarkan. Langkah ini diperlukan karena text encoder Grounding DINO
   adalah BERT-base berbahasa Inggris.
3. **Format Grounding DINO** (`to_grounding_dino_prompt`): kalimat diakhiri titik, sesuai format
   yang dipakai saat pelatihan model (frasa dipisah titik). Contoh: "the leftmost pothole" →
   "the leftmost pothole.".

Kalimat dimasukkan utuh sebagai satu frasa, tidak dipecah menjadi nama kelas. Tujuannya agar kata
posisi, jarak, dan ukuran ikut diproses model.

## 3.4 Skor dan ambang

Skor sebuah box adalah kemiripan maksimum antara box itu dan token teks (*box threshold* pada
Grounding DINO). Untuk evaluasi, semua box dengan skor ≥ 0,05 disimpan. Ambang final τ dipilih
`evaluate.py --tune-on val` di split val, lalu dipakai apa adanya di split test dan di aplikasi.
*Text threshold* tetap 0,25. Nilai ini hanya menentukan kata yang muncul di label box, tidak
menentukan box mana yang dipilih. Box dipotong ke batas citra dan dikembalikan dalam piksel citra
asli dengan format (x_min, y_min, x_max, y_max).

τ terpilih: [konfirmasi dari `results/eval/summary.md` Raffa]. Pada pengecekan format yang dijalankan
Lutfi dengan `evaluate.py` apa adanya, τ hasil tuning di val adalah 0,0 (Overall val 12,4%). Artinya,
menaikkan ambang di val tidak menambah akurasi gabungan, sehingga semua box (skor ≥ 0,05) tetap
dipakai.

## 3.5 Model pembanding

Sebagai pembanding dipakai **Florence-2-large** (`florence-community/Florence-2-large`, MIT), model
vision-language yang mengeluarkan box sebagai teks. Kalimat diproses dengan langkah normalisasi dan
terjemahan yang sama, lalu diberi task `<CAPTION_TO_PHRASE_GROUNDING>`. Task ini dipilih di split val
dari dua kandidat (lihat `docs/model-notes.md`). Florence-2 tidak menghasilkan skor keyakinan, jadi
setiap box diberi skor 1,0. Akibatnya ambang τ tidak berpengaruh, dan model tidak dapat menolak
kalimat *absent*.
