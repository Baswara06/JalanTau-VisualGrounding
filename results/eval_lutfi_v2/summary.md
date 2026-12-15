# Hasil Evaluasi — split `test` (223 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| gdino-v2 | 0.0 | 23.0 | 15.2 [10.2–20.6] | 8.3 | 16.9 | 20.3 | 12.9 | 0.0 | 0.0 | 456 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| gdino-v2 | 0 | 23 | 38 | 123 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | gdino-v2 |
|---|---|
| abs_position | 28.6 (n=28) |
| absent | RejAcc 0.0 (n=6) |
| class | 24.2 (n=66) |
| distance | 4.4 (n=45) |
| rel_position | 14.6 (n=41) |
| size | 2.7 (n=37) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | gdino-v2 |
|---|---|
| D00 | 20.8 (n=48) |
| D10 | 22.7 (n=22) |
| D20 | 23.1 (n=65) |
| D40 | 3.7 (n=82) |

## Acc@0.5 per ukuran box target

| ukuran box target | gdino-v2 |
|---|---|
| large (>5%) | 32.6 (n=86) |
| medium (1-5%) | 4.7 (n=64) |
| small (<1%) | 3.0 (n=67) |

## Acc@0.5 per sumber/negara

| sumber/negara | gdino-v2 |
|---|---|
| india | 9.6 (n=104) |
| indonesia | 20.4 (n=113) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | gdino-v2 |
|---|---|
| template | 15.2 (n=217) |
