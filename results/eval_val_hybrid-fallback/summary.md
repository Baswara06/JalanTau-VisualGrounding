# Hasil Evaluasi — split `val` (218 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| hybrid-fallback | 0.0 | 45.9 | 30.6 [23.4–37.9] | 7.7 | 27.9 | 39.2 | 14.5 | 1.0 | 33.3 | 830 |
| yolo-v2 | 0.0 | 41.1 | 26.8 [20.3–33.2] | 7.2 | 25.7 | 56.5 | 8.6 | 1.0 | 33.3 | 34 |
| hybrid-t0.1 | 0.0 | 32.5 | 24.9 [18.0–32.2] | 6.2 | 21.1 | 27.3 | 33.8 | 30.1 | 88.9 | 34 |
| gdino-v2 | 0.0 | 23.9 | 17.2 [12.0–22.8] | 9.1 | 18.6 | 20.1 | 12.1 | 0.0 | 0.0 | 416 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| hybrid-fallback | 2 | 22 | 40 | 81 |
| yolo-v2 | 2 | 30 | 44 | 77 |
| hybrid-t0.1 | 63 | 15 | 26 | 53 |
| gdino-v2 | 0 | 25 | 37 | 111 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 |
|---|---|---|---|---|
| abs_position | 27.6 (n=29) | 24.1 (n=29) | 20.7 (n=29) | 24.1 (n=29) |
| absent | RejAcc 33.3 (n=9) | RejAcc 33.3 (n=9) | RejAcc 88.9 (n=9) | RejAcc 0.0 (n=9) |
| class | 46.5 (n=71) | 46.5 (n=71) | 42.3 (n=71) | 25.4 (n=71) |
| distance | 15.2 (n=33) | 9.1 (n=33) | 12.1 (n=33) | 12.1 (n=33) |
| rel_position | 21.1 (n=38) | 13.2 (n=38) | 13.2 (n=38) | 10.5 (n=38) |
| size | 26.3 (n=38) | 21.1 (n=38) | 18.4 (n=38) | 7.9 (n=38) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 |
|---|---|---|---|---|
| D00 | 34.5 (n=58) | 27.6 (n=58) | 24.1 (n=58) | 34.5 (n=58) |
| D10 | 31.6 (n=19) | 26.3 (n=19) | 31.6 (n=19) | 10.5 (n=19) |
| D20 | 40.0 (n=55) | 36.4 (n=55) | 34.5 (n=55) | 9.1 (n=55) |
| D40 | 20.8 (n=77) | 19.5 (n=77) | 16.9 (n=77) | 11.7 (n=77) |

## Acc@0.5 per ukuran box target

| ukuran box target | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 |
|---|---|---|---|---|
| large (>5%) | 47.4 (n=78) | 42.3 (n=78) | 41.0 (n=78) | 34.6 (n=78) |
| medium (1-5%) | 17.7 (n=62) | 16.1 (n=62) | 9.7 (n=62) | 8.1 (n=62) |
| small (<1%) | 23.2 (n=69) | 18.8 (n=69) | 20.3 (n=69) | 5.8 (n=69) |

## Acc@0.5 per sumber/negara

| sumber/negara | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 |
|---|---|---|---|---|
| india | 35.9 (n=103) | 33.0 (n=103) | 29.1 (n=103) | 10.7 (n=103) |
| indonesia | 25.5 (n=106) | 20.8 (n=106) | 20.8 (n=106) | 23.6 (n=106) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 |
|---|---|---|---|---|
| template | 30.6 (n=209) | 26.8 (n=209) | 24.9 (n=209) | 17.2 (n=209) |
