# JalanTau

> Jalan lebih terpantau, perjalanan lebih aman.

Mencari kerusakan jalan pada foto berdasarkan deskripsi teks bebas, menggunakan
*open-vocabulary visual grounding*. Tugas besar mata kuliah **Computer Vision**
(track Visual Grounding), tim **Herman Family**. Nama awal proyek ini RoadGround, yang masih
dipakai di beberapa dokumen internal.

> **Status:** aplikasi berjalan secara lokal. Kalau bobot hasil latih tersedia, model yang dipakai
> adalah YOLO11m hibrida (Acc@0.5 test 36,9%), selain itu Grounding DINO tiny zero-shot (15,2%).
> Laporan teknis dikumpulkan terpisah sebagai PDF. Akurasinya masih terbatas. Lihat
> [Hasil evaluasi](#hasil-evaluasi) dan [Status implementasi](#status-implementasi).

## Mulai cepat (untuk dosen dan asisten)

Butuh Python 3.10 atau lebih baru, Git, dan internet. Tiga perintah, tanpa mengubah apa pun:

```bash
git clone https://github.com/Baswara06/JalanTau-VisualGrounding.git
cd JalanTau-VisualGrounding
python scripts/pasang.py --jalankan
```

(Di Windows, `py scripts/pasang.py --jalankan` juga bisa.) Skrip membuat lingkungan Python `.venv`,
memasang semua paket, mengunduh bobot model YOLO dari halaman Release dan memeriksa checksum-nya,
lalu menjalankan aplikasi. Pemasangan pertama sekitar 5 sampai 15 menit, tergantung koneksi.
Setelah muncul `Running on local URL`, buka **http://127.0.0.1:7860**.

Untuk mencoba tanpa menyiapkan data: buka **Uji cepat** (`/app/`), pilih salah satu foto di folder
`examples/`, tulis `lubang paling kiri`, lalu klik **Cari kerusakan**. Untuk alur lengkap, daftar akun di
`/masuk` lalu buat proyek dan unggah beberapa foto dari `examples/`. Pemakaian penuh ada di
[Menjalankan aplikasi](#menjalankan-aplikasi), dan kalau ada masalah lihat
[Kalau ada masalah](#6-kalau-ada-masalah).

Pencarian atau unggahan foto pertama lebih lama (sampai sekitar satu menit di CPU) karena model
sedang dimuat. Sesudahnya satu pencarian hanya sekitar satu detik.

Hasil yang dilaporkan (Acc@0.5 36,9%) memakai model YOLO. Kalau pengunduhan bobot gagal, aplikasi
tetap jalan dengan Grounding DINO (15,2%), dan nama model yang aktif tertulis di halaman **Info aplikasi**.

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

Kemampuan model grounding untuk menjawab query seperti ini sudah diuji, dan hasilnya belum
memuaskan: lihat [Hasil evaluasi](#hasil-evaluasi). Rincian awal per kelompok query
ada di [docs/model-notes.md](docs/model-notes.md), dan rincian lengkap dari evaluasi dataset ada di
[docs/report/dataset-dan-evaluasi.md](docs/report/dataset-dan-evaluasi.md).

## Alur penggunaan

1. Buka landing page, lalu tekan **Cek Cepat**. Tidak perlu login.
2. Unggah foto jalan atau pilih salah satu pasangan contoh.
3. Tulis deskripsi kerusakan atau pilih contoh deskripsi.
4. Atur ambang skor bila perlu, lalu klik **Cari kerusakan**.
5. Aplikasi menampilkan foto dengan kotak di area yang cocok, lalu ringkasan di bawahnya:
   jumlah temuan, skor tertinggi, waktu proses, ukuran gambar, model yang dipakai, dan tabel
   posisi serta ukuran tiap kotak. Foto dan hasil pencarian tidak disimpan sebagai riwayat.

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
| Model (utama) | YOLO11m hasil fine-tune (Ultralytics, AGPL-3.0) + aturan posisi/ukuran, dipakai kalau bobot ada | Acc@0.5 test tertinggi (36,9%); lihat [docs/hasil_peningkatan.md](docs/hasil_peningkatan.md) |
| Model (cadangan) | Grounding DINO tiny (`IDEA-Research/grounding-dino-tiny`), zero-shot, lewat Hugging Face Transformers dan PyTorch | Menerima kalimat rujukan, berlisensi Apache-2.0, dan cukup ringan untuk CPU. Dibandingkan dengan Florence-2-large; lihat [docs/model-notes.md](docs/model-notes.md) |
| Tes dan linting | pytest, Ruff | Ringan dan cukup untuk proyek ini |

Alasan pemilihan dicatat di [docs/decisions.md](docs/decisions.md).

## Struktur repositori

```
.
├── app.py              # Server web, antarmuka Gradio, dan event handler
├── ui.py               # Tema Gradio, navbar, footer, dan HTML viewer hasil
├── assets/
│   ├── landing.*       # Landing page (HTML, CSS, JavaScript)
│   ├── workspace.*     # Gaya, tata letak responsif, dan viewer halaman Uji cepat
│   ├── masuk, dashboard, proyek-baru, review, laporan, info, akun  # Halaman aplikasi proyek (HTML, JS)
│   ├── halaman.css, review.css, laporan.css, info.css, bersama.css  # Gaya halaman proyek
│   ├── tur.js          # Panduan singkat untuk akun baru
│   └── *.jpg, *.svg    # Foto latar, logo, dan favicon
├── src/
│   ├── backend.py      # Memilih model aplikasi: YOLO hibrida atau Grounding DINO
│   ├── predict.py      # Antarmuka inferensi predict() (Grounding DINO) — dipakai app dan evaluasi
│   ├── yolo_backend.py # Detektor YOLO11m + aturan posisi/ukuran
│   ├── florence2.py    # Model pembanding Florence-2
│   ├── owlv2.py        # Model pembanding OWLv2
│   ├── prompts.py      # Validasi, normalisasi, dan terjemahan istilah query
│   ├── evaluate.py     # Metrik grounding (IoU per sampel, Acc@IoU, mean IoU)
│   └── utils.py        # Validasi gambar, resize, IoU, menggambar kotak
├── scripts/
│   ├── online.ps1          # Buka salinan aplikasi lewat Cloudflare Quick Tunnel
│   ├── run_predictions.py  # Prediksi satu split ke format evaluasi
│   ├── run_yolo_predictions.py  # Prediksi satu split dengan detektor YOLO
│   └── try_grounding.py    # Uji cepat model pada beberapa foto
├── tests/              # Tes pytest untuk modul di atas
├── data/               # Dokumentasi dataset dan anotasi (gambar tidak di-commit)
├── dataset_eval/       # Pipeline dataset dan skrip evaluasi (punya README sendiri)
├── preds/              # File prediksi YOLO dan hibrida
├── results/            # Hasil evaluasi: tabel, grafik, dan analisis kegagalan
├── examples/           # Foto kecil untuk tombol contoh demo
├── notebooks/          # Eksperimen dan eksplorasi model
├── docs/
│   ├── decisions.md    # Keputusan teknis beserta alasannya
│   ├── model-notes.md  # Catatan model: uji cepat, latensi, hasil val/test
│   ├── hasil_peningkatan.md  # Hasil detektor YOLO + aturan posisi
│   ├── papers/         # Ringkasan paper
│   └── report/         # Bagian-bagian laporan
├── PANDUAN.md          # Arahan kerja tim per kriteria rubrik
├── requirements.txt    # Dependensi aplikasi
├── requirements-dev.txt# Dependensi pengembangan (pytest, Ruff)
├── requirements-yolo.txt    # Dependensi opsional backend YOLO
└── pyproject.toml      # Konfigurasi pytest dan Ruff
```

`predict()` sengaja dipisahkan dari Gradio agar aplikasi dan skrip evaluasi memakai
pipeline yang sama. Kontraknya ditulis di bagian atas
[src/predict.py](src/predict.py).

## Menjalankan aplikasi

Cara tercepat ada di [Mulai cepat](#mulai-cepat-untuk-dosen-dan-asisten). Di bawah ini langkah yang
sama secara manual, lalu pemakaian, pengaturan, dan jalan keluar kalau ada masalah. Aplikasi juga
bisa dibuka orang lain lewat alamat publik sementara
(lihat [Membuka lewat internet](#membuka-lewat-internet-sementara)).

### 1. Prasyarat

| Kebutuhan | Keterangan |
|---|---|
| Python 3.10 atau lebih baru | Diuji dengan 3.13. Cek dengan `python --version` |
| Git | Untuk mengunduh kode |
| Ruang disk | Sekitar 3 GB (PyTorch dan model) |
| RAM | Minimal 4 GB, disarankan 8 GB |
| GPU | Tidak wajib. Aplikasi berjalan di CPU |
| Internet | Hanya untuk memasang paket, mengunduh bobot, dan memuat peta |

### 2. Pasang (sekali saja)

Cukup `python scripts/pasang.py` (menjalankan semua langkah di bawah). Secara manual:

Windows (PowerShell):

```powershell
git clone https://github.com/Baswara06/JalanTau-VisualGrounding.git
cd JalanTau-VisualGrounding
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m pip install -r requirements-yolo.txt
mkdir models -Force
curl.exe -L -o models\roadspot-yolo.pt https://github.com/Baswara06/JalanTau-VisualGrounding/releases/download/yolo-v3/roadspot-yolo.pt
```

macOS atau Linux:

```bash
git clone https://github.com/Baswara06/JalanTau-VisualGrounding.git
cd JalanTau-VisualGrounding
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m pip install -r requirements-yolo.txt
mkdir -p models
curl -L -o models/roadspot-yolo.pt https://github.com/Baswara06/JalanTau-VisualGrounding/releases/download/yolo-v3/roadspot-yolo.pt
```

Catatan pemasangan:
- `requirements-yolo.txt` dan bobot `roadspot-yolo.pt` (sekitar 40 MB) membuat aplikasi memakai model
  YOLO11m hibrida (Acc@0.5 36,9%). Tanpa keduanya aplikasi tetap jalan dengan Grounding DINO
  (15,2%), yang bobotnya (sekitar 0,7 GB) diunduh otomatis dari Hugging Face saat pencarian pertama.
- Di Windows, PyTorch dari PyPI adalah build CPU. Untuk GPU NVIDIA, pasang PyTorch dari index CUDA
  lebih dulu: [docs/model-notes.md](docs/model-notes.md#instalasi-dengan-gpu-nvidia).
- Untuk pengembangan (tes dan lint): `pip install -r requirements-dev.txt`.

### 3. Jalankan

Pakai Python milik proyek (`.venv`), jangan `python` atau `py` biasa. Komputer sering punya beberapa
Python, dan paketnya hanya terpasang di `.venv`.

```powershell
# Windows
.venv\Scripts\python.exe app.py
```

```bash
# macOS atau Linux
.venv/bin/python app.py
```

Atau aktifkan dulu supaya cukup mengetik `python app.py`:

```powershell
.venv\Scripts\activate        # Windows; di depan baris muncul (.venv)
python app.py
```

Tunggu sampai muncul `Running on local URL: http://127.0.0.1:7860`, lalu buka alamat itu di browser.
Hentikan dengan **Ctrl+C**.

| Alamat | Isi |
|---|---|
| http://127.0.0.1:7860/ | Beranda |
| http://127.0.0.1:7860/masuk | Masuk dan daftar |
| http://127.0.0.1:7860/dashboard | Semua proyek |
| http://127.0.0.1:7860/proyek-baru | Proyek baru |
| http://127.0.0.1:7860/app/ | Uji cepat: satu foto dan satu kalimat, tanpa akun |
| http://127.0.0.1:7860/info | Info aplikasi |

### 4. Pemakaian pertama

1. Buka `/masuk`, pilih **Daftar**, buat akun (kata sandi minimal 10 karakter). Akun baru mendapat
   panduan singkat yang menyorot fitur penting.
2. **Proyek baru**: isi nama dan daerah, pilih foto atau satu folder, lalu cek lokasi di peta.
3. Setelah dianalisis, halaman **Review** terbuka. Tulis kalimat di kolom *Tunjuk kerusakan*, misalnya
   `lubang terdekat`, lalu periksa dan tandai hasilnya.
4. Buka **Laporan** dari halaman proyek untuk dicetak atau disimpan sebagai PDF.

Foto contoh ada di folder `examples/`. Pencarian pertama memuat model dan lebih lama (sekitar 10
detik di CPU). Jalankan satu pencarian sebelum demo supaya model sudah siap.

### 5. Pengaturan

| Variabel lingkungan | Fungsi |
|---|---|
| `GRADIO_SERVER_PORT` | Port (bawaan 7860) |
| `GRADIO_SERVER_NAME` | Alamat. `0.0.0.0` agar bisa dibuka perangkat lain di jaringan yang sama |
| `JALANTAU_DATA_DIR` | Folder database dan foto (bawaan `outputs/rekap`) |
| `ROADSPOT_BACKEND` | `auto` (bawaan), `dino`, atau `yolo-hybrid` |
| `ROADSPOT_YOLO_WEIGHTS` | Lokasi bobot YOLO bila bukan `models/roadspot-yolo.pt` |

Contoh di PowerShell: `$env:GRADIO_SERVER_PORT = "7870"; .venv\Scripts\python.exe app.py`.

### 6. Kalau ada masalah

| Pesan atau gejala | Penyebab dan jalan keluar |
|---|---|
| `No module named 'gradio'` | Memakai Python yang salah. Jalankan dengan `.venv\Scripts\python.exe app.py` |
| Nama model di Info aplikasi `grounding-dino-tiny` | Bobot YOLO belum ada di `models/roadspot-yolo.pt` atau `requirements-yolo.txt` belum dipasang |
| `Address already in use` atau port 7860 terpakai | Ada aplikasi lama yang masih jalan. Tutup dengan Ctrl+C, atau ganti port lewat `GRADIO_SERVER_PORT` |
| Pencarian pertama sangat lama | Normal: model sedang dimuat. Grounding DINO juga mengunduh bobotnya sekali |
| Peta kosong atau abu-abu | Peta dimuat dari internet. Cek koneksi |
| Unggah satu foto lama (3 sampai 20 detik di CPU) | Normal: empat jenis kerusakan dicari satu per satu |
| Halaman tidak berubah setelah pembaruan | Tekan Ctrl+F5. Setelah `git pull` yang mengubah Python, jalankan ulang aplikasi |

Unggahan dibatasi 10 MB, dan foto yang sisi terpanjangnya lebih dari 1600 px diperkecil sebelum
diproses. Input yang tidak valid (bukan gambar, kalimat kosong atau lebih dari 200 karakter) dan
kegagalan memuat model ditampilkan sebagai pesan yang jelas.

### Membuka lewat internet (sementara)

Untuk dicoba orang lain tanpa memasang apa pun, aplikasi bisa dibuka lewat Cloudflare Quick Tunnel
(gratis, tanpa akun). Skrip `scripts/online.ps1` melayani **salinan** data (`outputs/publik`) di port
7861, jadi data asli tidak tersentuh.

```powershell
winget install Cloudflare.cloudflared     # sekali saja, lalu buka PowerShell baru
powershell -ExecutionPolicy Bypass -File scripts\online.ps1
```

Tunggu sampai muncul alamat `https://…trycloudflare.com`, lalu kirim alamat itu. **Ctrl+C** menutupnya.
Alamatnya berganti setiap kali dinyalakan, laptop harus menyala, dan tambahkan `-Baru` untuk
menyalin ulang data. Salinan awal dibuat dari `outputs/rekap`. Orang di Wi-Fi yang DNS-nya
memblokir `trycloudflare.com` (misalnya sebagian jaringan kampus) sebaiknya membuka lewat data
seluler. Siapa pun yang punya alamatnya bisa mendaftar dan mengubah isi salinan itu, jadi jangan
unggah data pribadi. Ini untuk mencoba, bukan untuk dipasang permanen.

### Model yang dipakai (YOLO hibrida atau Grounding DINO)

Aplikasi memakai model ini secara otomatis kalau bobotnya ada. Pada split test, YOLO11m hasil fine-tune dengan
aturan posisi/ukuran yang sama (hibrida-fallback) mencapai Acc@0.5 36,9% [30,6-43,4], dibanding
15,2% untuk Grounding DINO ([docs/hasil_peningkatan.md](docs/hasil_peningkatan.md)). Untuk
memakainya:

1. `pip install -r requirements-yolo.txt` (setelah PyTorch terpasang).
2. Letakkan bobot hasil latih di `models/roadspot-yolo.pt`, atau arahkan dengan variabel
   `ROADSPOT_YOLO_WEIGHTS`. Bobot tidak ada di repositori (`*.pt` diabaikan git).
3. Jalankan aplikasi seperti di atas. Dengan `ROADSPOT_BACKEND=auto` (bawaan), aplikasi memakai YOLO
   kalau bobot dan ultralytics ada, selain itu Grounding DINO. Isi `ROADSPOT_BACKEND=dino` atau
   `yolo-hybrid` untuk memaksa salah satunya. Nama model yang dipakai tampil di panel analisis.

Catatan: detektor YOLO hanya mengenal empat kelas kerusakan, jadi deskripsi harus menyebut jenis
kerusakannya (misalnya "lubang paling kiri"); deskripsi tanpa jenis kerusakan menghasilkan
"Tidak ada temuan". Ambang bawaan 0,03 adalah hasil tuning di val. Skrip evaluasi tetap memanggil
`src/predict.py` langsung, jadi hasilnya tidak bergantung pada pengaturan ini. Bobot yang
dievaluasi di laporan adalah `yolo-v3` (dilatih pada 5.256 baris data latih, lihat
[data/README.md](data/README.md)). Bobot dibagikan lewat GitHub Release; SHA256 berkas yang dievaluasi:
`3a4e75e681106d4049df6c092dd42b6838514f026232cc6e420b5ca4a8546112` ([unduh `roadspot-yolo.pt`](https://github.com/Baswara06/JalanTau-VisualGrounding/releases/download/yolo-v3/roadspot-yolo.pt)).
Ambang bawaan 0,03 berasal dari tuning di val (`results/eval_val_yolo-v3/`), bukan dari test.

Tabel **Contoh berhasil** berisi pasangan foto dan kalimat yang hasilnya benar pada model yang
sedang aktif. Untuk YOLO hibrida, tabel **Contoh batasan** sengaja memperlihatkan hasil yang salah:
genangan air di lubang tidak dikenali, dan box tetap digambar walau jenis kerusakan yang diminta
tidak ada. Keduanya pasangan pilihan, jadi bukan gambaran akurasi rata-rata.

Foto untuk tombol contoh ada di folder `examples/`. Foto contoh harus di bawah 500 KB dan
lisensinya mengizinkan dipakai ulang.

## Aplikasi pemantauan jalan

Aplikasi ini untuk pengelola jalan, misalnya Dinas PU atau perusahaan di bidang infrastruktur jalan,
yang sudah punya kumpulan foto jalan dari survei, dokumentasi internal, atau laporan warga. Alurnya: beranda (`/`) → masuk atau daftar (`/masuk`)
→ dashboard semua proyek/daerah (`/dashboard`) → halaman proyek. Profil akun ada di `/akun`.

| Halaman | Isi |
|---|---|
| Dashboard | Ringkasan angka, proyek yang menunggu ditinjau, tabel semua proyek, peta |
| Proyek | Tahap kerja (unggah, analisis, review, laporan), peta sebaran, ringkasan prioritas, daftar foto dengan filter, lokasi kerusakan, dan **Kelola** untuk status, penanggung jawab (nama diketik bebas) dan tenggat, serta lokasi dengan link Google Maps. **Tambah foto** membuka langkah foto dan lokasi langsung ke proyek itu |
| Proyek baru (`/proyek-baru`) | Tiga langkah: data proyek, foto (satuan atau satu folder), lalu tinjau lokasi: geotag EXIF tampil di peta, foto tanpa geotag diisi manual |
| Review hasil (`/review?proyek=<id>`) | Periksa kotak tiap foto, tunjuk satu kerusakan dengan kalimat (visual grounding), analisis ulang dengan ambang lain, beri catatan, tandai sudah direview atau tolak |
| Laporan (`/laporan?proyek=<id>`) | Laporan A4 siap cetak atau simpan PDF: ringkasan, peta, daftar prioritas dengan link Google Maps, tanda tangan, dan satu bagian per foto. Foto yang ditolak tidak ikut |
| Info aplikasi (`/info`, lewat logo akun) | Cara skor dihitung, model, dan batasannya |
| Akun (lewat logo akun) | Nama akun, ganti kata sandi, dan **Panduan singkat** yang juga muncul sekali untuk akun baru |

Setiap foto dianalisis untuk empat jenis kerusakan. Lokasi dibaca dari GPS di foto atau dipilih di
peta. Petugas lalu memeriksa hasilnya, mengubah status, lalu menetapkan penanggung jawab dan tenggat. Foto
yang ditandai `Selesai` atau `Ditolak` (salah deteksi) tidak lagi masuk antrean.

**Batasan.** Skor prioritas dan tingkat keparahan (`src/rekap.py`) adalah aturan bantu yang belum
divalidasi oleh pengelola jalan. Keparahan lubang memakai luas kotak dibanding luas foto: Ringan < 0,4%,
Sedang 0,4–1,4%, Berat ≥ 1,4%, yaitu tertil dari 525 lubang beranotasi di split train. Kedalaman
tidak terukur dan jarak kamera memengaruhi hasilnya.

### Akun

```bash
.venv\Scripts\python.exe scripts\buat_akun.py   # opsional; akun juga bisa dibuat lewat halaman Daftar
```

Siapa pun bisa mendaftar. Setiap akun hanya melihat dan mengubah proyeknya sendiri, jadi akun baru
mulai dari kosong. Proyek belum bisa dibagikan antar akun, dan belum ada pemulihan kata sandi.

### Database

SQLite di `outputs/rekap/` (tidak di-commit), atau folder lain lewat `JALANTAU_DATA_DIR`. Skema
bernomor versi dan dimutakhirkan otomatis saat aplikasi dibuka. Untuk mengubah skema, tambahkan satu
entri di akhir `MIGRATIONS` (`src/db.py`) dan jangan ubah entri lama.

```bash
.venv\Scripts\python.exe scripts\cadangkan.py    # zip database dan foto ke outputs/cadangan/
```

File cadangan berisi foto dan akun, jadi jangan dibagikan ke publik.

### Akses bersama

Agar bisa dibuka anggota lain di Wi-Fi yang sama, jalankan `$env:GRADIO_SERVER_NAME = "0.0.0.0"; .venv\Scripts\python.exe app.py`
lalu buka `http://<IP-laptop>:7860/masuk`. Koneksinya HTTP tanpa enkripsi, jadi pakai hanya di
jaringan tepercaya. Untuk internet, letakkan di belakang HTTPS.

### Mengubah aplikasi

| Yang diubah | File |
|---|---|
| Halaman masuk, dashboard, akun | `assets/{masuk,dashboard,akun}.{html,js}`, `assets/umum.js`, `assets/halaman.css` |
| Endpoint `/api/...` | `src/api.py` |
| Proyek, skor, keparahan, rekap | `src/rekap.py` |
| Skema database, cadangan | `src/db.py` |
| Akun dan sesi | `src/akun.py` |

REST API bisa diuji dengan Postman memakai
[koleksi ini](docs/postman/JalanTau.postman_collection.json). Jalankan request "Masuk" lebih dulu.

## Tes dan linting

```bash
.venv\Scripts\python.exe -m pytest -q       # 188 tes
.venv\Scripts\python.exe -m ruff check .    # linting
.venv\Scripts\python.exe -m ruff format .   # merapikan format kode
```

(Di macOS atau Linux: `.venv/bin/python -m ...`.) Jalankan ketiganya sebelum membuka pull request.

## Hasil evaluasi

Setiap sampel adalah satu pasangan (foto, kalimat) dengan satu kotak ground truth. Split
dibuat per citra (70/15/15, seed 42), dengan 218 kalimat di val dan 223 kalimat di test.
Prediksinya adalah kotak dengan skor tertinggi. Grounding DINO, OWLv2, dan Florence-2 dipakai zero-shot tanpa fine-tuning; YOLO11m dilatih di split train.
Ambang dipilih di val sebelum test dijalankan. Angka di bawah sudah dijalankan ulang oleh Raffa dan hasilnya sama
([rincian](docs/report/dataset-dan-evaluasi.md)). YOLO11m yang di-fine-tune pada split train memberi
hasil lebih baik dan menjadi backend aplikasi bila bobotnya ada ([rincian](docs/hasil_peningkatan.md)).

| Model | Ambang (val) | Acc@0.5 test [95% CI] | mIoU | AnyHit@0.5 | RejAcc |
|---|---|---|---|---|---|
| YOLO11m yolo-v3 (data latih diperluas) + aturan posisi/ukuran, kalimat Inggris | 0,03 | 36,9% [30,6–43,4] | 35,1 | 42,4% | 0,0 |
| YOLO11m yolo-v2 (408 citra latih) + aturan posisi/ukuran, kalimat Inggris | 0,07 | 26,7% [20,3–33,5] | 27,4 | 39,2% | 0,0 |
| YOLO11m yolo-v2, kotak kelas yang disebut saja, kalimat Inggris | tidak berlaku | 21,7% [15,7–27,5] | 23,2 | 59,9% | 0,0 |
| Grounding DINO + aturan posisi, kalimat Inggris | 0,20 | 15,2% [10,2–20,6] | 16,9 | 20,3% | 0,0 |
| Grounding DINO + aturan posisi, kalimat Indonesia | 0,20 | 15,2% [10,2–20,6] | 16,9 | 20,3% | 0,0 |
| OWLv2 base, kalimat Inggris | 0,05 | 11,1% [6,6–16,0] | 13,5 | 30,4% | 0,0 |
| Florence-2-large, kalimat Inggris | tidak berlaku | 8,3% [4,8–12,1] | 12,4 | 10,1% | 0,0 |

Acc@0.5 menghitung kotak teratas, sedangkan AnyHit menghitung ada tidaknya satu kotak yang
benar di antara semua kotak. *RejAcc* adalah akurasi menolak kalimat yang objeknya tidak ada.
Grounding DINO diberi nama kelas saja ("pothole."), lalu kata posisi dan ukuran di kalimat
dipakai untuk memilih kotak. Cara ini dipilih di val dan menaikkan Acc@0.5 test dari 11,5%
(kalimat utuh) ke 15,2%.

Yang terlihat dari hasil Grounding DINO:

- **Kalimat posisi terbantu aturan**: "paling kiri/kanan" naik dari 2,4% ke 14,6%, dan "di sisi
  kiri/kanan gambar" dari 10,7% ke 28,6%.
- **Kalimat Indonesia kini setara kalimat Inggris**, karena terjemahan menghasilkan nama kelas
  dan relasi yang sama.
- **Lubang dan kerusakan kecil masih sulit** (Acc@0.5 sekitar 3–4%). Kotak yang benar sering
  tidak ada di antara kandidat model, jadi aturan pemilihan tidak bisa membantu.
- **Model tidak bisa menolak** kalimat yang objeknya tidak ada atau kalimat yang tidak relevan
  dengan jalan.

Waktu inferensi satu pencarian (hanya `predict()`):

| Perangkat | Rata-rata | Median | Catatan |
|---|---|---|---|
| GPU NVIDIA RTX 3050 Laptop | 572 ms | 582 ms | 48 pengukuran, setelah pemanasan |
| CPU i7-13700H (14 thread) | 5,20 s | 5,13 s | 15 pengukuran; muat model sekitar 18 s |
| CPU i7-13700H, YOLO11m hibrida | 1,60 s | 1,57 s | 15 pengukuran; pencarian pertama sekitar 10 s |

Analisis lengkap, termasuk contoh sukses dan gagal, ada di
[docs/model-notes.md](docs/model-notes.md).

## Mereproduksi prediksi

Prediksi satu split dibuat dengan `scripts/run_predictions.py`. Format keluarannya
(`query_id`, `boxes`, `scores`, `latency_ms`) dibaca oleh skrip evaluasi:

```bash
python scripts/run_predictions.py --queries work/queries.json --split val  --out preds/gdino_val.json
python scripts/run_predictions.py --queries work/queries.json --split test --out preds/gdino_test.json
python scripts/run_predictions.py --queries work/queries.json --split test --lang idn --out preds/gdino-idn_test.json
```

Setiap run menulis `<out>.meta.json` berisi model, perangkat, ambang, dan ringkasan latensi
supaya angka di laporan bisa ditelusuri. Fungsi metrik ada di `src/evaluate.py`. Berkas
anotasi ada di `data/annotations/` dan skrip evaluasi lengkap di `dataset_eval/`.

## Status implementasi

| Komponen | Status |
|---|---|
| Landing page | Selesai, responsif dari HP sampai monitor besar |
| Halaman analisis (upload, query, ambang, viewer, panel analisis) | Selesai |
| Validasi gambar dan query, pesan error untuk pengguna | Selesai dan teruji |
| Tombol contoh demo (foto + kalimat) dari `examples/` | Selesai: contoh berhasil dan contoh batasan |
| Terjemahan istilah kerusakan Indonesia → Inggris | Istilah kerusakan dan frasa posisi/ukuran dari kalimat dataset; kalimat bebas bisa hanya diterjemahkan sebagian |
| Antarmuka `predict()` dengan Grounding DINO | Selesai, jalan di GPU maupun CPU |
| Model pembanding Florence-2 dan OWLv2 | Selesai (`src/florence2.py`, `src/owlv2.py`) |
| Fungsi metrik (IoU, Acc@IoU, mean IoU) | Selesai dan teruji |
| Prediksi split val dan test | Selesai (`scripts/run_predictions.py`) |
| Angka evaluasi resmi untuk laporan | Selesai ([docs/report/dataset-dan-evaluasi.md](docs/report/dataset-dan-evaluasi.md)) |
| Dataset dan anotasi | 583 citra (283 RDD2022 India, 300 RDDC2024-ID), split 408/87/88; anotasi di `data/annotations/` |
| Hosting online (Hugging Face Spaces) | Tidak dipakai; demo dijalankan lokal, lihat [keputusan 002](docs/decisions.md) |
| Laporan teknis | Dikumpulkan terpisah sebagai PDF; bahan per bagian ada di [docs/report/](docs/report/) |

## Peta ke rubrik penilaian

| Kriteria | Di mana melihatnya |
|---|---|
| Ide dan definisi masalah | [Masalah dan tujuan](#masalah-dan-tujuan): pengguna, skenario, dan kenapa grounding, bukan detektor kelas tetap. Halaman **Info aplikasi** (`/info`) merangkumnya |
| Related work | [Referensi](#referensi), [docs/report/related-work.md](docs/report/related-work.md), dan [docs/papers/](docs/papers/) |
| Pendekatan teknis dan model | [Tech stack](#tech-stack), [docs/decisions.md](docs/decisions.md) (alasan tiap pilihan), [docs/model-notes.md](docs/model-notes.md), [docs/hasil_peningkatan.md](docs/hasil_peningkatan.md); kode di `src/predict.py`, `src/yolo_backend.py`, `src/prompts.py` |
| Dataset dan praproses | [data/README.md](data/README.md), [data/annotations/ANNOTATION_PROTOCOL.md](data/annotations/ANNOTATION_PROTOCOL.md), `dataset_eval/`, [docs/report/dataset-dan-evaluasi.md](docs/report/dataset-dan-evaluasi.md) |
| Aplikasi (integrasi dan penggunaan) | [Menjalankan aplikasi](#menjalankan-aplikasi) dan [Aplikasi pemantauan jalan](#aplikasi-pemantauan-jalan). Penanganan input yang salah diuji di `tests/` (188 tes) |
| Evaluasi dan analisis | [Hasil evaluasi](#hasil-evaluasi), `results/` (tabel, grafik, contoh berhasil dan gagal, analisis kegagalan) |
| Laporan dan dokumentasi | README ini, [docs/report/](docs/report/), [Mereproduksi prediksi](#mereproduksi-prediksi), [Lisensi dan atribusi](#lisensi-dan-atribusi), dan kontribusi per anggota di bagian [Tim](#tim) |

Laporan teknis dan slide presentasi dikumpulkan terpisah (PDF dan PPTX). Persyaratan lain: berkas
dependensi (`requirements*.txt`), lisensi kode (MIT), dan atribusi model serta dataset ada di
[Lisensi dan atribusi](#lisensi-dan-atribusi).

## Tim

| Anggota | Tanggung jawab | Modul utama |
|---|---|---|
| Raihan Wendra Baswara | Aplikasi web, utilitas bersama, README, deployment | `app.py`, `ui.py`, `assets/`, `src/utils.py` |
| Achmad Raffa Adhyaksa | Dataset, anotasi ground truth, skrip evaluasi dan metrik | `data/`, `src/evaluate.py` |
| Muhammad Lutfi Fitriansyah (103012400237) | Pemilihan model, inferensi, prompt, perbandingan model | `src/predict.py`, `src/prompts.py` |

Asisten dosen: Rifqi Azhad. Arahan kerja dan target per kriteria rubrik ada di
[PANDUAN.md](PANDUAN.md); aturan kolaborasi ada di [CONTRIBUTING.md](CONTRIBUTING.md).

## Referensi

- Xiao dkk. (2024) — [Towards Visual Grounding: A Survey](https://arxiv.org/abs/2412.20206)
- Liu dkk. (2024) — [Grounding DINO](https://mlanthology.org/eccv/2024/liu2024eccv-grounding)
- Xiao dkk. (2024) — [Florence-2](https://openaccess.thecvf.com/content/CVPR2024/papers/Xiao_Florence-2_Advancing_a_Unified_Representation_for_a_Variety_of_Vision_CVPR_2024_paper.pdf)
- Minderer dkk. (2023) — [Scaling Open-Vocabulary Object Detection (OWLv2)](https://arxiv.org/abs/2306.09683)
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
| [PyTorch](https://github.com/pytorch/pytorch) | BSD-3-Clause | Menjalankan model |
| [Hugging Face Transformers](https://github.com/huggingface/transformers) | Apache-2.0 | Memuat dan menjalankan model |
| [Grounding DINO tiny](https://huggingface.co/IDEA-Research/grounding-dino-tiny) (Liu dkk., 2024) | Apache-2.0 | Model grounding utama, dipakai apa adanya (zero-shot) |
| [Florence-2-large](https://huggingface.co/florence-community/Florence-2-large) (Xiao dkk., 2024) | MIT | Model pembanding |
| [OWLv2 base ensemble](https://huggingface.co/google/owlv2-base-patch16-ensemble) (Minderer dkk., 2023) | Apache-2.0 | Model pembanding |
| [RDD2022](https://doi.org/10.1002/gdj3.260) (Arya dkk., 2024) | Tidak tercantum di halaman resminya; dipakai untuk keperluan akademik nonkomersial dan disitasi | 300 citra India untuk evaluasi; gambar tidak ada di repositori |
| [RDDC2024-ID](https://github.com/endurancechallengeindonesia/RDDC2024-ID) | MIT | 300 citra Indonesia untuk evaluasi dan pelatihan detektor pembanding; gambar tidak ada di repositori |
| [Ultralytics YOLO](https://github.com/ultralytics/ultralytics) (YOLO11, bobot awal COCO) | AGPL-3.0 | Detektor terlatih untuk pembanding (`scripts/run_yolo_predictions.py`) dan backend aplikasi (`src/yolo_backend.py`). Bobot hasil latih (`best.pt`) juga kami lisensikan AGPL-3.0; kode proyek ini tetap MIT. Bobot tidak di-commit |
| [Plus Jakarta Sans](https://fonts.google.com/specimen/Plus+Jakarta+Sans) | OFL-1.1 | Font, dimuat dari Google Fonts |
| Foto contoh demo (`examples/rddc_*.jpg`) dari [RDDC2024-ID](https://github.com/endurancechallengeindonesia/RDDC2024-ID) | MIT | Foto contoh di repositori |
| Foto contoh demo (`examples/India_*.jpg`) dari [RDD2022](https://doi.org/10.1002/gdj3.260) (Arya dkk., 2024) | Sama dengan baris RDD2022 di atas | Foto contoh di repositori |
| Foto contoh demo (`examples/kebumen_rambu.jpg`): [Rambu Hati Hati Banyak Jalan Berlubang di Ambal Kebumen](https://commons.wikimedia.org/wiki/File:Rambu_Hati_Hati_Banyak_Jalan_Berlubang_Di_Ambal_Kebumen.jpg) oleh SATELIT BM9 | CC0 | Foto contoh di repositori (diperkecil) |
| Foto contoh demo (`examples/surabaya_retak.jpg`): [Foto Jalan Rusak di Suatu Daerah Kota Surabaya](https://commons.wikimedia.org/wiki/File:Foto_Jalan_Rusak_di_Suatu_Daerah_Kota_Surabaya.jpg) oleh MR Bang Jago | [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/) | Foto contoh di repositori (diperkecil) |
| Foto jalan (`assets/hero.jpg`) | Belum dicatat, dilengkapi tim | Latar landing page |
| Foto lubang (`assets/pothole.jpg`): [Schlagloch zwischen Friedrichsfeld und Grenzhof](https://commons.wikimedia.org/wiki/File:Schlagloch_zwischen_Friedrichsfeld_und_Grenzhof.JPG) oleh 4028mdk09 | CC BY-SA 3.0 | Bagian "Kenapa JalanTau" di landing page (diperkecil) |
| Foto jenis kerusakan (`assets/jenis-*.jpg`), potongan dari [RDDC2024-ID](https://github.com/endurancechallengeindonesia/RDDC2024-ID) | MIT | Bagian "Yang Bisa Dicari" di landing page |

Kotak kuning di bagian atas landing page adalah ilustrasi, dan kotak pada foto jenis kerusakan adalah anotasi dataset. Keduanya bukan hasil model.

Sumber dan lisensi dataset dicatat juga di [data/README.md](data/README.md).
