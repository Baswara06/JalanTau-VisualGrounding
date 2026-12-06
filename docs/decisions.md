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

## 002. Deployment ke Hugging Face Spaces
2026-12-07 · diusulkan

Konteks: demo live harus bisa diakses tanpa biaya.

Keputusan: aplikasi dideploy ke Hugging Face Spaces (CPU gratis).

Alasan: Spaces mendukung Gradio secara langsung dan memorinya cukup untuk model
grounding. Konsekuensinya, inferensi berjalan di CPU sehingga lebih lambat, dan Space
tidur setelah lama tidak dipakai. Space perlu dibuka sebelum presentasi.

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
