# Panduan proyek RoadGround

Dokumen ini adalah arahan kerja tim dari sekarang sampai pengumpulan akhir. Isinya:
apa yang harus dicapai untuk setiap kriteria rubrik, aturan yang tidak boleh dilanggar,
dan urutan kerja. Baca ini sebelum mulai mengerjakan bagian baru, dan perbarui kalau ada
keputusan yang mengubah arah proyek.

Detail teknis ada di [README.md](README.md), aturan kolaborasi di
[CONTRIBUTING.md](CONTRIBUTING.md), dan alasan keputusan di
[docs/decisions.md](docs/decisions.md).

## 1. Inti proyek

**RoadGround** mencari kerusakan jalan pada foto berdasarkan deskripsi bebas, misalnya
"lubang besar di lajur kiri". Track rubrik: **Visual Grounding**.

- **Pengguna:** petugas survei jalan (Dinas PU / Bina Marga) yang memeriksa banyak foto
  hasil survei atau dashcam.
- **Masalah:** detektor kerusakan jalan biasa hanya mengenali kelas tetap (*pothole*,
  *crack*), sehingga tidak bisa mencari kerusakan berdasarkan ukuran, posisi, atau
  jenis yang dijelaskan dengan kata-kata.
- **Kenapa grounding:** grounding menerima deskripsi bahasa alami dan menunjuk lokasinya,
  dan bisa dipakai dengan query berbahasa Indonesia.

Setiap fitur, eksperimen, dan bagian laporan harus mendukung cerita ini. Kalau sebuah
pekerjaan tidak membantu salah satu kriteria di bagian 3, tunda.

## 2. Aturan yang tidak boleh dilanggar

1. **Tidak ada hasil palsu.** Jangan menampilkan, menulis, atau melaporkan deteksi, skor,
   atau angka evaluasi yang tidak benar-benar dihasilkan oleh kode di repo ini. Kalau
   sesuatu belum jalan, tulis bahwa itu belum jalan.
2. **Orisinalitas.** Ide, alur aplikasi, dan tampilan adalah karya tim. Jangan menyalin
   proyek tim lain, tutorial, notebook Kaggle, atau aplikasi yang sudah ada. Inspirasi
   umum boleh, salinan tidak.
3. **Atribusi.** Setiap model, dataset, dan potongan kode dari luar dicatat lengkap dengan
   lisensinya: model di tabel atribusi README, dataset di `data/README.md`, kode adaptasi
   dengan komentar asal di atasnya. Hal yang sama ditulis di laporan.
4. **Test set tidak disentuh saat tuning.** Prompt dan ambang dituning di data validasi.
   Test set hanya dipakai untuk angka akhir di laporan.
5. **Jangan commit dataset atau bobot model.** Tulis cara mengunduhnya.
6. **Kontrak `predict()` tidak diubah sepihak.** Perubahan disepakati bertiga dan dicatat
   di `docs/decisions.md`.
7. **Semua anggota memahami seluruh pipeline.** Dosen boleh bertanya ke siapa pun saat
   demo, termasuk tentang bagian yang bukan tanggung jawabnya.

## 3. Rubrik dan target nilai maksimal

Setiap kriteria dinilai 1–4. Kolom "Bukti" menunjukkan di mana penilai harus bisa melihat
hasilnya.

### 3.1 Orisinalitas ide dan definisi masalah — 15% (pemilik: Raihan, semua)

Target skor 4: use case jelas dan bukan variasi tutorial, alasan kuat kenapa grounding,
pengguna dan skenario jelas.

- [ ] Tulis satu skenario konkret pengguna (siapa, kapan, foto dari mana, apa yang dicari).
- [ ] Tunjukkan perbedaan dengan detektor kelas tetap: contoh query yang **tidak bisa**
      dijawab oleh label kelas, misalnya "lubang paling besar" atau "retak di dekat marka".
- [ ] Bandingkan dengan solusi yang sudah ada dari related work: apa yang baru di
      RoadGround (query bahasa alami, bahasa Indonesia, domain jalan).

Bukti: bagian Introduction laporan, slide pembuka presentasi.

### 3.2 Related work — 5% (pemilik: masing-masing 1 paper, Raihan merangkum)

Target skor 4: minimal 3 paper relevan yang dibandingkan, dan posisi proyek terhadapnya
jelas.

- [ ] Raffa: 1 paper dataset kerusakan jalan (misalnya RDD2022).
- [ ] Lutfi: 1 paper model grounding (misalnya Grounding DINO).
- [ ] Raihan: 1 paper aplikasi deteksi kerusakan jalan.
- [ ] Buat tabel perbandingan: tugas, input, output, kelebihan, kekurangan, dan bedanya
      dengan RoadGround. Tabel lebih mudah dinilai daripada paragraf panjang.

