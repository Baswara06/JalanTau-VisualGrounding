# Protokol Anotasi & Konstruksi Dataset — Road Damage Visual Grounding

Kelompok HERMAN FAMILY · Visi Komputer (EAR) · penanggung jawab: Achmad Raffa Adhiyaksa

Dokumen ini adalah "aturan main" data. Rubrik kriteria 4 (Dataset Handling) minta
*"annotated with a documented, consistent protocol"*. Semua anggota yang ikut
menulis query manual wajib baca ini dulu.

## 1. Sumber data

| Item | Keputusan |
|---|---|
| Dataset utama | RDD2022 (Arya et al., 2022). Gambar jalan dari kamera kendaraan, 6 negara, 4 kelas utama |
| Kelas yang dipakai | D00 retak memanjang, D10 retak melintang, D20 retak kulit buaya, D40 lubang |
| Label lain (D43, D44, D50, Repair, dll.) | Dibuang: jumlahnya sedikit dan tidak konsisten antar negara |
| Dataset tambahan (opsional) | Dataset lubang format YOLO (mis. yang dipakai di Tugas 1) → label dipetakan ke D40 lewat `--label-map` |
| Lisensi | Cantumkan lisensi tiap dataset di README repo dan di report (Bab Dataset) |

## 2. Filter box

Box dibuang kalau:
1. sisi terpendeknya < 8 piksel, atau
2. luasnya < 0,05% dari luas gambar.

Alasannya, box sekecil itu hampir tidak terlihat dan tidak realistis untuk dirujuk dengan kalimat.
Jumlah yang dibuang tercatat otomatis di `annotations.json → dropped` dan tabel di `stats.md`.

## 3. Split

- Split dilakukan **per gambar**: semua query dari gambar yang sama masuk split yang sama, jadi tidak ada kebocoran.
- Proporsinya 70/15/15, distratifikasi menurut (negara, kelas dominan). `seed = 42`.
- **Val** dipakai untuk memilih threshold skor dan prompt. **Test** hanya disentuh sekali per konfigurasi final. Jangan tuning di test.
- Untuk eksperimen zero-shot, ambil subset `--max-images` (mis. 2000) supaya inference muat di Colab. Catat angkanya di report.

## 4. Query template (otomatis)

Aturan inti: **satu query merujuk tepat satu box.** Kalau sebuah kalimat bisa cocok ke lebih dari satu box, kalimat itu tidak dibuat.

| Tipe | Contoh | Syarat dibuat |
|---|---|---|
| class | "the pothole" | kelas itu cuma ada 1 di gambar |
| abs_position | "the pothole on the left side of the image" | ada >1 box sekelas; pusat box ada di sepertiga kiri/tengah/kanan yang tidak dipakai box sekelas lain; jarak ke garis batas ≥ 4% lebar gambar |
| rel_position | "the leftmost pothole" | ada >1 box sekelas; selisih posisi-x ke box berikutnya ≥ 8% lebar |
| distance | "the pothole closest to the camera" | ada >1 box sekelas; selisih y-bawah ≥ 6% tinggi (kamera dashcam: makin bawah = makin dekat) |
| size | "the largest pothole" | ada >1 box sekelas; rasio luas ke kandidat berikutnya ≥ 1,5× |
| absent | "the pothole" padahal tidak ada lubang | ±10% gambar; target = kosong; model seharusnya tidak menjawab box |

Setiap gambar dapat maksimal 3 query, dipilih supaya tipe dan box target-nya bervariasi.
Setiap query punya versi EN (input model) dan ID (tampilan aplikasi / uji bahasa Indonesia).

## 5. Query manual (test set)

Tujuannya mengukur performa pada kalimat natural, seperti yang akan diketik petugas di lapangan.

1. Jalankan `manual_queries.py sheet`. Hasilnya gambar test dengan nomor box, plus `manual_queries.csv`.
2. Tiap anggota mengisi **±20 baris** dan menulis namanya di kolom `annotator`.
3. Aturan menulis:
   - Kalimat harus **unik merujuk satu box**. Bayangkan orang lain membaca kalimatmu tanpa melihat nomor box: dia harus menunjuk box yang sama.
   - Pakai ciri yang **terlihat di gambar**: jenis kerusakan, posisi, ukuran, kedekatan dengan objek lain (marka, mobil, trotoar, genangan).
   - **Jangan** menyebut nomor box atau kode kelas (D40). **Jangan** menyalin kalimat template.
   - `query_en` wajib diisi. `query_idn` sangat disarankan (terjemahan bebas, bukan harfiah).
   - Kalau box tidak bisa dideskripsikan secara unik (mis. dua retak identik berdampingan), **kosongkan** barisnya dan tulis alasannya di kolom `catatan`.
   - Panjang kalimat 3–15 kata.
4. **Cek silang:** setiap anggota memeriksa 10 query milik anggota lain. Kalau rujukannya ambigu, tandai di `catatan` dan perbaiki. Catat jumlah query yang direvisi untuk report (bentuk sederhana dari *inter-annotator check*).
5. Jalankan `manual_queries.py import`. Script memvalidasi image_id/box_id dan memberi peringatan kalau ada kolom kosong.

## 6. Keterbatasan yang harus ditulis jujur di report

- Anotasi GT RDD2022 tidak selalu lengkap: ada kerusakan yang tidak diberi box. Query template "the pothole" bisa saja punya jawaban lain yang valid secara visual.
- Box retak memanjang biasanya tipis dan panjang, jadi IoU-nya sensitif terhadap sedikit pergeseran.
- RDD2022 tidak memuat data Indonesia, jadi ada *domain gap* dengan kondisi jalan lokal.
- Query template punya pola kalimat terbatas. Itulah alasan subset manual dibuat.
