# Catatan keputusan teknis

Keputusan yang memengaruhi lebih dari satu anggota tim atau sulit diubah dicatat di sini,
yang terbaru di bawah. Format tiap entri:

```
## NNN. Judul singkat
Tanggal · Status (diusulkan / disepakati / diganti oleh NNN)

Konteks: masalah atau pilihan yang dihadapi.
Keputusan: apa yang dipilih.
Alasan: kenapa, termasuk alternatif yang ditolak.
```

---

## 001. Gradio dalam satu aplikasi Python
2026-12-07 · diusulkan

Konteks: aplikasi perlu menerima foto dan deskripsi, lalu menampilkan kotak dan skor.
Model grounding berjalan di Python. Bobot penilaian aplikasi 15%, sedangkan model,
dataset, dan evaluasi 50%.

Keputusan: antarmuka memakai Gradio dan memanggil `predict()` langsung, tanpa server
API terpisah.

Alasan: satu bahasa dan satu proses menghilangkan masalah integrasi antar-service
(CORS, timeout, serialisasi). Laravel + FastAPI ditolak karena menambah dua stack tanpa
menambah nilai pada rubrik. Vercel ditolak karena tidak mampu menjalankan model sebesar
ini.

## 002. Demo dijalankan lokal, bukan di Hugging Face Spaces
2026-12-14 · diubah (sebelumnya: deployment ke Hugging Face Spaces, 2026-12-07)

Konteks: demo live harus bisa berjalan lancar saat presentasi. Keputusan awal memilih
Hugging Face Spaces dengan asumsi CPU gratis. Saat dicoba, Hugging Face meminta langganan
PRO untuk Space bertipe Gradio atau Docker, hanya Space statis yang gratis. Rubrik tugas
besar juga tidak mewajibkan hosting online: aplikasi harus bisa dijalankan, menerima input
pengguna, menampilkan hasil, dan punya penanganan error (bagian 4.4), dan presentasi
disertai live demo.

Keputusan: demo dijalankan dari laptop dengan `python app.py`, dengan video rekaman
demo sebagai cadangan. `Dockerfile` untuk Space sempat disiapkan dan tidak dipakai.

Alasan: memenuhi rubrik tanpa biaya dan tanpa bergantung pada layanan luar saat
presentasi. Konsekuensinya, inferensi berjalan di CPU laptop sehingga lebih lambat, dan
pencarian pertama memuat model dulu. Aplikasi perlu dijalankan dan dipanaskan dengan satu
pencarian sebelum presentasi. Kalau nanti ada tautan publik (misalnya lewat tunnel), itu
bonus dan bukan syarat.

## 003. Satu antarmuka predict() untuk aplikasi dan evaluasi
2026-12-07 · diusulkan

Konteks: angka di laporan harus mencerminkan perilaku aplikasi saat demo.

Keputusan: `src/predict.py` menyediakan `predict(image, query, score_threshold)` yang
memvalidasi input dan menyiapkan query sendiri. `app.py` dan `src/evaluate.py` sama-sama
memanggilnya. Kontrak lengkapnya ada di CONTRIBUTING.md.

Alasan: preprocessing yang sama untuk semua pemanggil. Selama model belum ada,
`predict()` memunculkan `InferenceNotAvailableError` alih-alih mengembalikan deteksi
palsu.

## 004. Query bahasa Indonesia diterjemahkan per istilah
2026-12-07 · diusulkan

Konteks: pengguna menulis dalam bahasa Indonesia, sedangkan model grounding dilatih
dengan teks berbahasa Inggris.

Keputusan: `src/prompts.py` menormalisasi query lalu mengganti istilah kerusakan yang
dikenal (misalnya "lubang" → "pothole") dengan padanan bahasa Inggris. Kata lain
dibiarkan.

Alasan: mudah diuji dan tidak butuh dependensi atau layanan terjemahan. Daftar istilah
dan pengaruhnya terhadap akurasi diuji Lutfi saat perbandingan model. Kalau hasilnya
buruk untuk query yang lebih panjang, opsi lain (misalnya model terjemahan) dicatat
sebagai keputusan baru.

## 005. Tanpa file .env
2026-12-07 · disepakati

Konteks: struktur awal menyarankan `.env.example`.

Keputusan: belum ada variabel lingkungan. Konfigurasi berupa konstanta di modul
pemiliknya (misalnya `DEFAULT_SCORE_THRESHOLD` di `src/predict.py`).

Alasan: belum ada rahasia atau nilai yang berbeda per lingkungan. Port dan host Gradio
sudah bisa diatur lewat variabel bawaan Gradio (`GRADIO_SERVER_PORT`,
`GRADIO_SERVER_NAME`). `.env.example` ditambahkan saat benar-benar dibutuhkan, misalnya
token Hugging Face untuk model yang aksesnya dibatasi.

## 006. Grounding DINO tetap model aplikasi, ambang 0,30
2026-12-15 · diusulkan

Konteks: tiga model sudah dijalankan pada data yang sama, dan ambang aplikasi harus sama dengan
ambang di laporan.

Keputusan: model aplikasi tetap `IDEA-Research/grounding-dino-tiny` dengan
`DEFAULT_SCORE_THRESHOLD = 0.3`.

Alasan: di val (kalimat Inggris) Grounding DINO punya Overall tertinggi (12,4; Florence-2 10,6;
OWLv2 10,1). Florence-2 tidak memberi skor, sehingga tidak bisa diberi ambang. τ = 0,30 adalah
nilai terbesar yang tidak menurunkan Acc@0.5 val pada kalimat Inggris maupun Indonesia, dan
membuat aplikasi menampilkan median 1 box, bukan puluhan. Rincian: docs/model-notes.md.