Bukti: bagian Related Work laporan, daftar referensi README.

### 3.3 Pendekatan teknis dan implementasi model — 25% (pemilik: Lutfi)

Target skor 4: pipeline masuk akal dan beralasan, model dikonfigurasi untuk domain jalan,
input/output, ambang, dan edge case ditangani dengan benar.

- [ ] Bandingkan 2–3 model (kandidat: Grounding DINO, OWLv2, Florence-2) di data yang
      sama, lalu catat alasan memilih model akhir di `docs/decisions.md`.
- [ ] Desain prompt: uji query Indonesia mentah vs hasil terjemahan `src/prompts.py`,
      serta beberapa gaya query (singkat, deskriptif, dengan posisi).
- [ ] Tuning ambang di data validasi, simpan nilai akhirnya sebagai konstanta di
      `src/predict.py`, dan dokumentasikan kenapa nilai itu dipilih.
- [ ] Edge case yang wajib ditangani dan diuji: tidak ada kerusakan, banyak kerusakan,
      query yang tidak relevan dengan jalan, gambar sangat besar atau sangat kecil, gambar
      malam atau buram.
- [ ] `predict()` mengembalikan kotak dalam koordinat gambar input. Kalau model mengubah
      ukuran gambar, kotak dikonversi balik.

Bukti: `src/predict.py`, `src/prompts.py`, notebook perbandingan, bagian Method laporan.

### 3.4 Dataset dan preprocessing — 10% (pemilik: Raffa)

Target skor 4: sumber dataset jelas dan beralasan, data dibersihkan, anotasi mengikuti
protokol yang terdokumentasi dan konsisten.

- [ ] Pilih sumber dataset dan catat lisensinya di `data/README.md`.
- [ ] Tulis `docs/annotation-protocol.md`: cara menulis query, cara menggambar kotak,
      kasus ambigu, dan contoh benar/salah.
- [ ] Setiap sampel: satu gambar, satu query, satu kotak ground truth
      (`x_min, y_min, x_max, y_max`).
- [ ] Variasikan query: jenis kerusakan, ukuran, posisi, dan bahasa (Indonesia/Inggris).
- [ ] Cek konsistensi: sebagian sampel dianotasi oleh dua orang, lalu hitung IoU antar
      anotator dan laporkan.
- [ ] Bagi data menjadi validasi dan test **sebelum** tuning dimulai. Catat jumlah sampel
      per pembagian dan per jenis kerusakan.
- [ ] Laporkan masalah data (ketidakseimbangan kelas, gambar buram) dan cara
      menanganinya.

Bukti: `data/README.md`, `data/annotations/`, `docs/annotation-protocol.md`, bagian Dataset
laporan.

### 3.5 Aplikasi (integrasi, UI/UX, kegunaan) — 15% (pemilik: Raihan)

Target skor 4: aplikasi berfungsi penuh dan rapi, UI intuitif, inferensi mendekati
real-time, error handling kuat.

- [ ] Hubungkan `predict()` asli dan pastikan alur upload → query → hasil berjalan.
- [ ] Ukur waktu inferensi per gambar (CPU lokal; angka GPU dari file prediksi evaluasi),
      lalu tampilkan di UI dan laporkan.
- [ ] Error handling: file bukan gambar, query kosong, gambar terlalu besar atau kecil,
      model gagal dimuat. Semua harus muncul sebagai pesan yang jelas, bukan "Error".
- [ ] Galeri contoh dari `examples/` agar demo tetap bisa berjalan tanpa upload.
- [ ] Pastikan aplikasi berjalan lokal dengan `python app.py` dan petunjuknya lengkap di
      README (keputusan 002: tidak memakai Hugging Face Spaces).
- [ ] Ambil screenshot kasus normal dan kasus error untuk laporan.

Bukti: `app.py`, README, bagian Application/System laporan.

### 3.6 Evaluasi dan analisis — 15% (pemilik: Raffa untuk metrik, Lutfi menjalankan model)

Target skor 4: metrik yang tepat dengan metodologi jelas, serta analisis kasus sukses dan
gagal yang mendalam, bukan sekadar deskriptif.

- [ ] Metrik utama: Acc@0.5 IoU dan mean IoU (`src/evaluate.py`). Tambahkan precision/recall
      kalau satu query bisa punya beberapa kotak.
- [ ] Tabel perbandingan semua model dan konfigurasi prompt/ambang di test set yang sama.
- [ ] Rincian per kelompok: jenis kerusakan, query Indonesia vs Inggris, ukuran objek.
- [ ] Analisis sensitivitas ambang (grafik akurasi terhadap ambang).
- [ ] Minimal 3 contoh sukses dan 3 contoh gagal, masing-masing dengan **penjelasan
      penyebab** (objek kecil, query ambigu, bayangan, dan lain-lain).
