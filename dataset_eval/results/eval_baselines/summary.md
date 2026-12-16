# Hasil Evaluasi — split `test` (223 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| random_box | 0.0 | 0.9 | 0.0 [0.0–0.0] | 0.0 | 1.3 | 0.0 | 0.0 | 0.0 | 0.0 | - |
| center_prior | 0.0 | 5.5 | 0.5 [0.0–1.5] | 0.0 | 7.0 | 0.5 | 0.5 | 0.0 | 0.0 | - |
| class_oracle | 0.0 | 59.0 | 58.5 [52.0–65.6] | 58.5 | 58.8 | 58.5 | 58.5 | 0.0 | 100.0 | - |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| random_box | 0 | 0 | 12 | 205 |
| center_prior | 0 | 2 | 63 | 151 |
| class_oracle | 0 | 90 | 0 | 0 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | random_box | center_prior | class_oracle |
|---|---|---|---|
| abs_position | 0.0 (n=28) | 0.0 (n=28) | 50.0 (n=28) |
| absent | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) | RejAcc 100.0 (n=6) |
| class | 0.0 (n=66) | 0.0 (n=66) | 100.0 (n=66) |
| distance | 0.0 (n=45) | 0.0 (n=45) | 33.3 (n=45) |
| rel_position | 0.0 (n=41) | 0.0 (n=41) | 36.6 (n=41) |
| size | 0.0 (n=37) | 2.7 (n=37) | 45.9 (n=37) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | random_box | center_prior | class_oracle |
|---|---|---|---|
| D00 | 0.0 (n=48) | 0.0 (n=48) | 50.0 (n=48) |
| D10 | 0.0 (n=22) | 0.0 (n=22) | 54.5 (n=22) |
| D20 | 0.0 (n=65) | 0.0 (n=65) | 76.9 (n=65) |
| D40 | 0.0 (n=82) | 1.2 (n=82) | 50.0 (n=82) |

## Acc@0.5 per ukuran box target

| ukuran box target | random_box | center_prior | class_oracle |
|---|---|---|---|
| large (>5%) | 0.0 (n=86) | 1.2 (n=86) | 68.6 (n=86) |
| medium (1-5%) | 0.0 (n=64) | 0.0 (n=64) | 54.7 (n=64) |
| small (<1%) | 0.0 (n=67) | 0.0 (n=67) | 49.3 (n=67) |

## Acc@0.5 per sumber/negara

| sumber/negara | random_box | center_prior | class_oracle |
|---|---|---|---|
| india | 0.0 (n=104) | 1.0 (n=104) | 63.5 (n=104) |
| indonesia | 0.0 (n=113) | 0.0 (n=113) | 54.0 (n=113) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | random_box | center_prior | class_oracle |
|---|---|---|---|
| template | 0.0 (n=217) | 0.5 (n=217) | 58.5 (n=217) |
