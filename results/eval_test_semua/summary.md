# Hasil Evaluasi — split `test` (223 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| gdino-v2 | 0.0 | 23.0 | 15.2 [10.2–20.6] | 8.3 | 16.9 | 20.3 | 12.9 | 0.0 | 0.0 | 456 |
| gdino-v2-idn | 0.0 | 23.0 | 15.2 [10.2–20.6] | 8.3 | 16.9 | 20.3 | 12.9 | 0.0 | 0.0 | 512 |
| owlv2 | 0.05 | 18.0 | 11.1 [6.6–16.0] | 4.1 | 13.5 | 30.4 | 2.9 | 4.1 | 0.0 | 660 |
| florence2 | 0.0 | 16.6 | 8.3 [4.8–12.1] | 3.2 | 12.4 | 10.1 | 9.3 | 0.0 | 0.0 | 768 |
| random | 0.8 | 0.0 | 0.0 [0.0–0.0] | 0.0 | 0.2 | 0.0 | 0.0 | 77.9 | 16.7 | - |
| center_prior | 0.55 | 0.0 | 0.0 [0.0–0.0] | 0.0 | 0.0 | 0.0 | 0.0 | 100.0 | 100.0 | - |
| class_oracle | 0.0 | 59.0 | 58.5 [52.0–65.6] | 58.5 | 58.8 | 58.5 | 58.5 | 0.0 | 100.0 | - |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| gdino-v2 | 0 | 23 | 38 | 123 |
| gdino-v2-idn | 0 | 23 | 38 | 123 |
| owlv2 | 9 | 23 | 37 | 124 |
| florence2 | 0 | 25 | 44 | 130 |
| random | 169 | 0 | 2 | 46 |
| center_prior | 217 | 0 | 0 | 0 |
| class_oracle | 0 | 90 | 0 | 0 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | gdino-v2 | gdino-v2-idn | owlv2 | florence2 | random | center_prior | class_oracle |
|---|---|---|---|---|---|---|---|
| abs_position | 28.6 (n=28) | 28.6 (n=28) | 14.3 (n=28) | 17.9 (n=28) | 0.0 (n=28) | 0.0 (n=28) | 50.0 (n=28) |
| absent | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) | RejAcc 0.0 (n=6) | RejAcc 16.7 (n=6) | RejAcc 100.0 (n=6) | RejAcc 100.0 (n=6) |
| class | 24.2 (n=66) | 24.2 (n=66) | 18.2 (n=66) | 15.2 (n=66) | 0.0 (n=66) | 0.0 (n=66) | 100.0 (n=66) |
| distance | 4.4 (n=45) | 4.4 (n=45) | 2.2 (n=45) | 2.2 (n=45) | 0.0 (n=45) | 0.0 (n=45) | 33.3 (n=45) |
| rel_position | 14.6 (n=41) | 14.6 (n=41) | 12.2 (n=41) | 4.9 (n=41) | 0.0 (n=41) | 0.0 (n=41) | 36.6 (n=41) |
| size | 2.7 (n=37) | 2.7 (n=37) | 5.4 (n=37) | 0.0 (n=37) | 0.0 (n=37) | 0.0 (n=37) | 45.9 (n=37) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | gdino-v2 | gdino-v2-idn | owlv2 | florence2 | random | center_prior | class_oracle |
|---|---|---|---|---|---|---|---|
| D00 | 20.8 (n=48) | 20.8 (n=48) | 18.8 (n=48) | 16.7 (n=48) | 0.0 (n=48) | 0.0 (n=48) | 50.0 (n=48) |
| D10 | 22.7 (n=22) | 22.7 (n=22) | 18.2 (n=22) | 9.1 (n=22) | 0.0 (n=22) | 0.0 (n=22) | 54.5 (n=22) |
| D20 | 23.1 (n=65) | 23.1 (n=65) | 4.6 (n=65) | 10.8 (n=65) | 0.0 (n=65) | 0.0 (n=65) | 76.9 (n=65) |
| D40 | 3.7 (n=82) | 3.7 (n=82) | 9.8 (n=82) | 1.2 (n=82) | 0.0 (n=82) | 0.0 (n=82) | 50.0 (n=82) |

## Acc@0.5 per ukuran box target

| ukuran box target | gdino-v2 | gdino-v2-idn | owlv2 | florence2 | random | center_prior | class_oracle |
|---|---|---|---|---|---|---|---|
| large (>5%) | 32.6 (n=86) | 32.6 (n=86) | 14.0 (n=86) | 18.6 (n=86) | 0.0 (n=86) | 0.0 (n=86) | 68.6 (n=86) |
| medium (1-5%) | 4.7 (n=64) | 4.7 (n=64) | 10.9 (n=64) | 3.1 (n=64) | 0.0 (n=64) | 0.0 (n=64) | 54.7 (n=64) |
| small (<1%) | 3.0 (n=67) | 3.0 (n=67) | 7.5 (n=67) | 0.0 (n=67) | 0.0 (n=67) | 0.0 (n=67) | 49.3 (n=67) |

## Acc@0.5 per sumber/negara

| sumber/negara | gdino-v2 | gdino-v2-idn | owlv2 | florence2 | random | center_prior | class_oracle |
|---|---|---|---|---|---|---|---|
| india | 9.6 (n=104) | 9.6 (n=104) | 5.8 (n=104) | 2.9 (n=104) | 0.0 (n=104) | 0.0 (n=104) | 63.5 (n=104) |
| indonesia | 20.4 (n=113) | 20.4 (n=113) | 15.9 (n=113) | 13.3 (n=113) | 0.0 (n=113) | 0.0 (n=113) | 54.0 (n=113) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | gdino-v2 | gdino-v2-idn | owlv2 | florence2 | random | center_prior | class_oracle |
|---|---|---|---|---|---|---|---|
| template | 15.2 (n=217) | 15.2 (n=217) | 11.1 (n=217) | 8.3 (n=217) | 0.0 (n=217) | 0.0 (n=217) | 58.5 (n=217) |
