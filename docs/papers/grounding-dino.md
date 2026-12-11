# Ringkasan Paper: Grounding DINO

> Sumber yang dibaca: PDF arXiv 2303.05499 **v5** (19 Juli 2024). Semua angka di bawah dikutip dari
> tabel paper tersebut, bukan hasil eksperimen kita.

## Identitas

| | |
|---|---|
| Judul | Grounding DINO: Marrying DINO with Grounded Pre-Training for Open-Set Object Detection |
| Penulis | Shilong Liu, Zhaoyang Zeng, Tianhe Ren, Feng Li, Hao Zhang, Jie Yang, Qing Jiang, Chunyuan Li, Jianwei Yang, Hang Su, Jun Zhu, Lei Zhang |
| Institusi | Tsinghua University, IDEA, HKUST, CUHK (Shenzhen), Microsoft Research, SCUT |
| Rilis | arXiv:2303.05499 (v5, Juli 2024) |
| Kode | https://github.com/IDEA-Research/GroundingDINO |

## Masalah yang diselesaikan

Detektor objek biasa (*closed-set*) hanya bisa mendeteksi kategori yang sudah ditentukan saat
pelatihan. Paper ini membuat detektor **open-set**: objek apa pun bisa dideteksi dari input bahasa
manusia, baik berupa nama kategori ("cat . person .") maupun kalimat rujukan ("the left lion"). Tugas
kedua disebut *Referring Expression Comprehension* (REC). Menurut penulis, metode sebelumnya hanya
menggabungkan informasi gambar dan teks di sebagian tahap detektor, sehingga generalisasinya kurang
optimal.

## Ide utama dan arsitektur

Detektor dibagi menjadi tiga fase: **neck** (A), **inisialisasi query** (B), dan **head** (C). Grounding
DINO menggabungkan (fusi) bahasa dan visual di **ketiga fase**. Basisnya DINO, detektor Transformer
mirip DETR. Arsitekturnya *dual-encoder single-decoder*:

- **Backbone**: Swin Transformer (Swin-T untuk varian T, Swin-L untuk varian L) untuk fitur gambar
  multi-skala, dan BERT-base untuk fitur teks.
- **Feature enhancer (fase A)**: 6 lapis. Tiap lapis berisi *deformable self-attention* untuk fitur
  gambar, *self-attention* biasa untuk fitur teks, serta *image-to-text* dan *text-to-image
  cross-attention* untuk menyelaraskan kedua modalitas.
- **Language-guided query selection (fase B)**: memilih N<sub>q</sub> = 900 token gambar yang paling
  relevan dengan teks sebagai query decoder, dengan rumus
  I = Top<sub>Nq</sub>(Max<sub>(-1)</sub>(X<sub>I</sub> X<sub>T</sub><sup>T</sup>)). Bagian posisi query
  diinisialisasi dari output encoder (*dynamic anchor box*), sedangkan bagian konten tetap *learnable*
  (*mixed query selection* ala DINO).
- **Cross-modality decoder (fase C)**: 6 lapis. Tiap lapis berisi self-attention, image
  cross-attention, **text cross-attention** (tambahan dibanding decoder DINO), dan FFN.
- **Sub-sentence level text feature**: kalau prompt berisi banyak kategori, attention antarkategori
  yang tidak berhubungan diblok dengan mask. Fitur per kata tetap dipertahankan.
- **Loss**: L1 dan GIoU untuk box. Untuk klasifikasi dipakai *contrastive loss* antara query dan token
  teks dengan focal loss, mengikuti GLIP. Pasangan prediksi dan ground truth dicocokkan dengan
  Hungarian matching.

Output model berupa pasangan *(box, frasa dari teks input)*. Untuk REC, box dengan skor tertinggi
diambil sebagai jawaban.

## Data latih

- **Deteksi**: COCO, Objects365 (O365), OpenImages (OI). Kategori dirangkai menjadi prompt teks.
- **Grounding**: GoldG (Flickr30k Entities + Visual Genome) dan RefC (RefCOCO/+/g), hasil
  pra-pemrosesan MDETR.