- [ ] Laporkan waktu inferensi.
- [ ] Semua angka di laporan harus bisa dihasilkan ulang dengan satu perintah dari repo.

Bukti: `src/evaluate.py`, tabel dan grafik di bagian Experiments/Results dan Discussion.

### 3.7 Laporan dan dokumentasi — 10% (pemilik: Raihan menggabungkan, semua menulis)

Target skor 4: laporan rapi sesuai format, instruksi bisa direproduksi, kode terdokumentasi
dan terorganisir.

Laporan 4–8 halaman dengan bagian berikut:

| Bagian | Penulis |
|---|---|
| Introduction (masalah, pengguna) | Raihan |
| Background | Lutfi |
| Related Work | semua, dirangkum Raihan |
| Method | Lutfi |
| Dataset | Raffa |
| Experiments / Results | Raffa |
| Discussion | Raffa |
| Application / System | Raihan |
| Conclusion | Raihan |
| Kontribusi individu | masing-masing |

- [ ] README selalu sesuai dengan kondisi kode, termasuk tabel status implementasi.
- [ ] Orang baru bisa menjalankan aplikasi dan evaluasi hanya dengan mengikuti README.
- [ ] Setiap anggota menulis *individual contribution statement*.

### 3.8 Presentasi dan demo live — 5% (pemilik: semua, demo oleh Raihan)

Target skor 4: presentasi percaya diri dengan tempo yang pas, demo lancar, dan jawaban
Q&A menunjukkan pemahaman teknis.

- [ ] Presentasi 8 menit: Raihan (masalah dan demo), Lutfi (metode), Raffa (data dan
      hasil).
- [ ] Jalankan aplikasi lokal 10 menit sebelum presentasi dan lakukan satu pencarian
      supaya model sudah termuat.
- [ ] Siapkan cadangan: aplikasi lokal yang sudah berjalan dan video rekaman demo.
- [ ] Latihan Q&A: kenapa grounding dan bukan YOLO, kenapa model ini, bagaimana ambang
      dipilih, kenapa model gagal di kasus tertentu, apa batasan sistem.

## 4. Jadwal dan milestone

Tanggal di bawah dihitung dari Minggu 1 = 26 Oktober 2026. Cocokkan dengan jadwal resmi
mata kuliah.

| Minggu | Perkiraan tanggal | Milestone | Bobot | Target tim |
|---|---|---|---|---|
| 7 | 7–13 Des | Progress Check 1 | 5% | Protokol anotasi final, satu model baseline berjalan end-to-end di 5–10 gambar |
| 8–9 | 14–27 Des | — | — | Anotasi berjalan, perbandingan model dan prompt, UI tersambung ke `predict()` |
| 10–11 | 28 Des–10 Jan | — | — | Model dipilih, evaluasi di test set berjalan |
| 12 | 11–17 Jan | Progress Check 2 | 20% | Pipeline dan UI berfungsi, aplikasi lokal stabil |
| 13 | 18–24 Jan | — | — | Evaluasi lengkap, analisis sukses/gagal, aplikasi dirapikan |
| 14 | 25–31 Jan | Pengumpulan | 60% | Laporan PDF dan tautan repo dikumpulkan lewat LMS |
| 15 | 1–7 Feb | Presentasi dan demo | 15% | Presentasi 8 menit + Q&A 5 menit |

## 5. Cara kerja

- Kerjakan di branch sendiri dan buka pull request ke `main`. Aturan branch dan commit ada
  di CONTRIBUTING.md.
- Sebelum PR: `pytest`, `ruff check .`, dan `ruff format .` harus lolos.
- Kode baru yang berisi logika (bukan UI murni) disertai tes yang menguji perilakunya.
- Keputusan yang memengaruhi anggota lain dicatat di `docs/decisions.md`.
- Perbarui tabel status di README setiap kali sebuah komponen selesai.
- Catat progres mingguan di jurnal kerja.

## 6. Checklist pengumpulan akhir

- [ ] Aplikasi berjalan lokal dengan model asli.
- [ ] Semua error handling di 3.5 teruji.
- [ ] `pytest` dan `ruff` lolos di `main`.
- [ ] README: instruksi setup lengkap, status terbaru, tabel atribusi model
      dan dataset.
- [ ] `data/README.md` dan `docs/annotation-protocol.md` lengkap.
- [ ] Angka di laporan sama dengan output `src/evaluate.py`.
- [ ] Laporan 4–8 halaman dengan semua bagian di 3.7 dan kontribusi individu.
- [ ] Minimal 3 referensi dibandingkan di Related Work.
- [ ] Slide, video cadangan demo, dan latihan Q&A selesai.
