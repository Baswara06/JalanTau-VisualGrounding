# Masalah Data dan Cara Menanganinya

Dihitung dari 583 citra dan 1.792 box yang dipakai (`work/annotations_split.json`). Angka dihasilkan
oleh script analisis di folder ini dan disimpan di `results/data_issues/data_issues.json`.

## 1. Ketidakseimbangan kelas

| Kelas | Box | Persen | Dari India | Dari Indonesia |
|---|---|---|---|---|
| D40 lubang | 731 | 40,8% | 415 | 316 |
| D00 retak memanjang | 475 | 26,5% | 182 | 293 |
| D20 retak kulit buaya | 415 | 23,2% | 207 | 208 |
| D10 retak melintang | 171 | 9,5% | 6 | 165 |

Dua hal yang perlu dicatat:

- D10 paling sedikit, dan hampir seluruhnya (165 dari 171) berasal dari data Indonesia. Akibatnya hasil
  D10 pada dasarnya hasil untuk citra Indonesia, dan angka per kelas untuk D10 kurang stabil
  (22 kalimat di test).
- Kalimat absent hanya 6 di test, sehingga RejAcc mudah berubah drastis hanya karena satu kalimat.

Penanganan: model dipakai zero-shot (tidak dilatih), jadi oversampling tidak relevan. Yang kami lakukan:
(1) split distratifikasi menurut sumber dan kelas dominan agar tiap split memuat semua kelas,
(2) skor dilaporkan per kelas dan per sumber, bukan hanya angka gabungan,
(3) rentang kepercayaan 95% dihitung dengan bootstrap per citra, dan
(4) hasil D10 serta RejAcc ditulis sebagai angka yang kurang stabil.

## 2. Citra buram atau berkabut

Ketajaman diukur dengan variansi Laplacian pada citra yang diperkecil ke sisi terpanjang 640 piksel
(makin kecil, makin buram atau rendah kontras). Median per sumber: India 199.0, Indonesia 492.5.
Ambang yang kami pakai untuk menandai citra bermasalah adalah persentil ke-10 gabungan (111.5), sehingga ada
59 citra yang ditandai: 42 India dan 17 Indonesia
(train 47, val 6, test 6).
Dua citra paling buram (img000277 dan img000188, India) berupa foto berkabut dengan kontras rendah
(lihat `results/data_issues/blur_contoh.jpg`).

Batasan pengukuran: variansi Laplacian membandingkan nilai antar-citra dengan baik hanya pada ujung bawah.
Nilai yang sangat tinggi pada beberapa citra Indonesia (misalnya img000382) berasal dari artefak kompresi
berbentuk kotak-kotak, bukan dari ketajaman. Karena itu perbandingan median antara India dan Indonesia
tidak kami tafsirkan sebagai "Indonesia lebih tajam".

Penanganan: citra yang ditandai **tidak dibuang**. Alasannya, kabut dan kamera berguncang adalah kondisi
nyata di lapangan, dan membuang citra setelah split serta prediksi model dibuat akan mengubah test set.
Citra test yang ditandai (6): img000076, img000108, img000195, img000258, img000270, img000396. Sisanya dicatat sebagai keterbatasan.

## 3. Box saling tumpang tindih

Sebanyak 143 dari 583 citra memiliki setidaknya satu pasang box yang tumpang tindih
lebih dari separuh luas box yang lebih kecil (84 dari 283 citra India,
59 dari 300 citra Indonesia). Pola ini ada pada kedua sumber, bukan
hanya Indonesia. Dampaknya, beberapa kalimat sulit dibuat unik (lihat 5 box yang kami lewati pada kalimat manual),
dan generator template hanya membuat kalimat bila box targetnya bisa dibedakan.

## 4. Objek kecil

Sebanyak 372 dari 1.792 box (20,8%) luasnya kurang dari 0,5% luas citra
(India 159 dari 810, Indonesia 213 dari 982).
Box sekecil ini sensitif: pergeseran beberapa piksel saja sudah menurunkan IoU di bawah 0,5. Karena itu kami
melaporkan Acc@0.25 dan Acc@0.5 berdampingan.

## 5. Yang belum dikerjakan

- Pemeriksaan kualitas anotasi box asli (dari RDD2022 dan RDDC2024-ID) tidak kami lakukan satu per satu.
  Box bukan hasil anotasi kami, jadi kami tidak menghitung IoU antar-anotator untuk box. Yang kami periksa
  silang adalah kalimat rujukan manual (lihat `scripts/crosscheck.py`).
