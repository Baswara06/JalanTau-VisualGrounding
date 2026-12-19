# Catatan Model: Grounding DINO (smoke test, Progress Check 1)

Tanggal: 11 Desember 2026 · Pemilik: Lutfi

Uji cepat di 8 foto sebelum evaluasi di split val/test. Angka di sini berasal dari
`scripts/try_grounding.py` (output di `outputs/try_grounding/`, tidak di-commit). Ini **bukan**
hasil evaluasi: tidak ada ground truth, dan penilaian benar/salah di bawah berdasarkan
pengamatan visual.

## Model dan lingkungan

| | |
|---|---|
| Model | Grounding DINO Swin-T, checkpoint `IDEA-Research/grounding-dino-tiny` (Apache-2.0), zero-shot |
| Implementasi | Hugging Face Transformers 5.27.0 (`AutoProcessor`, `AutoModelForZeroShotObjectDetection`) |
| PyTorch | 2.11.0+cu128, Python 3.14.3, Windows 11 |
| GPU | NVIDIA GeForce RTX 3050 Laptop GPU, 4 GB (`torch.cuda.is_available()` = True) |
| Ambang | `score_threshold` (box threshold) 0,30 saat uji cepat (nilai akhir 0,20, lihat Konfigurasi akhir); `TEXT_THRESHOLD` 0,25 |
| Prompt | `prepare_query()` (normalisasi + terjemahan istilah) → huruf kecil + diakhiri titik |

`timm` tidak diperlukan, karena config checkpoint berisi `use_timm_backbone: false`.

### Instalasi dengan GPU NVIDIA

`torch` dari PyPI untuk Windows adalah build CPU. Untuk GPU, pasang torch dari index CUDA terlebih
dahulu, lalu sisanya:

```bash
pip install torch==2.11.0 --index-url https://download.pytorch.org/whl/cu128
pip install -r requirements-dev.txt
```

Unduhan wheel CUDA berukuran sekitar 2,8 GB. Bobot model (sekitar 0,7 GB) diunduh otomatis ke cache
Hugging Face saat `predict()` pertama kali dipanggil.

## Waktu inferensi

| Device | n | Rata-rata | Median | Min–maks | Catatan |
|---|---|---|---|---|---|
| CUDA (RTX 3050) | 48 | 572 ms | 582 ms | 524–638 ms | Per panggilan `predict()`, setelah warm-up |
| CPU (8 thread) | 6 | 19,1 s | 14,1 s | 9,1–34,0 s | `CUDA_VISIBLE_DEVICES=-1`; mesin sedang dipakai proses lain, angka kasar |
| CPU laptop Raihan (i7-13700H, 14 thread, RAM 16 GB) | 15 | 5,20 s | 5,13 s | 4,31–6,31 s | 14 Des 2026; PyTorch 2.15 versi CPU, query "lubang", ambang 0,3, 5 foto `examples/` (960×960) × 3 ulangan, setelah 1 pemanasan; aplikasi web tidak dipakai selama pengukuran |
| Muat model + warm-up pertama di app | 1 | 55 s | | | Termasuk inisialisasi CUDA; bobot sudah ada di cache |

Latensi CPU ini penting karena demo dijalankan di CPU laptop (keputusan 002). Di laptop
Raihan satu pencarian butuh sekitar 5 detik. Pemuatan model sekitar 18 detik dan pencarian
pertama sekitar 10 detik, jadi satu pencarian pemanasan perlu dilakukan sebelum demo. Pada
ukuran pertama (saat webnya ikut dipakai) hasilnya 5,2–10,8 detik, rata-rata 9,1 detik: angka
CPU hanya bisa dibandingkan kalau tidak ada proses lain yang berjalan.

## Foto uji

8 foto dari Wikimedia Commons (5 lubang, 3 retak) disimpan di `samples_local/`, yang tidak
di-commit. Lisensinya CC0, CC BY 3.0/4.0, dan CC BY-SA 4.0. Judul, penulis, dan URL tiap foto
dicatat di `samples_local/SOURCES.txt`. Foto ini hanya untuk smoke test dan tidak masuk dataset.

