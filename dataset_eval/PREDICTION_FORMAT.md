# Kontrak Data antar Bagian (Raffa ↔ Lutfi ↔ Raihan)

## Fungsi model (dibuat Lutfi, dipakai Raihan di aplikasi)

```python
def predict(image: PIL.Image.Image, query: str) -> tuple[list[list[float]], list[float]]:
    """boxes = [[x1, y1, x2, y2], ...] dalam PIKSEL gambar asli; scores = [0..1, ...]"""
```

- Boleh mengembalikan `([], [])`.
- Jangan pasang threshold tinggi di dalam fungsi. Threshold final dipilih `evaluate.py --tune-on val`, lalu angka itu dipakai juga di aplikasi.

## File prediksi (input `evaluate.py`)

Satu file per model per split, mis. `preds/gdino_test.json`:

```json
[
  {"query_id": "img000012_q0", "boxes": [[103.5, 220.0, 310.2, 330.8]], "scores": [0.71], "latency_ms": 412.5},
  {"query_id": "img000012_q1", "boxes": [], "scores": [], "latency_ms": 398.0}
]
```

- `query_id` diambil dari `work/queries.json`.
- Box format xyxy piksel. Kalau model mengeluarkan format lain, pakai `--box-format xywh` atau `cxcywh_norm`.
- `latency_ms` opsional. Kalau ada, muncul di tabel ringkasan.
- Query yang tidak punya prediksi dihitung sebagai *no_prediction*.

Template loop inference ada di `scripts/run_predictions_template.py`.
