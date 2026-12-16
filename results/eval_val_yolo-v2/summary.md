# Hasil Evaluasi — split `val` (218 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| yolo-v2 | 0.0 | 41.1 | 26.8 [20.3–33.2] | 7.2 | 25.7 | 56.5 | 8.6 | 1.0 | 33.3 | 34 |
| hybrid-yolo-v2-t0.1 | 0.0 | 32.5 | 24.9 [18.0–32.2] | 6.2 | 21.1 | 27.3 | 33.8 | 30.1 | 88.9 | 34 |
| hybrid-yolo-v2-t0.2 | 0.0 | 21.5 | 18.2 [12.2–24.1] | 5.7 | 14.7 | 19.1 | 45.8 | 60.3 | 100.0 | 34 |
| hybrid-yolo-v2-t0.3 | 0.0 | 15.3 | 12.0 [7.5–16.9] | 3.3 | 9.8 | 12.4 | 59.6 | 79.9 | 100.0 | 34 |
| hybrid-yolo-v2-t0.4 | 0.0 | 6.7 | 5.3 [2.4–8.5] | 2.4 | 4.4 | 5.3 | 75.0 | 92.8 | 100.0 | 34 |
| hybrid-yolo-v2-t0.5 | 0.0 | 3.3 | 2.4 [0.5–4.7] | 1.4 | 2.2 | 2.4 | 71.4 | 96.7 | 100.0 | 33 |
| gdino-v2 | 0.0 | 23.9 | 17.2 [12.0–22.8] | 9.1 | 18.6 | 20.1 | 12.1 | 0.0 | 0.0 | 416 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| yolo-v2 | 2 | 30 | 44 | 77 |
| hybrid-yolo-v2-t0.1 | 63 | 15 | 26 | 53 |
| hybrid-yolo-v2-t0.2 | 126 | 15 | 13 | 17 |
| hybrid-yolo-v2-t0.3 | 167 | 7 | 7 | 3 |
| hybrid-yolo-v2-t0.4 | 194 | 1 | 3 | 0 |
| hybrid-yolo-v2-t0.5 | 202 | 0 | 2 | 0 |
| gdino-v2 | 0 | 25 | 37 | 111 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | yolo-v2 | hybrid-yolo-v2-t0.1 | hybrid-yolo-v2-t0.2 | hybrid-yolo-v2-t0.3 | hybrid-yolo-v2-t0.4 | hybrid-yolo-v2-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| abs_position | 24.1 (n=29) | 20.7 (n=29) | 17.2 (n=29) | 6.9 (n=29) | 0.0 (n=29) | 0.0 (n=29) | 24.1 (n=29) |
| absent | RejAcc 33.3 (n=9) | RejAcc 88.9 (n=9) | RejAcc 100.0 (n=9) | RejAcc 100.0 (n=9) | RejAcc 100.0 (n=9) | RejAcc 100.0 (n=9) | RejAcc 0.0 (n=9) |
| class | 46.5 (n=71) | 42.3 (n=71) | 32.4 (n=71) | 23.9 (n=71) | 14.1 (n=71) | 7.0 (n=71) | 25.4 (n=71) |
| distance | 9.1 (n=33) | 12.1 (n=33) | 9.1 (n=33) | 6.1 (n=33) | 3.0 (n=33) | 0.0 (n=33) | 12.1 (n=33) |
| rel_position | 13.2 (n=38) | 13.2 (n=38) | 7.9 (n=38) | 7.9 (n=38) | 0.0 (n=38) | 0.0 (n=38) | 10.5 (n=38) |
| size | 21.1 (n=38) | 18.4 (n=38) | 10.5 (n=38) | 2.6 (n=38) | 0.0 (n=38) | 0.0 (n=38) | 7.9 (n=38) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | yolo-v2 | hybrid-yolo-v2-t0.1 | hybrid-yolo-v2-t0.2 | hybrid-yolo-v2-t0.3 | hybrid-yolo-v2-t0.4 | hybrid-yolo-v2-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| D00 | 27.6 (n=58) | 24.1 (n=58) | 19.0 (n=58) | 6.9 (n=58) | 1.7 (n=58) | 0.0 (n=58) | 34.5 (n=58) |
| D10 | 26.3 (n=19) | 31.6 (n=19) | 15.8 (n=19) | 10.5 (n=19) | 0.0 (n=19) | 0.0 (n=19) | 10.5 (n=19) |
| D20 | 36.4 (n=55) | 34.5 (n=55) | 25.5 (n=55) | 21.8 (n=55) | 14.5 (n=55) | 9.1 (n=55) | 9.1 (n=55) |
| D40 | 19.5 (n=77) | 16.9 (n=77) | 13.0 (n=77) | 9.1 (n=77) | 2.6 (n=77) | 0.0 (n=77) | 11.7 (n=77) |

## Acc@0.5 per ukuran box target

| ukuran box target | yolo-v2 | hybrid-yolo-v2-t0.1 | hybrid-yolo-v2-t0.2 | hybrid-yolo-v2-t0.3 | hybrid-yolo-v2-t0.4 | hybrid-yolo-v2-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| large (>5%) | 42.3 (n=78) | 41.0 (n=78) | 30.8 (n=78) | 21.8 (n=78) | 11.5 (n=78) | 6.4 (n=78) | 34.6 (n=78) |
| medium (1-5%) | 16.1 (n=62) | 9.7 (n=62) | 8.1 (n=62) | 3.2 (n=62) | 0.0 (n=62) | 0.0 (n=62) | 8.1 (n=62) |
| small (<1%) | 18.8 (n=69) | 20.3 (n=69) | 13.0 (n=69) | 8.7 (n=69) | 2.9 (n=69) | 0.0 (n=69) | 5.8 (n=69) |

## Acc@0.5 per sumber/negara

| sumber/negara | yolo-v2 | hybrid-yolo-v2-t0.1 | hybrid-yolo-v2-t0.2 | hybrid-yolo-v2-t0.3 | hybrid-yolo-v2-t0.4 | hybrid-yolo-v2-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| india | 33.0 (n=103) | 29.1 (n=103) | 24.3 (n=103) | 17.5 (n=103) | 9.7 (n=103) | 4.9 (n=103) | 10.7 (n=103) |
| indonesia | 20.8 (n=106) | 20.8 (n=106) | 12.3 (n=106) | 6.6 (n=106) | 0.9 (n=106) | 0.0 (n=106) | 23.6 (n=106) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | yolo-v2 | hybrid-yolo-v2-t0.1 | hybrid-yolo-v2-t0.2 | hybrid-yolo-v2-t0.3 | hybrid-yolo-v2-t0.4 | hybrid-yolo-v2-t0.5 | gdino-v2 |
|---|---|---|---|---|---|---|---|
| template | 26.8 (n=209) | 24.9 (n=209) | 18.2 (n=209) | 12.0 (n=209) | 5.3 (n=209) | 2.4 (n=209) | 17.2 (n=209) |