## Hasil per foto

Kolom *terj.* = jalur `predict()` normal (istilah Indonesia diterjemahkan). Kolom *mentah* = query
hanya dinormalisasi tanpa terjemahan, untuk mengukur efek `src/prompts.py`. Format sel: jumlah box /
skor tertinggi. "Terlalu luas" berarti box menutupi ≥ 70% gambar.

| Foto | Isi foto | Kalimat | terj. | mentah | Penilaian (box skor tertinggi) |
|---|---|---|---|---|---|
| pothole_01 | Tambalan bekas manhole, malam | pothole | 1 / 0,753 | | Area tambalan. Apakah ini "lubang"? (penilaian belum pasti) |
| | | crack on the road | 1 / 0,704 | | Salah: terlalu luas (71%, seluruh jalan) |
| | | lubang di jalan | 1 / 0,658 | 2 / 0,307 | terj.: sama dengan "pothole". mentah: salah (tembok/tanaman) |
| | | retak di jalan | 1 / 0,491 | 2 / 0,360 | terj.: area tambalan (penilaian belum pasti). mentah: salah (mobil parkir) |
| pothole_02 | Aspal rusak di sekitar tutup pipa | pothole | 1 / 0,844 | | Benar: lubang/tutup pipa; area rusak di sekitarnya tidak tercakup |
| | | crack on the road | 2 / 0,666 | | Salah: terlalu luas (81%) |
| | | lubang di jalan | 1 / 0,760 | 1 / 0,380 | terj.: benar. mentah: salah (tiang kecil di latar) |
| | | retak di jalan | 2 / 0,388 | 1 / 0,400 | terj.: area rusak sekitar tutup pipa (benar). mentah: tutup pipa (penilaian belum pasti) |
| pothole_03 | Lubang jelas, siang, ada motor | pothole | 1 / 0,627 | | Benar |
| | | crack on the road | 1 / 0,633 | | Salah: terlalu luas (98%) |
| | | lubang di jalan | 2 / 0,560 | 1 / 0,594 | terj.: benar, box ke-2 (0,37) di motor = FP. mentah: salah (motor) |
| | | retak di jalan | 2 / 0,432 | 1 / 0,578 | terj.: box di lubang (penilaian belum pasti). mentah: salah (motor) |
| pothole_04 | Close-up lubang + retak | semua kalimat | 1 / 0,30–0,67 | 1 / 0,40–0,41 | Salah: semua box menutupi 98–99% gambar, lubang tidak terlokalisasi |
| pothole_05 | Lubang berbayang, ada bus | pothole | 2 / 0,490 | | Benar (box 2 lebih luas, 36%) |
| | | crack on the road | 2 / 0,406 | | Salah: terlalu luas (96%) |
| | | lubang di jalan | 2 / 0,447 | 2 / 0,380 | terj.: benar. mentah: salah (bus) |
| | | retak di jalan | 1 / 0,432 | 2 / 0,345 | terj.: terlalu luas (75%). mentah: terlalu luas (76%), box kedua (skor sama) di bus |
| crack_01 | Close-up retak aspal | pothole | 1 / 0,494 | | Salah: tidak ada lubang, tetapi box 98% muncul (FP) |
| | | crack on the road | 2 / 0,698 | | Seluruh gambar (99%), label "the road". Retak tercakup tetapi tidak terlokalisasi |
| | | lubang di jalan | 1 / 0,608 | 1 / 0,703 | Salah (FP), keduanya |
| | | retak di jalan | 1 / 0,714 | 1 / 0,685 | Seluruh gambar; sama seperti "crack on the road" |
| crack_02 | Retak besar akibat longsor, ramai | pothole | 0 / – | | Benar: tidak ada lubang dan tidak ada box |
| | | crack on the road | 2 / 0,532 | | Box 1 terlalu luas (badan jalan, 53%). Box 2 (0,37) tepat di area retak |
| | | lubang di jalan | 2 / 0,309 | 3 / 0,327 | terj.: FP kecil di gerobak. mentah: salah (kerucut, papan reklame, spanduk) |
| | | retak di jalan | 2 / 0,402 | 1 / 0,304 | terj.: benar (area retak). mentah: salah (spanduk) |
| crack_03 | Retak buaya + genangan, biru | pothole | 1 / 0,682 | | Genangan air, bukan lubang (penilaian belum pasti) |
| | | crack on the road | 2 / 0,752 | | Seluruh gambar; retak memang tersebar di seluruh foto |
| | | lubang di jalan | 1 / 0,643 | 1 / 0,591 | Genangan, keduanya |
| | | retak di jalan | 2 / 0,534 | 1 / 0,602 | Box teratas di genangan, salah (box ke-2 terj. 0,35 = seluruh gambar) |

