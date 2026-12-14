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

## 006. Prompt nama kelas, aturan posisi, dan ambang 0,20
2026-12-15 · diusulkan

Konteks: Grounding DINO tidak memahami kata posisi dan ukuran ("paling kiri", "terbesar").
Dengan kalimat utuh sebagai prompt, Acc@0.5 val 12,9%, sedangkan box yang benar sering ada di
antara kandidat. Ambang aplikasi juga harus sama dengan ambang di laporan.

Keputusan: `predict()` mengirim nama kelas kerusakan saja ke model ("pothole."), menggabungkan
box yang tumpang tindih (IoU ≥ 0,5), lalu memakai kata posisi/ukuran di kalimat untuk memilih
satu box (paling kiri/kanan, terbesar/terkecil, terdekat/terjauh, sisi kiri/kanan, tengah).
Kalimat tanpa nama kelas tetap dikirim utuh. `DEFAULT_SCORE_THRESHOLD = 0.2`. Model aplikasi
tetap `IDEA-Research/grounding-dino-tiny`. Signature dan tipe keluaran `predict()` tidak berubah.

Alasan: semua pilihan dibuat di split val. Acc@0.5 val naik dari 12,9% ke 17,2%; τ 0,20
memberi Overall val tertinggi di antara 0,15–0,40. Variasi prompt lain, OWLv2 sebagai sumber
kandidat, dan pembatasan luas box hanya mengubah 1–2 kalimat val, jadi tidak dipakai. Di val,
Grounding DINO juga lebih baik daripada Florence-2 (Overall 10,6%) dan OWLv2 (10,1%), dan
Florence-2 tidak memberi skor sehingga tidak bisa diberi ambang. Rincian:
docs/model-notes.md, bagian "Konfigurasi akhir".

## 007. Peringatan untuk deskripsi yang tidak menyebut kerusakan jalan
2026-12-15 · disepakati (Lutfi, Raihan)

Konteks: Grounding DINO selalu mengembalikan kotak, juga untuk deskripsi yang tidak berhubungan
dengan jalan ("pesawat terbang" menghasilkan kotak di tiang jalan). Skor kotak seperti ini bisa
lebih tinggi daripada skor kotak yang benar, jadi ambang tidak bisa menolaknya. Ini salah satu
edge case wajib di rubrik 3.3.

Keputusan: `mentions_road_damage(query)` di `src/prompts.py` memeriksa apakah deskripsi menyebut
kerusakan (lubang, retak, rusak, pothole, crack, dan sejenisnya). Kalau tidak, aplikasi tetap
menampilkan hasilnya dengan kartu peringatan. `predict()` tidak berubah.

Alasan: tidak memblokir pengguna dan tidak mengubah angka evaluasi. Tidak ada satu pun dari 2.962
kalimat dataset yang ditandai. Batasannya: pemeriksaan hanya pada teks, jadi kalimat aneh yang
memuat kata kunci tetap lolos, dan foto tanpa kerusakan tetap tidak ditolak.
