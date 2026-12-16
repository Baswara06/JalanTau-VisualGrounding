# Hasil Evaluasi — split `val` (218 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| yolo-v1 | 0.0 | 38.8 | 25.8 [19.3–32.3] | 7.2 | 23.9 | 53.1 | 8.7 | 4.3 | 22.2 | 38 |
| hybrid-yolo-v1-t0.1 | 0.0 | 31.1 | 23.4 [17.2–29.5] | 6.2 | 19.7 | 24.4 | 31.8 | 34.4 | 77.8 | 18 |
| hybrid-yolo-v1-t0.2 | 0.0 | 21.1 | 18.2 [12.3–23.9] | 4.8 | 13.5 | 18.7 | 40.2 | 57.4 | 88.9 | 18 |
| hybrid-yolo-v1-t0.3 | 0.0 | 12.4 | 12.0 [7.5–17.1] | 3.3 | 8.5 | 12.4 | 42.9 | 72.2 | 100.0 | 18 |
| hybrid-yolo-v1-t0.4 | 0.0 | 9.1 | 8.1 [4.5–12.2] | 1.4 | 5.6 | 8.6 | 54.5 | 84.7 | 100.0 | 18 |
| hybrid-yolo-v1-t0.5 | 0.0 | 3.8 | 3.3 [0.9–6.4] | 0.5 | 2.3 | 3.3 | 53.8 | 93.8 | 100.0 | 17 |
| gdino-v2 | 0.0 | 23.9 | 17.2 [12.0–22.8] | 9.1 | 18.6 | 20.1 | 12.1 | 0.0 | 0.0 | 416 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| yolo-v1 | 9 | 26 | 41 | 79 |
| hybrid-yolo-v1-t0.1 | 72 | 13 | 25 | 50 |
| hybrid-yolo-v1-t0.2 | 120 | 18 | 10 | 23 |
| hybrid-yolo-v1-t0.3 | 151 | 13 | 5 | 15 |
| hybrid-yolo-v1-t0.4 | 177 | 10 | 2 | 3 |
| hybrid-yolo-v1-t0.5 | 196 | 4 | 1 | 1 |
| gdino-v2 | 0 | 25 | 37 | 111 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | yolo-v1 | hybrid-yolo-v1-t0.1 | hybrid-yolo-v1-t0.2 | hybrid-yolo-v1-t0.3 | hybrid-yolo-v1-t0.4 | hybrid-yolo-v1-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| abs_position | 10.3 (n=29) | 13.8 (n=29) | 6.9 (n=29) | 6.9 (n=29) | 0.0 (n=29) | 0.0 (n=29) | 24.1 (n=29) |
| absent | RejAcc 22.2 (n=9) | RejAcc 77.8 (n=9) | RejAcc 88.9 (n=9) | RejAcc 100.0 (n=9) | RejAcc 100.0 (n=9) | RejAcc 100.0 (n=9) | RejAcc 0.0 (n=9) |
| class | 49.3 (n=71) | 45.1 (n=71) | 33.8 (n=71) | 18.3 (n=71) | 15.5 (n=71) | 2.8 (n=71) | 25.4 (n=71) |
| distance | 18.2 (n=33) | 12.1 (n=33) | 15.2 (n=33) | 15.2 (n=33) | 12.1 (n=33) | 9.1 (n=33) | 12.1 (n=33) |
| rel_position | 13.2 (n=38) | 13.2 (n=38) | 10.5 (n=38) | 5.3 (n=38) | 2.6 (n=38) | 2.6 (n=38) | 10.5 (n=38) |
| size | 13.2 (n=38) | 10.5 (n=38) | 7.9 (n=38) | 7.9 (n=38) | 2.6 (n=38) | 2.6 (n=38) | 7.9 (n=38) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | yolo-v1 | hybrid-yolo-v1-t0.1 | hybrid-yolo-v1-t0.2 | hybrid-yolo-v1-t0.3 | hybrid-yolo-v1-t0.4 | hybrid-yolo-v1-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| D00 | 29.3 (n=58) | 25.9 (n=58) | 19.0 (n=58) | 10.3 (n=58) | 5.2 (n=58) | 1.7 (n=58) | 34.5 (n=58) |
| D10 | 31.6 (n=19) | 31.6 (n=19) | 10.5 (n=19) | 0.0 (n=19) | 0.0 (n=19) | 0.0 (n=19) | 10.5 (n=19) |
| D20 | 32.7 (n=55) | 25.5 (n=55) | 25.5 (n=55) | 18.2 (n=55) | 12.7 (n=55) | 1.8 (n=55) | 9.1 (n=55) |
| D40 | 16.9 (n=77) | 18.2 (n=77) | 14.3 (n=77) | 11.7 (n=77) | 9.1 (n=77) | 6.5 (n=77) | 11.7 (n=77) |

## Acc@0.5 per ukuran box target

| ukuran box target | yolo-v1 | hybrid-yolo-v1-t0.1 | hybrid-yolo-v1-t0.2 | hybrid-yolo-v1-t0.3 | hybrid-yolo-v1-t0.4 | hybrid-yolo-v1-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| large (>5%) | 34.6 (n=78) | 33.3 (n=78) | 29.5 (n=78) | 17.9 (n=78) | 12.8 (n=78) | 1.3 (n=78) | 34.6 (n=78) |
| medium (1-5%) | 16.1 (n=62) | 9.7 (n=62) | 4.8 (n=62) | 4.8 (n=62) | 1.6 (n=62) | 1.6 (n=62) | 8.1 (n=62) |
| small (<1%) | 24.6 (n=69) | 24.6 (n=69) | 17.4 (n=69) | 11.6 (n=69) | 8.7 (n=69) | 7.2 (n=69) | 5.8 (n=69) |

## Acc@0.5 per sumber/negara

| sumber/negara | yolo-v1 | hybrid-yolo-v1-t0.1 | hybrid-yolo-v1-t0.2 | hybrid-yolo-v1-t0.3 | hybrid-yolo-v1-t0.4 | hybrid-yolo-v1-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| india | 31.1 (n=103) | 25.2 (n=103) | 22.3 (n=103) | 15.5 (n=103) | 11.7 (n=103) | 3.9 (n=103) | 10.7 (n=103) |
| indonesia | 20.8 (n=106) | 21.7 (n=106) | 14.2 (n=106) | 8.5 (n=106) | 4.7 (n=106) | 2.8 (n=106) | 23.6 (n=106) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | yolo-v1 | hybrid-yolo-v1-t0.1 | hybrid-yolo-v1-t0.2 | hybrid-yolo-v1-t0.3 | hybrid-yolo-v1-t0.4 | hybrid-yolo-v1-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| template | 25.8 (n=209) | 23.4 (n=209) | 18.2 (n=209) | 12.0 (n=209) | 8.1 (n=209) | 3.3 (n=209) | 17.2 (n=209) |
