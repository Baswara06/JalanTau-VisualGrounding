# JalanTau

> Jalan lebih terpantau, perjalanan lebih aman.

Mencari kerusakan jalan pada foto berdasarkan deskripsi teks bebas, menggunakan
*open-vocabulary visual grounding*. Tugas besar mata kuliah **Computer Vision**
(track Visual Grounding), tim **Herman Family**. Nama awal proyek ini RoadGround, yang masih
dipakai di beberapa dokumen internal.

> **Status:** tampilan web sudah jadi (landing page dan halaman analisis). Validasi input,
> antarmuka `predict()`, dan fungsi metrik sudah ada dan teruji. **Model grounding belum diintegrasikan**,
> sehingga aplikasi belum menghasilkan deteksi. Dataset, evaluasi, dan deployment
> belum dikerjakan. Lihat [Status implementasi](#status-implementasi).

## Masalah dan tujuan

Petugas survei jalan memeriksa banyak foto jalan untuk menemukan kerusakan. Detektor
kerusakan jalan yang umum (misalnya model yang dilatih pada RDD2022) hanya mengenali
kelas tetap seperti *pothole* atau *crack*. Petugas sering perlu mencari kerusakan yang
lebih spesifik, misalnya "lubang besar di lajur kiri" atau "retak memanjang dekat
marka", sesuatu yang tidak bisa diungkapkan dengan label kelas.

Visual grounding menerima deskripsi bahasa alami dan mengembalikan lokasi area yang
cocok, sehingga cocok untuk kebutuhan ini. Tujuan proyek:

1. Membandingkan 2–3 model grounding pretrained pada foto kerusakan jalan.
2. Menyiapkan prompt dan ambang yang sesuai untuk domain jalan, termasuk query
   berbahasa Indonesia.
3. Membangun aplikasi web yang menerima foto dan deskripsi, lalu menampilkan
   *bounding box* beserta skornya.
4. Mengevaluasi model dengan Acc@0.5 IoU dan mean IoU pada test set beranotasi.

### Skenario pengguna

Seorang petugas survei Bina Marga baru selesai menyusuri satu ruas jalan kabupaten
dengan mobil survei. Dashcam merekam ratusan foto. Sebelum menyusun usulan perbaikan,
petugas itu perlu menandai lubang besar di lajur kiri yang paling berbahaya bagi
pengendara motor. Petugas mengunggah foto satu per satu, menulis "lubang besar di lajur
kiri", lalu memeriksa kotak yang ditandai aplikasi. Petugas tidak perlu menelusuri setiap
lubang kecil yang juga ditemukan detektor biasa.

### Query yang tidak bisa dijawab detektor kelas tetap

Detektor kelas tetap hanya bisa menjawab "di mana ada *pothole*" atau "di mana ada
*crack*". Kebutuhan petugas sering menyangkut ukuran, posisi, atau hubungan dengan objek
lain:

| Query | Yang diperlukan | Detektor kelas tetap |
|---|---|---|
| lubang besar di lajur kiri | ukuran + posisi | semua *pothole*, petugas memilah sendiri |
| retak memanjang dekat marka | jenis + relasi dengan objek lain | semua *longitudinal crack*, marka tidak dikenali |
| lubang yang tergenang air | atribut visual | tidak ada kelas "tergenang" |
| retak di bahu jalan | posisi relatif terhadap badan jalan | tidak membedakan bahu dan lajur |

Kemampuan model grounding untuk menjawab query seperti ini belum diuji. Hasilnya akan
dilaporkan per kelompok query (jenis, ukuran, posisi, bahasa) setelah evaluasi berjalan.

## Alur penggunaan

1. Buka landing page, lalu tekan **Masuk** atau **Pantau Sekarang**. Tidak perlu login.
2. Unggah foto jalan atau pilih salah satu contoh foto.
3. Tulis deskripsi kerusakan atau pilih contoh deskripsi.
4. Atur ambang skor bila perlu, lalu klik **Cari kerusakan**.
5. Aplikasi menampilkan foto dengan kotak di area yang cocok, skor tiap temuan, dan
   waktu inferensi. Foto dan hasil pencarian tidak disimpan sebagai riwayat.

Langkah 5 baru menampilkan kotak setelah model diintegrasikan.

### Fitur halaman analisis

| Fitur | Kegunaan |
|---|---|
| Mode **Kotak** | Menandai lokasi temuan beserta label dan skornya |
| Mode **Sorot** | Menggelapkan bagian foto di luar temuan |
| Mode **Bandingkan** | Membandingkan foto dengan dan tanpa kotak lewat pembatas geser |
| Mode **Foto asli** | Menyembunyikan semua kotak |
| Daftar temuan | Klik satu temuan untuk mendekatinya di foto |
| Zoom, geser, **Unduh PNG** | Memeriksa detail dan menyimpan hasil |

Query berbahasa Indonesia dinormalisasi dan istilah kerusakan yang dikenal diterjemahkan
ke bahasa Inggris (`src/prompts.py`), karena model grounding umumnya dilatih dengan
teks berbahasa Inggris.

## Tech stack

| Bagian | Pilihan | Alasan |
|---|---|---|
| Bahasa | Python 3.10+ | Model grounding, aplikasi, dan evaluasi memakai satu bahasa |
| Antarmuka | Gradio 6 | Komponen upload gambar, teks, dan slider sudah tersedia |
| Server web | FastAPI + Uvicorn (terpasang bersama Gradio) | Menyajikan landing page dan halaman Gradio dalam satu proses |
| Landing page dan viewer | HTML, CSS, JavaScript tanpa framework | Tidak perlu proses build |
| Pengolahan gambar | Pillow | Validasi, resize, dan menggambar kotak |
| Model | Belum dipilih (kandidat: Grounding DINO, OWLv2, Florence-2) | Ditentukan dari hasil perbandingan; lihat [docs/decisions.md](docs/decisions.md) |
| Tes dan linting | pytest, Ruff | Ringan dan cukup untuk proyek ini |

Alasan pemilihan dicatat di [docs/decisions.md](docs/decisions.md).

## Struktur repositori

```
.
├── app.py              # Server web, antarmuka Gradio, dan event handler
├── ui.py               # Tema Gradio, navbar, footer, dan HTML viewer hasil
├── assets/
│   ├── landing.*       # Landing page (HTML, CSS, JavaScript)
│   ├── workspace.*     # Tata letak responsif dan viewer halaman analisis
│   ├── workspace.css   # Gaya halaman analisis (panel input + kanvas)
│   └── *.jpg, *.svg    # Foto latar, logo, dan favicon
├── src/
│   ├── predict.py      # Antarmuka inferensi predict() — dipakai app dan evaluasi
│   ├── prompts.py      # Validasi, normalisasi, dan terjemahan istilah query
│   ├── evaluate.py     # Metrik grounding (IoU per sampel, Acc@IoU, mean IoU)
│   └── utils.py        # Validasi gambar, resize, IoU, menggambar kotak
├── tests/              # Tes pytest untuk modul di atas
├── data/               # Dokumentasi dataset dan anotasi (gambar tidak di-commit)
├── examples/           # Beberapa foto kecil untuk demo
├── notebooks/          # Eksperimen dan eksplorasi model
├── docs/               # Keputusan teknis, brand sheet, protokol anotasi, laporan
├── requirements.txt    # Dependensi aplikasi
├── requirements-dev.txt# Dependensi pengembangan (pytest, Ruff)
└── pyproject.toml      # Konfigurasi pytest dan Ruff
```

`predict()` sengaja dipisahkan dari Gradio agar aplikasi dan skrip evaluasi memakai
pipeline yang sama. Kontraknya ditulis di bagian atas
[src/predict.py](src/predict.py).

## Instalasi

Butuh Python 3.10 atau lebih baru (sudah diuji dengan Python 3.13).

```bash
git clone https://github.com/Baswara06/JalanTau-VisualGrounding.git
cd JalanTau-VisualGrounding
python -m venv .venv
```

Aktifkan virtual environment:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

Lalu pasang dependensi:

```bash
pip install -r requirements-dev.txt   # untuk pengembangan (termasuk pytest dan Ruff)
pip install -r requirements.txt       # cukup untuk menjalankan aplikasi saja
```

Dependensi model (PyTorch, Transformers) belum dimasukkan dan akan ditambahkan setelah
model dipilih.

## Menjalankan aplikasi

```bash
python app.py
```

| Alamat | Isi |
|---|---|
| http://127.0.0.1:7860/ | Landing page |
| http://127.0.0.1:7860/app/ | Halaman analisis |

Tambahkan `?q=` untuk mengisi deskripsi otomatis, misalnya `/app/?q=retak%20buaya`. Host dan
port bisa diubah lewat `GRADIO_SERVER_NAME` dan `GRADIO_SERVER_PORT`.

Unggahan dibatasi 10 MB, dan foto yang sisi terpanjangnya
lebih dari 1600 px diperkecil sebelum diproses. Saat ini aplikasi memvalidasi input dan
menampilkan pesan bahwa model belum tersedia.

Foto (`.jpg`, `.jpeg`, `.png`, `.webp`) di folder `examples/` otomatis muncul sebagai
galeri **Contoh foto**, sehingga demo bisa berjalan tanpa upload. Galeri disembunyikan
selama folder itu kosong. Foto contoh harus di bawah 500 KB dan lisensinya mengizinkan
(lihat [CONTRIBUTING.md](CONTRIBUTING.md)).

## Tes dan linting

```bash
pytest              # menjalankan semua tes
ruff check .        # linting
ruff format .       # merapikan format kode
```

Jalankan ketiganya sebelum membuka pull request.

## Status implementasi

| Komponen | Status |
|---|---|
| Landing page | Selesai, responsif dari HP sampai monitor besar |
| Halaman analisis (upload, query, ambang, viewer hasil) | Selesai, menampilkan pesan "deteksi belum tersedia" |
| Validasi gambar dan query, pesan error untuk pengguna | Selesai dan teruji |
| Galeri contoh foto dari `examples/` | Selesai dan teruji; belum ada foto contoh |
| Terjemahan istilah kerusakan Indonesia → Inggris | Daftar awal, perlu diuji dengan model |
| Antarmuka `predict()` | Kontrak selesai; inferensi belum ada |
| Fungsi metrik (IoU, Acc@IoU, mean IoU) | Selesai dan teruji |
| Pemuatan anotasi dan evaluasi pada test set | Belum, menunggu format anotasi |
| Pemilihan dan integrasi model | Belum |
| Dataset dan anotasi | Belum |
| Hosting online (Hugging Face Spaces) | Tidak dipakai; demo dijalankan lokal, lihat [keputusan 002](docs/decisions.md) |

## Tim

| Anggota | Tanggung jawab | Modul utama |
|---|---|---|
| Raihan Wendra Baswara | Aplikasi web, utilitas bersama, README, deployment | `app.py`, `ui.py`, `assets/`, `src/utils.py` |
| Achmad Raffa Adhyaksa | Dataset, anotasi ground truth, skrip evaluasi dan metrik | `data/`, `src/evaluate.py` |
| Muhammad Lutfi Fitriansyah | Pemilihan model, inferensi, prompt, perbandingan model | `src/predict.py`, `src/prompts.py` |

Asisten dosen: Rifqi Azhad. Arahan kerja dan target per kriteria rubrik ada di
[PANDUAN.md](PANDUAN.md); aturan kolaborasi ada di [CONTRIBUTING.md](CONTRIBUTING.md).

## Referensi

- Xiao dkk. (2024) — [Towards Visual Grounding: A Survey](https://arxiv.org/abs/2412.20206)
- Liu dkk. (2024) — [Grounding DINO](https://mlanthology.org/eccv/2024/liu2024eccv-grounding)
- Xiao dkk. (2024) — [Florence-2](https://openaccess.thecvf.com/content/CVPR2024/papers/Xiao_Florence-2_Advancing_a_Unified_Representation_for_a_Variety_of_Vision_CVPR_2024_paper.pdf)
- Arya dkk. — [RDD2022 Dataset](https://doi.org/10.1002/gdj3.260)
- Xiao dkk. (2025) — [RoadBench](https://arxiv.org/abs/2507.17353)
- [PaveCap](https://arxiv.org/abs/2408.04110)
- [Multi-Modal Deep Learning untuk Pavement Condition](https://trid.trb.org/View/2781257)
- [PaveBench Dataset](https://huggingface.co/datasets/liuliu123456/PaveBench)

Jurnal kerja: [Google Docs](https://docs.google.com/document/d/1RlFEnLXZwUQ9DL6Cioy53KwUWT9dW7Dzt9P26ShYQnc/edit?usp=sharing).

## Lisensi dan atribusi

Kode proyek ini berlisensi MIT ([LICENSE](LICENSE)). Komponen pihak ketiga:

| Komponen | Lisensi | Dipakai untuk |
|---|---|---|
| [Gradio](https://github.com/gradio-app/gradio) | Apache-2.0 | Antarmuka web |
| [Pillow](https://github.com/python-pillow/Pillow) | MIT-CMU | Pengolahan gambar |
| [FastAPI](https://github.com/fastapi/fastapi) | MIT | Server web |
| [Uvicorn](https://github.com/encode/uvicorn) | BSD-3-Clause | Menjalankan server |
| [Plus Jakarta Sans](https://fonts.google.com/specimen/Plus+Jakarta+Sans) | OFL-1.1 | Font, dimuat dari Google Fonts |
| Foto contoh demo (`examples/rddc_*.jpg`) dari [RDDC2024-ID](https://github.com/endurancechallengeindonesia/RDDC2024-ID) | MIT | Galeri contoh foto di aplikasi |
| Foto jalan (`assets/hero.jpg`, `assets/pothole.jpg`) | Belum dicatat, dilengkapi tim | Latar dan ilustrasi landing page |

Kotak kuning pada landing page adalah ilustrasi, bukan hasil model.

Model dan dataset akan ditambahkan ke tabel ini beserta lisensinya saat dipakai. Sumber
dataset dicatat di [data/README.md](data/README.md).
