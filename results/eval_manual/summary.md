# Hasil Evaluasi — split `test` (24 query)

Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). Threshold skor dipilih di val bila `--tune-on val`.

| Model | thr | Acc@0.25 | Acc@0.5 | Acc@0.75 | mIoU | AnyHit@0.5 | BoxPrec@0.5 | NoPred | RejAcc | Latency (ms) |
|---|---|---|---|---|---|---|---|---|---|---|
| hybrid-fallback | 0.0 | 33.3 | 20.8 [4.5–37.0] | 0.0 | 19.2 | 33.3 | 8.7 | 37.5 | - | 841 |
| yolo-v2 | 0.0 | 29.2 | 20.8 [4.5–37.0] | 0.0 | 17.6 | 37.5 | 6.6 | 37.5 | - | 827 |
| hybrid-t0.1 | 0.0 | 29.2 | 16.7 [4.3–28.0] | 0.0 | 16.3 | 16.7 | 21.1 | 50.0 | - | 832 |
| gdino-v2 | 0.0 | 33.3 | 12.5 [0.0–30.4] | 8.3 | 22.0 | 29.2 | 10.8 | 0.0 | - | 472 |
| owlv2 | 0.0 | 20.8 | 4.2 [0.0–12.0] | 0.0 | 13.5 | 58.3 | 1.1 | 0.0 | - | 569 |
| florence2 | 0.0 | 41.7 | 25.0 [8.7–41.7] | 20.8 | 30.2 | 25.0 | 10.6 | 0.0 | - | 1133 |

## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)

| Model | no_prediction | wrong_instance | poor_localization | wrong_region |
|---|---|---|---|---|
| hybrid-fallback | 9 | 3 | 4 | 3 |
| yolo-v2 | 9 | 4 | 3 | 3 |
| hybrid-t0.1 | 12 | 2 | 4 | 2 |
| gdino-v2 | 0 | 1 | 9 | 11 |
| owlv2 | 0 | 1 | 8 | 14 |
| florence2 | 0 | 2 | 7 | 9 |

Keterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.

## Acc@0.5 per tipe query

| tipe query | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 | owlv2 | florence2 |
|---|---|---|---|---|---|---|
| manual | 20.8 (n=24) | 20.8 (n=24) | 16.7 (n=24) | 12.5 (n=24) | 4.2 (n=24) | 25.0 (n=24) |

## Acc@0.5 per kelas kerusakan

| kelas kerusakan | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 | owlv2 | florence2 |
|---|---|---|---|---|---|---|
| D00 | 33.3 (n=6) | 33.3 (n=6) | 33.3 (n=6) | 33.3 (n=6) | 16.7 (n=6) | 33.3 (n=6) |
| D10 | 0.0 (n=2) | 0.0 (n=2) | 0.0 (n=2) | 50.0 (n=2) | 0.0 (n=2) | 50.0 (n=2) |
| D20 | 0.0 (n=7) | 0.0 (n=7) | 0.0 (n=7) | 0.0 (n=7) | 0.0 (n=7) | 0.0 (n=7) |
| D40 | 33.3 (n=9) | 33.3 (n=9) | 22.2 (n=9) | 0.0 (n=9) | 0.0 (n=9) | 33.3 (n=9) |

## Acc@0.5 per ukuran box target

| ukuran box target | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 | owlv2 | florence2 |
|---|---|---|---|---|---|---|
| large (>5%) | 16.7 (n=12) | 16.7 (n=12) | 16.7 (n=12) | 16.7 (n=12) | 8.3 (n=12) | 25.0 (n=12) |
| medium (1-5%) | 0.0 (n=5) | 0.0 (n=5) | 0.0 (n=5) | 20.0 (n=5) | 0.0 (n=5) | 0.0 (n=5) |
| small (<1%) | 42.9 (n=7) | 42.9 (n=7) | 28.6 (n=7) | 0.0 (n=7) | 0.0 (n=7) | 42.9 (n=7) |

## Acc@0.5 per sumber/negara

| sumber/negara | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 | owlv2 | florence2 |
|---|---|---|---|---|---|---|
| india | 8.3 (n=12) | 8.3 (n=12) | 8.3 (n=12) | 0.0 (n=12) | 0.0 (n=12) | 16.7 (n=12) |
| indonesia | 33.3 (n=12) | 33.3 (n=12) | 25.0 (n=12) | 25.0 (n=12) | 8.3 (n=12) | 33.3 (n=12) |

## Acc@0.5 per asal query (template vs manual)

| asal query (template vs manual) | hybrid-fallback | yolo-v2 | hybrid-t0.1 | gdino-v2 | owlv2 | florence2 |
|---|---|---|---|---|---|---|
| manual | 20.8 (n=24) | 20.8 (n=24) | 16.7 (n=24) | 12.5 (n=24) | 4.2 (n=24) | 25.0 (n=24) |