- **Caption**: Cap4M, data caption dengan pseudo-label dari GLIP.
- Varian T dilatih di O365v1 (sekitar 600 ribu gambar) dengan 16 GPU V100. Varian L dilatih di O365v2
  (sekitar 1,7 juta gambar) dengan 64 GPU A100.

## Hasil utama (dari paper)

| Benchmark | Model / data pre-train | Angka |
|---|---|---|
| COCO zero-shot (Tabel 2) | Grounding DINO T, O365+GoldG+Cap4M | 48,4 AP |
| COCO zero-shot (Tabel 2) | Grounding DINO L, O365+OI+GoldG | **52,5 AP** (tanpa data COCO) |
| COCO fine-tune (Tabel 2) | Grounding DINO L | 62,6 AP val; 63,0 AP test-dev (gambar 1,5×) |
| LVIS minival zero-shot (Tabel 3) | Grounding DINO T, O365+GoldG+Cap4M | 27,4 AP (AP rare 18,1) |
| ODinW zero-shot (Tabel 4) | Grounding DINO L | **26,1 AP rata-rata** (rekor saat itu) |
| ODinW zero-shot (Tabel 4) | Grounding DINO T, O365+GoldG+Cap4M | 22,3 AP rata-rata |
| RefCOCO val (Tabel 5) | T, tanpa data RefC / dengan RefC / fine-tune | 50,41 / 73,98 / 89,19 |
| Efisiensi (Tabel 20) | Grounding DINO T vs GLIP-T | 172M vs 232M parameter; 8,37 vs 6,11 FPS |

Ablasi (Tabel 7, Swin-T, O365): fusi di encoder memberi kontribusi terbesar, yaitu LVIS 16,1 → 13,1 AP
kalau fusi encoder dibuang. *Language-guided query selection* menyumbang +2,5 AP LVIS dibanding static
query selection (16,1 vs 13,6). Teks paper menyebut +3,0 AP untuk query selection, tidak cocok dengan
Tabel 7. Di sini dipakai angka tabel.

## Keterbatasan

Keterbatasan yang disebut penulis:
- Tidak bisa dipakai untuk segmentasi (berbeda dengan GLIPv2).
- Data latihnya lebih sedikit dari model GLIP terbesar.
- Ada **false positive / halusinasi** di beberapa kasus.
- AP kategori langka (*rare*) di LVIS rendah, kemungkinan karakteristik arsitektur mirip DETR.
- Performa REC zero-shot lemah tanpa data REC (RefCOCO val sekitar 50 vs sekitar 89 setelah fine-tune).

Catatan kita sendiri: text encoder-nya BERT-base berbahasa Inggris, jadi prompt bahasa Indonesia
kemungkinan tidak dipahami dengan baik. Ini diuji di `docs/model-notes.md`.

## Relevansi untuk JalanTau

- **Cocok dengan konsep proyek**: input foto + kalimat dan output bounding box sama persis dengan
  formulasi Grounding DINO. Model bisa dipakai **zero-shot** sebagai baseline tanpa melatih apa pun.
- **Domain berbeda**: "pothole" dan "crack" adalah tekstur/kerusakan permukaan, bukan objek umum
  seperti di COCO/O365. Hasil ODinW dan LVIS-rare yang rendah memberi sinyal bahwa akurasi zero-shot
  di domain khusus terbatas. Karena itu **fine-tuning** pada dataset kerusakan jalan (misalnya RDD2022)
  layak jadi rencana lanjutan. Paper menunjukkan lonjakan besar setelah fine-tune (contoh ODinW
  few-shot 46,4 dan full-shot 70,7 AP untuk varian T).
- **Retak memanjang**: box persegi kurang pas untuk retakan tipis dan panjang. Paper juga menyebut
  model ini tidak mendukung segmentasi.
- **Risiko false positive**: paper sendiri mengakui adanya halusinasi, jadi threshold perlu dikalibrasi
  dan output perlu ditampilkan bersama skornya di web.
- **Bahasa**: untuk pengguna Indonesia kemungkinan perlu lapisan terjemahan atau glosarium ke bahasa
  Inggris sebelum masuk ke model.
