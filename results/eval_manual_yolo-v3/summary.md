# Hasil Evaluasi — split `test` (24 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| yolo-v3 | 0.0 | 29.2 | 25.0 [12.5–36.4] | 12.5 | 20.8 | 41.7 | 15.0 | 41.7 | - | 124 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| yolo-v3 | 10 | 3 | 2 | 3 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | yolo-v3 |
|---|---|
| manual | 25.0 (n=24) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | yolo-v3 |
|---|---|
| D00 | 50.0 (n=6) |
| D10 | 0.0 (n=2) |
| D20 | 0.0 (n=7) |
| D40 | 33.3 (n=9) |

## Acc@0.5 per ukuran box target

| ukuran box target | yolo-v3 |
|---|---|
| large (>5%) | 25.0 (n=12) |
| medium (1-5%) | 20.0 (n=5) |
| small (<1%) | 28.6 (n=7) |

## Acc@0.5 per sumber/negara

| sumber/negara | yolo-v3 |
|---|---|
| india | 16.7 (n=12) |
| indonesia | 33.3 (n=12) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | yolo-v3 |
|---|---|
| manual | 25.0 (n=24) |
