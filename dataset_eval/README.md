# Road Damage Visual Grounding — Dataset & Evaluasi

> **Catatan jalur di repo ini:** file `work/annotations.json`, `work/annotations_split.json`, `work/queries.json`, dan
> `work/queries_manual_only.json` di bawah ada di `data/annotations/` (`annotations.json` di sana adalah
> versi yang sudah di-split). Gambar tidak ikut di repo; arahkan `--images-root` ke folder data lokal.
> Di Windows, set `PYTHONUTF8=1` sebelum menjalankan script supaya keluaran konsol tidak gagal.

Bagian **Raffa** (Dataset & Evaluasi) untuk tubes Visi Komputer kelompok HERMAN FAMILY.
Isinya pipeline untuk mengubah dataset deteksi kerusakan jalan menjadi dataset
*visual grounding* (gambar + kalimat → box), plus script evaluasi untuk membandingkan model.

```
rdg/                    modul bersama (IoU, metrik)
scripts/
  sample_rddc2024_id.py 0b. ambil subset dari zip RDDC2024-ID (Indonesia)
  convert_dataset.py    1. VOC/YOLO → annotations.json
  merge_annotations.py  1b. gabung beberapa sumber, beri penanda `source`
  split_dataset.py      2. train/val/test per gambar (stratified)
  generate_queries.py   3. query template EN+ID yang dijamin unik
  manual_queries.py     4. lembar kerja + import query tulisan manusia
  dataset_stats.py      5. tabel & grafik dataset untuk report
  baselines.py          6a. random / center / class-oracle
  run_predictions_template.py  6b. template inference untuk Lutfi
  evaluate.py           7. metrik, CI, kategori gagal, galeri
  failure_analysis.py   8. persen box top-1 yang menutupi hampir seluruh citra, per kelas
  data_issues.py        9. ketajaman citra, box tumpang tindih, objek kecil (docs/data_issues.md)
  crosscheck.py         10. cek silang kalimat manual (pemeriksa memilih box, dihitung kesepakatan)
tests/                  data sintetis + tes otomatis
ANNOTATION_PROTOCOL.md  aturan anotasi (wajib dibaca sebelum nulis query manual)
PREDICTION_FORMAT.md    kontrak format antar bagian
```

## Setup

```bash
pip install -r requirements.txt
python -m pytest tests -q          # harus "11 passed"
```

## Alur lengkap

Jalankan semua perintah dari folder proyek ini (path `data/...` bersifat relatif).

**Dua sumber data** (sesuai proposal RoadSpot):

| Sumber | Asal | Format | Folder |
|---|---|---|---|
| `india` | Sampel 300 gambar RDD2022 India yang punya >1 kerusakan (diambil di Colab, seed 42) | Pascal VOC (jpg + xml sefolder) | `data/india/` |
| `indonesia` | Subset RDDC2024-ID (Endurance Challenge Indonesia, github.com/endurancechallengeindonesia/RDDC2024-ID, lisensi MIT) | YOLO (`images/` + `labels/`) | `data/indonesia/` |

```bash
# 0. data/india/  ← isi rdd_india_300 (jpg + xml)
#    data/indonesia/ ← dibuat otomatis dari zip RDDC2024-ID (3,7 GB, tidak perlu diekstrak penuh):
python scripts/sample_rddc2024_id.py --zip "Road Data Driven Challenge 2024.zip" --out data/indonesia --n 300

# 1. konversi tiap sumber, lalu gabung (penanda sumber otomatis jadi 'india' / 'indonesia')
python scripts/convert_dataset.py --format voc  --root data/india     --out work/ann_india.json
python scripts/convert_dataset.py --format yolo --root data/indonesia --class-names D00 D10 D20 D40 other --out work/ann_indonesia.json
python scripts/merge_annotations.py --data-root data --out work/annotations.json \
       --inputs india=work/ann_india.json indonesia=work/ann_indonesia.json

# 2-5. split, query, statistik
python scripts/split_dataset.py   --ann work/annotations.json --out work/annotations_split.json
python scripts/generate_queries.py --ann work/annotations_split.json --out work/queries.json
python scripts/manual_queries.py sheet --ann work/annotations_split.json --out work/manual_sheet --n-images 60
#   ... isi work/manual_sheet/manual_queries.csv (lihat ANNOTATION_PROTOCOL.md) ...
python scripts/manual_queries.py import --csv work/manual_sheet/manual_queries.csv \
       --ann work/annotations_split.json --queries work/queries.json
python scripts/dataset_stats.py   --ann work/annotations_split.json --queries work/queries.json --out results/dataset_stats
```

Kalau memakai RDD2022 penuh (semua negara, format VOC dengan struktur `<Negara>/train/...`), cukup
satu kali `convert_dataset.py --format voc --root data/RDD2022` dan lewati langkah `merge`.
Evaluasi otomatis memecah hasil per `source`.

2. Baseline dan prediksi model:

```bash
python scripts/baselines.py --queries work/queries.json --split val  --out preds
python scripts/baselines.py --queries work/queries.json --split test --out preds
# Lutfi: isi predict() di run_predictions_template.py, lalu jalankan untuk val & test
```

3. Evaluasi (threshold dipilih di val, lalu diterapkan di test):

```bash
python scripts/evaluate.py --queries work/queries.json --split test --tune-on val \
  --pred      gdino=preds/gdino_test.json owlv2=preds/owlv2_test.json class_oracle=preds/class_oracle_test.json random_box=preds/random_box_test.json \
  --pred-val  gdino=preds/gdino_val.json  owlv2=preds/owlv2_val.json  class_oracle=preds/class_oracle_val.json  random_box=preds/random_box_val.json \
  --out results/eval
```

Hasilnya ada di `results/eval/summary.md` (tabel siap tempel ke report),
`per_query_*.csv`, `threshold_*.png`, dan `gallery/<model>/`.

Kalau gambar disimpan di path berbeda (mis. Colab), tambahkan `--images-root /content/RDD2022`.

## Atribusi

- Dataset Indonesia: RDDC2024-ID, Endurance Challenge Indonesia (github.com/endurancechallengeindonesia/RDDC2024-ID),
  lisensi MIT menurut halaman repo; halaman repo tidak memberi format sitasi, jadi cantumkan nama repo, penyelenggara, dan URL.
- Dataset: RDD2022, D. Arya, H. Maeda, S. K. Ghosh, D. Toshniwal, Y. Sekimoto,
  *"RDD2022: A multi-national image dataset for automatic Road Damage Detection"*,
  arXiv:2209.08538 (2022); Geoscience Data Journal (2024). Cek dan cantumkan lisensinya di halaman rilis resmi.
- Metrik Acc@0.5 mengikuti konvensi evaluasi *referring expression comprehension* (RefCOCO).
- Seluruh kode di folder ini ditulis untuk tugas ini, dengan bantuan AI (level AI4, sesuai ketentuan
  mata kuliah) dan sudah direview/diuji oleh kelompok.
