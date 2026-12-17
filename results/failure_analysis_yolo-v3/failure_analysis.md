# Analisis kegagalan tambahan (split test, threshold 0.0)

Query dengan objek: 217, query absent: 6.

Definisi: *hampir seluruh gambar* = luas box top-1 >= 80% luas gambar; *sangat kecil* = < 0.2%; *melingkupi target* = box top-1 memuat penuh box target dan luasnya > 1,5x target (IoU rendah karena terlalu besar, bukan salah tempat).


## yolo-v3

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 5 (2.3%) | 2 (0.9%) | 23 (10.6%) | 27 (12.4%) | 3.5 |
| D00 | 48 | 0 (0.0%) | 0 (0.0%) | 2 (4.2%) | 9 (18.8%) | 6.8 |
| D10 | 22 | 1 (4.5%) | 0 (0.0%) | 6 (27.3%) | 1 (4.5%) | 1.2 |
| D20 | 65 | 1 (1.5%) | 2 (3.1%) | 0 (0.0%) | 7 (10.8%) | 11.7 |
| D40 | 82 | 3 (3.7%) | 0 (0.0%) | 15 (18.3%) | 10 (12.2%) | 0.7 |

Query absent yang tetap dijawab dengan box (false alarm): 6 dari 6.

## yolo-v2

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 7 (3.2%) | 0 (0.0%) | 18 (8.3%) | 31 (14.3%) | 5.5 |
| D00 | 48 | 2 (4.2%) | 0 (0.0%) | 0 (0.0%) | 7 (14.6%) | 6.0 |
| D10 | 22 | 0 (0.0%) | 0 (0.0%) | 5 (22.7%) | 2 (9.1%) | 1.5 |
| D20 | 65 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 10 (15.4%) | 11.5 |
| D40 | 82 | 5 (6.1%) | 0 (0.0%) | 13 (15.9%) | 12 (14.6%) | 1.2 |

Query absent yang tetap dijawab dengan box (false alarm): 6 dari 6.

Catatan: persentase dihitung dari query yang punya objek. Angka ini hanya dilaporkan di laporan kalau berasal dari file prediksi resmi dan threshold hasil tuning di val.
