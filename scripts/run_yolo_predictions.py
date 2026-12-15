"""Prediksi detektor YOLO terlatih untuk semua kalimat satu split (format evaluate.py).

Dua mode, keduanya memakai kelas dari kalimat lewat src/prompts.py:

  yolo    : kembalikan semua box YOLO dari kelas yang disebut kalimat (tanpa memahami posisi/ukuran)
  hybrid  : box YOLO kelas itu, lalu aturan posisi/ukuran yang sama persis dengan
            src/predict.py (_merge_overlaps + _select), jadi satu-satunya beda dengan
            Grounding DINO adalah sumber kandidat box.

    python scripts/run_yolo_predictions.py --weights runs/yolo-v1/weights/best.pt \
        --queries data/annotations/queries.json --split val --mode hybrid \
        --images-root "<folder data>" --min-score 0.2 --out preds/hybrid-v1_val.json

Kalimat tanpa kelas kerusakan menghasilkan prediksi kosong (sama seperti "tidak ada temuan").
Metadata run ditulis ke <out>.meta.json.
"""

from __future__ import annotations

import argparse
import json
import platform
import statistics
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.predict import Detection, _merge_overlaps, _select  # noqa: E402
from src.prompts import damage_class, prepare_query, spatial_relation  # noqa: E402

YOLO_CLASSES = ["D00", "D10", "D20", "D40"]
# Nama kelas di src/prompts.py -> kode dataset (crack tanpa jenis = semua jenis retak).
NAME_TO_CODES = {
    "longitudinal crack": {"D00"},
    "transverse crack": {"D10"},
    "alligator crack": {"D20"},
    "pothole": {"D40"},
    "crack": {"D00", "D10", "D20"},
}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--weights", required=True, type=Path)
    ap.add_argument("--queries", required=True, type=Path)
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--mode", choices=["yolo", "hybrid"], required=True)
    ap.add_argument("--lang", choices=["en", "idn"], default="en")
    ap.add_argument("--images-root", type=Path)
    ap.add_argument("--min-score", type=float, default=0.01)
    ap.add_argument("--imgsz", type=int, default=960)
    ap.add_argument("--limit", type=int)
    args = ap.parse_args()

    from ultralytics import YOLO

    data = json.loads(args.queries.read_text(encoding="utf-8"))
    images_root = args.images_root or Path(data["root"])
    queries = [q for q in data["queries"] if q["split"] == args.split]
    if args.limit:
        queries = queries[: args.limit]
    if not queries:
        sys.exit(f"Tidak ada query untuk split '{args.split}'.")
    text_key = "query_en" if args.lang == "en" else "query_idn"

    model = YOLO(str(args.weights))
    first = Image.open(images_root / queries[0]["file_name"]).convert("RGB")
    model.predict(first, imgsz=args.imgsz, conf=args.min_score, verbose=False)  # warm-up

    per_image: dict[str, tuple[list[tuple[str, tuple, float]], float]] = {}
    out = []
    for q in queries:
        fname = q["file_name"]
        if fname not in per_image:
            image = Image.open(images_root / fname).convert("RGB")
            t0 = time.perf_counter()
            res = model.predict(image, imgsz=args.imgsz, conf=args.min_score, verbose=False)[0]
            ms = (time.perf_counter() - t0) * 1000
            raw = [
                (YOLO_CLASSES[int(c)], tuple(float(v) for v in b), float(s))
                for b, c, s in zip(res.boxes.xyxy.tolist(), res.boxes.cls.tolist(), res.boxes.conf.tolist())
            ]
            per_image[fname] = (raw, ms)
        raw, ms = per_image[fname]

        prepared = prepare_query(q[text_key])
        name = damage_class(prepared)
        boxes, scores = [], []
        if name is not None:
            codes = NAME_TO_CODES[name]
            dets = sorted(
                (Detection(box=b, score=s, label=c) for c, b, s in raw if c in codes),
                key=lambda d: d.score,
                reverse=True,
            )
            if args.mode == "hybrid":
                dets = _merge_overlaps(dets)
                relation = spatial_relation(prepared)
                if relation and dets:
                    dets = [_select(dets, relation, q["width"])]
            boxes = [[round(v, 2) for v in d.box] for d in dets]
            scores = [round(d.score, 4) for d in dets]
        out.append({"query_id": q["query_id"], "boxes": boxes, "scores": scores, "latency_ms": round(ms, 1)})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    lat = [r["latency_ms"] for r in out]
    meta = {
        "model": f"ultralytics-yolo ({args.weights.name})",
        "mode": args.mode,
        "split": args.split,
        "lang": args.lang,
        "min_score": args.min_score,
        "imgsz": args.imgsz,
        "n_queries": len(out),
        "latency_ms_mean": round(statistics.mean(lat), 1),
        "latency_ms_median": round(statistics.median(lat), 1),
        "device": str(model.device),
        "platform": platform.platform(),
        "created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    args.out.with_suffix(".meta.json").write_text(json.dumps(meta, indent=1), encoding="utf-8")
    print(f"{len(out)} prediksi -> {args.out} (latensi rata-rata {meta['latency_ms_mean']} ms)")


if __name__ == "__main__":
    main()
