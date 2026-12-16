# Statistik Dataset
## Jumlah per split
| Split | Gambar | Box | Query |
|---|---|---|---|
| train | 408 | 1270 | 1016 |
| val | 87 | 261 | 218 |
| test | 88 | 261 | 223 |
| total | 583 | 1792 | 1457 |

## Box per kelas
| Kelas | train | val | test |
|---|---|---|---|
| D00 (longitudinal crack) | 337 | 71 | 67 |
| D10 (transverse crack) | 119 | 22 | 30 |
| D20 (alligator crack) | 287 | 70 | 58 |
| D40 (pothole) | 527 | 98 | 106 |

## Gambar per sumber/negara
| Sumber | train | val | test |
|---|---|---|---|
| india | 198 | 42 | 43 |
| indonesia | 210 | 45 | 45 |

## Query per tipe
| Tipe query | train | val | test |
|---|---|---|---|
| abs_position | 122 | 29 | 28 |
| absent | 28 | 9 | 6 |
| class | 307 | 71 | 66 |
| distance | 181 | 33 | 45 |
| rel_position | 210 | 38 | 41 |
| size | 168 | 38 | 37 |

## Ukuran box target (test)
| Ukuran (luas relatif) | Jumlah |
|---|---|
| large (>5%) | 86 |
| medium (1-5%) | 64 |
| small (<1%) | 67 |

## Contoh query (test)
- **class**: "the pothole" / "Lubang di jalan"
- **absent**: "the longitudinal crack" / "Retak memanjang di jalan"
- **rel_position**: "the rightmost longitudinal crack" / "Retak memanjang yang paling kanan"
- **size**: "the biggest longitudinal crack" / "Retak memanjang terbesar"
- **abs_position**: "the longitudinal crack on the right side of the image" / "Retak memanjang di sisi kanan gambar"
- **distance**: "the pothole farthest from the camera" / "Lubang yang paling jauh dari kamera"

Panjang query EN: rata-rata 5.0 kata (min 2, maks 10).

## Data yang dibuang saat konversi
| Alasan | Jumlah |
|---|---|
| india:gambar_tanpa_box_valid | 17 |
| india:label_lain:D01 | 26 |
| india:label_lain:D11 | 7 |
| india:label_lain:D43 | 2 |
| india:label_lain:D44 | 77 |
| india:label_lain:D50 | 2 |
| indonesia:box_terlalu_kecil_luas | 7 |
| indonesia:box_terlalu_kecil_sisi | 2 |
| indonesia:label_lain:other | 54 |
