# Pernyataan kontribusi individu: Achmad Raffa Adhiyaksa

Saya bertanggung jawab atas bagian dataset dan evaluasi. Kontribusi saya:

- memilih sumber data (RDD2022 India dan RDDC2024-ID Indonesia, 600 citra sampel) dan menetapkan protokol anotasi:
  kelas yang dipakai, filter box, dan aturan bahwa satu kalimat harus merujuk tepat satu box
  (`data/annotations/ANNOTATION_PROTOCOL.md`);
- membuat pipeline dataset: konversi VOC/YOLO ke `annotations.json`, penggabungan dua sumber, pembagian
  train/val/test per citra (70/15/15, seed 42), dan pembuat kalimat template Inggris dan Indonesia
  (6 tipe: class, abs_position, rel_position, distance, size, absent), menghasilkan 583 citra, 1.792 box,
  dan 1.457 kalimat;
- menulis 24 kalimat bebas untuk test set dan menyiapkan paket cek silangnya;
- menulis skrip evaluasi (`evaluate.py`): Acc@0.25/0.5/0.75, mIoU, AnyHit, RejAcc, interval kepercayaan
  bootstrap per citra, pemilihan ambang di val, rincian per tipe kalimat, kelas, ukuran, dan sumber, serta
  analisis kegagalan, dan tiga baseline (acak, center prior, class oracle);
- menganalisis masalah data (ketidakseimbangan kelas, citra buram, box tumpang tindih, objek kecil);
- melatih detektor YOLO di split train sebagai pembanding dan menggabungkannya dengan aturan posisi
  (`docs/hasil_peningkatan.md`);
- memilih lima foto contoh posisi/ukuran untuk galeri demo dan memeriksa atribusinya;
- menjalankan evaluasi resmi dari file prediksi model dan menulis bagian Dataset dan Evaluasi di laporan
  (`docs/report/dataset-dan-evaluasi.md`).

Model dikerjakan Lutfi; aplikasi web dikerjakan Raihan.
