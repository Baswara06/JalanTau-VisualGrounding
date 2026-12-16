# Analisis kegagalan tambahan (split test, threshold 0.0)

Query dengan objek: 217, query absent: 6.

Definisi: *hampir seluruh gambar* = luas box top-1 >= 80% luas gambar; *sangat kecil* = < 0.2%; *melingkupi target* = box top-1 memuat penuh box target dan luasnya > 1,5x target (IoU rendah karena terlalu besar, bukan salah tempat).


## hybrid-fallback

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 7 (3.2%) | 0 (0.0%) | 18 (8.3%) | 31 (14.3%) | 5.5 |
| D00 | 48 | 2 (4.2%) | 0 (0.0%) | 0 (0.0%) | 7 (14.6%) | 6.0 |
| D10 | 22 | 0 (0.0%) | 0 (0.0%) | 5 (22.7%) | 2 (9.1%) | 1.5 |
| D20 | 65 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 10 (15.4%) | 11.5 |
| D40 | 82 | 5 (6.1%) | 0 (0.0%) | 13 (15.9%) | 12 (14.6%) | 1.2 |

Query absent yang tetap dijawab dengan box (false alarm): 6 dari 6.

## yolo-v2

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 7 (3.2%) | 0 (0.0%) | 17 (7.8%) | 28 (12.9%) | 5.8 |
| D00 | 48 | 2 (4.2%) | 0 (0.0%) | 0 (0.0%) | 7 (14.6%) | 6.1 |
| D10 | 22 | 0 (0.0%) | 0 (0.0%) | 3 (13.6%) | 2 (9.1%) | 1.5 |
| D20 | 65 | 0 (0.0%) | 0 (0.0%) | 0 (0.0%) | 9 (13.8%) | 15.8 |
| D40 | 82 | 5 (6.1%) | 0 (0.0%) | 14 (17.1%) | 10 (12.2%) | 1.3 |

Query absent yang tetap dijawab dengan box (false alarm): 6 dari 6.

## hybrid-t0.1

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 66 (30.4%) | 0 (0.0%) | 9 (4.1%) | 23 (10.6%) | 8.4 |
| D00 | 48 | 16 (33.3%) | 0 (0.0%) | 0 (0.0%) | 5 (10.4%) | 8.9 |
| D10 | 22 | 5 (22.7%) | 0 (0.0%) | 1 (4.5%) | 1 (4.5%) | 1.5 |
| D20 | 65 | 12 (18.5%) | 0 (0.0%) | 0 (0.0%) | 8 (12.3%) | 14.4 |
| D40 | 82 | 33 (40.2%) | 0 (0.0%) | 8 (9.8%) | 9 (11.0%) | 1.2 |

Query absent yang tetap dijawab dengan box (false alarm): 2 dari 6.

## gdino-v2

| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |
|---|---|---|---|---|---|---|
| semua | 217 | 0 (0.0%) | 16 (7.4%) | 10 (4.6%) | 47 (21.7%) | 12.0 |
| D00 | 48 | 0 (0.0%) | 3 (6.2%) | 2 (4.2%) | 13 (27.1%) | 12.0 |
| D10 | 22 | 0 (0.0%) | 1 (4.5%) | 1 (4.5%) | 7 (31.8%) | 20.7 |
| D20 | 65 | 0 (0.0%) | 9 (13.8%) | 1 (1.5%) | 7 (10.8%) | 11.9 |
| D40 | 82 | 0 (0.0%) | 3 (3.7%) | 6 (7.3%) | 20 (24.4%) | 12.0 |

Query absent yang tetap dijawab dengan box (false alarm): 6 dari 6.

Catatan: persentase dihitung dari query yang punya objek. Angka ini hanya dilaporkan di laporan kalau berasal dari file prediksi resmi dan threshold hasil tuning di val.