## Kegagalan yang terlihat

1. **Query Indonesia mentah tidak di-grounding.** Tanpa terjemahan, box jatuh ke objek yang menonjol
   (motor, bus, kerucut, papan reklame, mobil, tembok) di 8 dari 16 pasangan, padahal skornya tetap
   0,30–0,59.
   Terjemahan istilah di `src/prompts.py` diperlukan, sejalan dengan text encoder BERT-base berbahasa
   Inggris. Terjemahannya masih parsial ("pothole di jalan"), tetapi kata yang tidak diterjemahkan
   tidak merusak hasil di foto-foto ini.
2. **"crack" cenderung menghasilkan box sebesar jalan atau seluruh gambar** (71–99%), sering dengan
   label "the road". Retak yang tipis dan panjang tidak cocok dengan box persegi. Ini juga keterbatasan
   yang disebut di ringkasan paper.
3. **Close-up gagal dilokalisasi** (pothole_04, crack_01): box menutupi hampir seluruh gambar.
4. **False positive dengan skor tinggi**: "pothole" di foto retak (crack_01: 0,494) dan genangan
   terbaca sebagai lubang (crack_03: 0,682). Skor box yang salah (0,30–0,71) tumpang tindih dengan
   skor box yang benar (0,37–0,84), jadi satu ambang global tidak akan memisahkan keduanya dengan
   bersih. Ambang perlu dipilih di split val.
5. **Latensi CPU** puluhan kali lebih lambat dari GPU (median 14 s vs 0,58 s).

## Uji aplikasi web

`python app.py`, lalu buka `/` dan `/app/`. Keduanya mengembalikan HTTP 200. Handler `/search` diuji
lewat `gradio_client` (handler yang sama dengan tombol **Cari kerusakan**), berjalan di CUDA:

| Kasus | Hasil |
|---|---|
| pothole_03 + "lubang", ambang 0,30 (panggilan pertama) | 1 temuan "pothole 0.63", 55 s (muat model) |
| Panggilan kedua yang sama | 1 temuan, 573 ms |
| crack_02 + "pothole" | Kartu "Tidak ada temuan" dengan saran menurunkan ambang |
| Query kosong | Kartu "Input tidak valid: Tulis deskripsi kerusakan yang ingin dicari." |
| File teks sebagai foto | Pesan "Berkas yang diunggah bukan gambar yang valid." dari validasi upload |

Tidak ada error tak tertangani. Panggilan pertama terasa lama karena model baru dimuat. Opsi untuk
memperbaikinya: muat model saat app start, atau tampilkan pesan "memuat model".

## Prediksi split val/test (data Raffa)

> Riwayat: angka di bagian ini memakai prompt kalimat utuh. Angka akhir ada di bagian
> "Konfigurasi akhir".

`scripts/run_predictions.py` dijalankan pada semua kalimat val (218) dan test (223) dari
`work/queries.json` Raffa. Box disimpan dengan skor ≥ 0,05 dalam format `PREDICTION_FORMAT.md`
(file di `outputs/preds/`, tidak di-commit, dikirim ke Raffa). Run test diulang dengan GPU bebas,
dan box serta skornya identik dengan run pertama.

