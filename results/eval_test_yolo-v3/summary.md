# Hasil Evaluasi — split `test` (223 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| yolo-v3 | 0.0 | 56.7 | 36.9 [30.6–43.4] | 11.5 | 35.1 | 42.4 | 23.1 | 2.3 | 0.0 | 48 |
| yolo-v2 | 0.0 | 47.5 | 26.7 [20.3–33.5] | 4.1 | 27.4 | 39.2 | 14.3 | 3.2 | 0.0 | 893 |
| gdino-v2 | 0.0 | 23.0 | 15.2 [10.2–20.6] | 8.3 | 16.9 | 20.3 | 12.9 | 0.0 | 0.0 | 456 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| yolo-v3 | 5 | 12 | 64 | 56 |
| yolo-v2 | 7 | 16 | 67 | 69 |
| gdino-v2 | 0 | 23 | 38 | 123 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | yolo-v3 | yolo-v2 | gdino-v2 |
|---|---|---|---|
| abs_position | 53.6 (n=28) | 39.3 (n=28) | 28.6 (n=28) |
| absent | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) |
| class | 50.0 (n=66) | 21.2 (n=66) | 24.2 (n=66) |
| distance | 20.0 (n=45) | 20.0 (n=45) | 4.4 (n=45) |
| rel_position | 26.8 (n=41) | 36.6 (n=41) | 14.6 (n=41) |
| size | 32.4 (n=37) | 24.3 (n=37) | 2.7 (n=37) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | yolo-v3 | yolo-v2 | gdino-v2 |
|---|---|---|---|
| D00 | 41.7 (n=48) | 22.9 (n=48) | 20.8 (n=48) |
| D10 | 40.9 (n=22) | 18.2 (n=22) | 22.7 (n=22) |
| D20 | 47.7 (n=65) | 36.9 (n=65) | 23.1 (n=65) |
| D40 | 24.4 (n=82) | 23.2 (n=82) | 3.7 (n=82) |

## Acc@0.5 per ukuran box target

| ukuran box target | yolo-v3 | yolo-v2 | gdino-v2 |
|---|---|---|---|
| large (>5%) | 52.3 (n=86) | 39.5 (n=86) | 32.6 (n=86) |
| medium (1-5%) | 31.2 (n=64) | 14.1 (n=64) | 4.7 (n=64) |
| small (<1%) | 22.4 (n=67) | 22.4 (n=67) | 3.0 (n=67) |

## Acc@0.5 per sumber/negara

| sumber/negara | yolo-v3 | yolo-v2 | gdino-v2 |
|---|---|---|---|
| india | 36.5 (n=104) | 22.1 (n=104) | 9.6 (n=104) |
| indonesia | 37.2 (n=113) | 31.0 (n=113) | 20.4 (n=113) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | yolo-v3 | yolo-v2 | gdino-v2 |
|---|---|---|---|
| template | 36.9 (n=217) | 26.7 (n=217) | 15.2 (n=217) |
