"""Langkah 6b — TEMPLATE untuk Lutfi: jalankan model grounding ke semua query
dan simpan dalam format yang dibaca evaluate.py.

Lutfi cukup mengganti isi fungsi `predict()` dengan model aslinya
(Grounding DINO / OWLv2 / Florence-2 / dll.). Fungsi yang sama nanti dipakai
aplikasi Raihan, jadi satu kontrak untuk tiga bagian.

    python scripts/run_predictions_template.py --queries work/queries.json \
        --split test --out preds/mymodel_test.json --lang en
"""
from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import load_json, save_json  # noqa: E402


def predict(image: Image.Image, query: str):
    """KONTRAK:
    input : gambar PIL (RGB, ukuran asli), query teks (str)
    output: (boxes, scores)
            boxes  = list [x1, y1, x2, y2] dalam PIKSEL gambar asli
            scores = list float 0..1, panjang sama dgn boxes
            boleh kembalikan ([], []) kalau tidak ada yang cocok.
    JANGAN pakai threshold terlalu tinggi di sini — kembalikan kandidat dgn skor apa adanya
    (mis. ≥0.05); threshold final dipilih evaluate.py di split val.
    """
    raise NotImplementedError("Ganti dengan model Lutfi")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", required=True)
    ap.add_argument("--lang", choices=["en", "idn"], default="en")
    ap.add_argument("--images-root")
    args = ap.parse_args()
    qd = load_json(args.queries)
    root = Path(args.images_root or qd["root"])
    qs = [q for q in qd["queries"] if q["split"] == args.split]
    out, cache = [], {}
    for i, q in enumerate(qs, 1):
        if q["file_name"] not in cache:
            cache.clear()  # cukup simpan 1 gambar (query urut per gambar)
            cache[q["file_name"]] = Image.open(root / q["file_name"]).convert("RGB")
        img = cache[q["file_name"]]
        t0 = time.perf_counter()
        boxes, scores = predict(img, q["query_en"] if args.lang == "en" else q["query_idn"])
        dt = (time.perf_counter() - t0) * 1000
        out.append({"query_id": q["query_id"], "boxes": [list(map(float, b)) for b in boxes],
                    "scores": [float(s) for s in scores], "latency_ms": round(dt, 1)})
        if i % 50 == 0:
            print(f"  {i}/{len(qs)}")
            save_json(out, args.out)  # checkpoint (Colab suka putus)
    save_json(out, args.out)
    print(f"[OK] {len(out)} prediksi → {args.out}")


if __name__ == "__main__":
    main()