| File | Kalimat | Latensi rata-rata / median |
|---|---|---|
| `gdino_val.json` | `query_en` | 474 / 473 ms |
| `gdino_test.json` | `query_en` | 503 / 508 ms |
| `gdino-idn_val.json` | `query_idn` (lewat terjemahan istilah) | 488 / 492 ms |
| `gdino-idn_test.json` | `query_idn` (lewat terjemahan istilah) | 505 / 508 ms |

**Pengecekan format** dengan `evaluate.py` Raffa apa adanya (`--split test --tune-on val`). Angka
resmi untuk Tabel 3 dijalankan ulang oleh Raffa:

| Model | τ (val) | Acc@0.5 test [95% CI] | mIoU | AnyHit@0.5 | RejAcc |
|---|---|---|---|---|---|
| gdino (EN) | 0,0 | 13,4 [8,9–18,0] | 15,1 | 63,6 | 0,0 |
| gdino-idn | 0,4 | 1,8 [0,5–3,7] | 3,1 | 1,8 | 66,7 |

Pengamatan dari angka di atas:
- Box top-1 terlalu besar. Median luas box top-1 di test adalah 19,6% luas gambar, sedangkan median
  luas ground truth 3,0%. Ada 55 dari 223 box top-1 yang menutupi lebih dari 50% gambar. Ini sejalan
  dengan kegagalan nomor 2 dan 3 di atas, dan dengan kategori *wrong_region* yang dominan (117 dari
  188 kegagalan EN).
- Box yang benar sering ada, tetapi bukan box teratas: AnyHit@0.5 63,6% vs Acc@0.5 13,4%. Pemilihan
  ulang box (misalnya membuang box yang sangat besar) berpotensi menaikkan akurasi. Ini perlu diuji
  di val.
- Untuk lubang (D40), Acc@0.5 hanya 3,7%, dan untuk box target kecil/sedang sekitar 3%.
- Query Indonesia jauh lebih buruk. Terjemahan istilah masih parsial, misalnya istilah "retak kulit
  buaya" di query Raffa belum ada di `TERM_MAP` (yang ada "retak buaya"), dan kata posisi tidak
  diterjemahkan.

## Filter box besar (diuji di val, tidak dipakai)

Box dengan luas > r × luas gambar dibuang sebelum memilih top-1, lalu ambang skor dipilih ulang.
Sweep r = 1,0 sampai 0,05 hanya di val (218 kalimat). Overall terbaik naik dari 12,4% (tanpa filter)
ke 13,8% (r = 0,25–0,40), atau sekitar 3 kalimat. Acc@0.5 tidak naik (12,9 → 12,9), dan r ≤ 0,10
justru menurunkan hasil. Karena selisihnya sekecil itu, filter **tidak dipasang** di `predict()`,
dan test tidak dipakai untuk uji ini. Kesimpulannya, setelah box besar dibuang, box teratas yang
tersisa tetap sering salah. Masalahnya ada di peringkat skor, bukan hanya di ukuran box.

## Pembanding: Florence-2

`src/florence2.py` memakai `florence-community/Florence-2-large` (MIT, dukungan bawaan Transformers
5.27, fp16 di GPU), dengan langkah input yang sama (`prepare_query`). Florence-2 menghasilkan box
sebagai teks **tanpa skor**, jadi setiap box diberi skor 1,0. Akibatnya ambang tidak berpengaruh,
dan kalimat *absent* tidak bisa ditolak.

Pemilihan task di val: `<CAPTION_TO_PHRASE_GROUNDING>` dan `<OPEN_VOCABULARY_DETECTION>` sama-sama
Acc@0.5 11,0%. CPG dipilih karena Acc@0.25 (19,6 vs 18,7) dan AnyHit (13,9 vs 11,5) sedikit lebih
tinggi. Task terpilih lalu dijalankan sekali di test.

Pengecekan dengan `evaluate.py` Raffa (`--split test --tune-on val`). Angka resmi tetap dari Raffa:

| Model | Acc@0.5 test [95% CI] | Acc@0.25 | mIoU | RejAcc | Latensi |
|---|---|---|---|---|---|
| Grounding DINO (EN) | 13,4 [8,9–18,0] | 18,4 | 15,1 | 0,0 | 503 ms |
| Florence-2-large, CPG (EN) | 8,3 [4,8–12,1] | 16,6 | 12,4 | 0,0 | 768 ms |

Florence-2 lebih rendah secara keseluruhan dan lebih lambat. Florence-2 unggul pada kalimat posisi
absolut (17,9 vs 10,7, n = 28) tetapi kalah pada *class* (15,2 vs 27,3), *distance* (2,2 vs 8,9), dan
*size* (0,0 vs 5,4). CI keduanya masih tumpang tindih. Grounding DINO tetap menjadi model aplikasi.

## Rencana berikutnya

1. ~~Jalankan prediksi split val dan test~~ (selesai, lihat bagian di atas).
2. ~~Bandingkan query Indonesia vs Inggris~~ (selesai di tingkat keseluruhan; per kelompok query ada
   di `summary.md` evaluasi). Lanjutannya: lengkapi `TERM_MAP` atau terjemahkan seluruh kalimat.
3. ~~Uji pembuangan box yang sangat besar~~ (selesai, tidak membantu; lihat di atas).
4. ~~Uji model pembanding~~ (Florence-2 dan OWLv2 selesai).
5. Pertimbangkan pemuatan model saat start dan ukur latensi di CPU laptop sebelum Progress Check 2.
6. ~~Coba prompt nama kelas saja ditambah aturan posisi/ukuran~~ (dipakai, lihat Konfigurasi
   akhir).
7. Kalau zero-shot terlalu lemah untuk retak, pertimbangkan fine-tuning (misalnya di RDD2022) atau
   prompt yang lebih spesifik ("crack line on asphalt").

## Konfigurasi akhir (15 Des)

Bagian ini menggantikan ambang 0,30 dan angka evaluasi di bagian-bagian sebelumnya, yang
disimpan sebagai riwayat. Semua angka berasal dari `evaluate.py` Raffa yang dijalankan Lutfi;
angka resmi laporan tetap dijalankan ulang oleh Raffa dari file prediksi yang sama.

### Pipeline `predict()`

1. `prepare_query()`: normalisasi, lalu terjemahan istilah kerusakan dan frasa posisi/ukuran
   ("lubang yang paling kiri" → "leftmost pothole", "retak kulit buaya" → "alligator crack").
   Frasa disusun dari kalimat train dan val; semua 1.481 `query_en` tidak berubah oleh langkah ini.
2. Prompt = nama kelas saja ("pothole."). Kalimat tanpa nama kelas dikirim utuh.
3. Box dengan skor < 0,20 dibuang; box yang tumpang tindih (IoU ≥ 0,5) digabung ke box berskor
   tertinggi.
4. Kalau kalimat memuat relasi posisi/ukuran, hanya box yang memenuhinya dikembalikan:
   paling kiri/kanan (pusat x), terbesar/terkecil (luas), terdekat/terjauh (tepi bawah box,
   karena kamera menghadap ke depan jalan), sisi kiri/kanan/tengah (sepertiga lebar gambar;
   kalau tidak ada box di zona itu, box berskor tertinggi).

### Pemilihan di val (218 kalimat, Inggris)

| Konfigurasi | Acc@0.5 val | Overall val |
|---|---|---|
| Kalimat utuh, τ 0,30 (sebelumnya) | 12,9 | 12,4 |
| Nama kelas saja, tanpa aturan, τ terbaik (0,35) | 12,4 | 13,3 |
| **Nama kelas + aturan, τ 0,20 (dipakai)** | **17,2** | **16,5** |
| Nama kelas + aturan, τ 0,15 / 0,25 | 16,7 / 15,8 | 16,1 / 15,1 |

Yang dicoba dan tidak dipakai, semuanya di val: variasi prompt per kelas ("hole", "cracked
asphalt", "crack across the road", dan lain-lain), OWLv2 sebagai sumber kandidat, membatasi luas
box untuk kalimat ukuran/jarak, dan memakai pusat box untuk jarak. Selisihnya paling banyak 1–2
kalimat. Batas atasnya: box yang benar hanya ada di 24% kandidat (skor ≥ 0,20), jadi aturan
pemilihan apa pun tidak bisa melewati angka itu.

### Hasil test (223 kalimat, konfigurasi dikunci dari val, dijalankan sekali)

| Model | τ | Acc@0.25 | Acc@0.5 [95% CI] | mIoU | AnyHit@0.5 | RejAcc | Latensi GPU |
|---|---|---|---|---|---|---|---|
| **GDINO + aturan, kalimat Inggris** | 0,20 | 23,0 | **15,2** [10,2–20,6] | 16,9 | 20,3 | 0,0 | 456 ms |
| **GDINO + aturan, kalimat Indonesia** | 0,20 | 23,0 | **15,2** [10,2–20,6] | 16,9 | 20,3 | 0,0 | 512 ms |
| GDINO kalimat utuh (sebelumnya), Inggris | 0,30 | 15,7 | 11,5 [7,6–15,6] | 12,6 | 14,3 | 16,7 | 503 ms |
| GDINO kalimat utuh (sebelumnya), Indonesia | 0,30 | 7,8 | 3,7 | 6,2 | 4,1 | 33,3 | 505 ms |
| OWLv2 base ensemble | 0,05 (val) | 18,0 | 11,1 [6,6–16,0] | 13,5 | 30,4 | 0,0 | 660 ms |
| Florence-2-large | – | 16,6 | 8,3 [4,8–12,1] | 12,4 | 10,1 | 0,0 | 768 ms |

Kalimat Indonesia kini sama persis dengan kalimat Inggris, karena setelah terjemahan keduanya
menghasilkan nama kelas dan relasi yang sama.

Acc@0.5 test per kelompok (GDINO + aturan → sebelumnya):

| Kelompok | Acc@0.5 |
|---|---|
| Posisi sisi gambar (n = 28) | 28,6 (10,7) |
| Kelas saja (n = 66) | 24,2 (25,8) |
| Paling kiri/kanan (n = 41) | 14,6 (2,4) |
| Jarak (n = 45) | 4,4 (6,7) |
| Ukuran (n = 37) | 2,7 (2,7) |
| Lubang D40 (n = 82) | 3,7 (3,7) |
| Box target besar / sedang / kecil | 32,6 / 4,7 / 3,0 (24,4 / 3,1 / 3,0) |
| India / Indonesia | 9,6 / 20,4 (7,7 / 15,0) |

Median luas box teratas turun dari 19,6% ke 12,0% luas gambar (ground truth 3,0%); box yang
menutupi lebih dari separuh gambar turun dari 55 ke 40. Kegagalan: wrong_region 123,
poor_localization 38, wrong_instance 23.

Kalimat manual Raffa (24 kalimat bebas, test): Acc@0.5 GDINO + aturan 12,5, GDINO kalimat utuh
12,5, Florence-2 25,0, OWLv2 4,2. Dengan n = 24, satu kalimat setara 4,2 poin.

Yang belum teratasi: lubang dan kerusakan kecil (kandidatnya memang tidak ada), kalimat ukuran
dan jarak, dan penolakan kalimat yang objeknya tidak ada (RejAcc 0).

### Pembanding: OWLv2

`src/owlv2.py` memakai `google/owlv2-base-patch16-ensemble` (Apache-2.0). Kalimat utuh menjadi
satu label; text encoder CLIP hanya membaca 16 token. OWLv2 lebih baik pada lubang (D40 9,8 vs
3,7) dan box kecil (7,5 vs 3,0), tetapi lemah pada retak buaya (D20 4,6).

### Edge case (model asli, pothole_01, 1280×720)

| Kasus | Hasil |
|---|---|
| Diperkecil ke 64×48 | 1 box, hampir seluruh gambar |
| Diperbesar ke 8000 px | 1 box, koordinat mengikuti ukuran input |
| Kecerahan 15% | 1 box, di posisi yang sama dengan foto asli |
| Blur radius 8 | 1 box, melebar ke hampir seluruh jalan |
| 20×20 px | Ditolak: "Gambar terlalu kecil" |
| "gajah terbang", "a red sports car" | Tetap ada box (skor tertinggi 0,46 dan 0,84) |

Kalimat yang tidak relevan tidak bisa ditolak dengan ambang. `mentions_road_damage()` di
`src/prompts.py` mendeteksinya dari teks (tidak ada satu pun dari 2.962 kalimat dataset yang
ditandai) supaya aplikasi bisa memberi peringatan.

### File prediksi (Drive, folder "Prediksi Model (Lutfi)")

| File | Isi | Evaluasi |
|---|---|---|
| `gdino-v2_{val,test,manual}.json` | GDINO + aturan, `query_en` (konfigurasi akhir) | `--thr 0.0` |
| `gdino-v2-idn_{val,test}.json` | sama, `query_idn` | `--thr 0.0` |
| `owlv2_{val,test,manual}.json` | OWLv2, skor ≥ 0,01 | `--tune-on val` |
| `florence2_{val,test,manual}.json` | Florence-2, skor 1,0 | `--thr 0.0` |
| `gdino_*`, `gdino-idn_*`, `gdino-idn2_*` | versi sebelumnya, untuk perbandingan | `--thr 0.3` |

Semua file punya `latency_ms` per kalimat (GPU RTX 3050, tanpa waktu muat model).

### Kalimat untuk galeri demo

Diuji dengan `predict()` akhir pada kalimat `query_idn` dataset untuk 10 foto di `examples/`
(semuanya dari split train, ground truth disesuaikan ke ukuran foto contoh). Hanya 4 dari 30
kalimat yang benar (IoU ≥ 0,5):

| Foto | Kalimat | IoU |
|---|---|---|
| `rddc_2956.jpg` | Lubang terbesar | 0,87 |
| `rddc_2956.jpg` | Lubang yang paling dekat | 0,87 |
| `rddc_4709.jpg` | Lubang yang paling kanan | 0,89 |
| `rddc_4709.jpg` | Lubang terbesar | 0,89 |

Kalimat posisi dan ukuran pada 8 foto lain menunjuk kerusakan yang salah. Untuk demo, pakai
pasangan di atas; kegagalan pada foto lain bisa dipakai sebagai contoh batasan.

## Uji aplikasi dengan YOLO hibrida (18 Des)

Bobot `yolo-v3` (SHA256 cocok dengan Release). Dijalankan lewat `src/backend.py`, Acc@0.5 val
kalimat Inggris dan Indonesia 33,5% (209 kalimat yang objeknya ada), sama dengan hasil evaluasi.

Latensi CPU (i7-13700H, RAM 16 GB, PyTorch 2.15 CPU, 5 foto `examples/` × 3 ulangan, query
"lubang"): rata-rata 1,60 s, median 1,57 s, rentang 1,52–1,87 s. Pemanggilan pertama 10,3 s.

Pasangan demo (foto split val, IoU terhadap anotasi, sudah dicoba di browser):

| Foto | Kalimat | IoU |
|---|---|---|
| `rddc_277.jpg` | retak memanjang yang paling kanan | 0,83 |
| `rddc_2367.jpg` | retak melintang di sisi kanan gambar | 0,92 |
| `rddc_6787.jpg` | lubang yang paling kecil | 0,84 |
