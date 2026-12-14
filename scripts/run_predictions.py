"""Jalankan predict() ke semua query satu split dan simpan dalam format evaluate.py.

Format keluaran mengikuti PREDICTION_FORMAT.md (bagian Raffa): satu file per model per split,

    [{"query_id": "...", "boxes": [[x1, y1, x2, y2]], "scores": [0.71], "latency_ms": 412.5}]

Box dalam piksel gambar asli (format xyxy). Untuk gdino, file berisi keluaran predict() persis
seperti di aplikasi (ambang DEFAULT_SCORE_THRESHOLD, prompt nama kelas, dan aturan posisi), jadi
dievaluasi dengan --thr 0.0. Florence-2 tidak punya skor; OWLv2 memakai ambang rendah (0.01)
supaya ambangnya bisa dipilih evaluate.py --tune-on val. Diadaptasi dari
scripts/run_predictions_template.py milik Raffa.

    python scripts/run_predictions.py --queries work/queries.json --split val \
        --out preds/gdino_val.json
    python scripts/run_predictions.py --queries work/queries.json --split test \
        --out preds/gdino_test.json --images-root D:/RDD2022

Metadata run (model, device, threshold, jumlah query, ringkasan latensi) ditulis ke
<out>.meta.json agar angka di laporan bisa ditelusuri.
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

import src.predict as gd  # noqa: E402
from src.prompts import damage_class, prepare_query  # noqa: E402

CHECKPOINT_EVERY = 50


def gdino_prompt(query: str) -> str:
    """Prompt yang dikirim predict() ke Grounding DINO untuk kalimat ini (untuk metadata)."""
    prepared = prepare_query(query)
    return gd.to_grounding_dino_prompt(damage_class(prepared) or prepared)


def make_runner(model: str, min_score: float, task: str | None):
    """Return (predict_fn(image, query) -> list[Detection], model_id, device, prompt_fn)."""
    if model == "gdino":
        device = gd.model_device()
        return (
            lambda image, query: gd.predict(image, query, score_threshold=min_score),
            gd.MODEL_ID,
            device,
            gdino_prompt,
        )
    if model == "owlv2":
        import src.owlv2 as owl

        device = owl.model_device()
        return (
            lambda image, query: owl.predict_owlv2(image, query, score_threshold=min_score),
            owl.MODEL_ID,
            device,
            prepare_query,
        )
    import src.florence2 as fl

    task = task or fl.DEFAULT_TASK
    device = fl.model_device()
    return (
        lambda image, query: fl.predict_florence2(image, query, task),
        fl.MODEL_ID,
        device,
        lambda query: task + prepare_query(query),
    )


def to_boxes_scores(detections):
    """Adaptor dari kontrak repo (list[Detection]) ke kontrak Raffa (boxes, scores)."""
    boxes = [[round(float(v), 2) for v in det.box] for det in detections]
    scores = [round(float(det.score), 4) for det in detections]
    return boxes, scores


def save_json(obj, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(obj, ensure_ascii=False, indent=1), encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True, type=Path)
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--lang", choices=["en", "idn"], default="en")
    ap.add_argument("--images-root", type=Path)
    ap.add_argument("--model", choices=["gdino", "florence2", "owlv2"], default="gdino")
    ap.add_argument("--task", help="task Florence-2 (lihat src/florence2.py TASKS)")
    ap.add_argument(
        "--min-score", type=float, help="default: ambang aplikasi (gdino), 0.01 (owlv2)"
    )
    ap.add_argument("--limit", type=int, help="hanya N query pertama (uji cepat)")
    args = ap.parse_args()
    if args.min_score is None:
        args.min_score = gd.DEFAULT_SCORE_THRESHOLD
        if args.model == "owlv2":
            from src.owlv2 import DEFAULT_MIN_SCORE as OWLV2_MIN_SCORE

            args.min_score = OWLV2_MIN_SCORE
    if args.model == "florence2" and not args.task:
        from src.florence2 import DEFAULT_TASK

        args.task = DEFAULT_TASK

    data = json.loads(args.queries.read_text(encoding="utf-8"))
    images_root = args.images_root or Path(data["root"])
    if not images_root.is_absolute() and not images_root.exists():
        images_root = args.queries.parent / images_root
    queries = [q for q in data["queries"] if q["split"] == args.split]
    if args.limit:
        queries = queries[: args.limit]
    if not queries:
        sys.exit(f"Tidak ada query untuk split '{args.split}'.")
    text_key = "query_en" if args.lang == "en" else "query_idn"

    print(f"{len(queries)} query split={args.split} lang={args.lang}, gambar dari {images_root}")
    started = time.perf_counter()
    run, model_id, device, prompt_of = make_runner(args.model, args.min_score, args.task)
    print(f"Model {model_id} dimuat di {device} dalam {time.perf_counter() - started:.1f} s")

    # Warm-up satu kali agar inisialisasi CUDA tidak masuk ke latensi query pertama.
    first = Image.open(images_root / queries[0]["file_name"]).convert("RGB")
    run(first, queries[0][text_key])

    out, cache = [], {}
    for i, q in enumerate(queries, 1):
        if q["file_name"] not in cache:
            cache.clear()
            cache[q["file_name"]] = Image.open(images_root / q["file_name"]).convert("RGB")
        image = cache[q["file_name"]]
        t0 = time.perf_counter()
        boxes, scores = to_boxes_scores(run(image, q[text_key]))
        latency = (time.perf_counter() - t0) * 1000
        out.append(
            {
                "query_id": q["query_id"],
                "boxes": boxes,
                "scores": scores,
                "latency_ms": round(latency, 1),
            }
        )
        if i % CHECKPOINT_EVERY == 0:
            print(f"  {i}/{len(queries)}")
            save_json(out, args.out)
    save_json(out, args.out)

    latencies = [p["latency_ms"] for p in out]
    meta = {
        "model": model_id,
        "device": device,
        "split": args.split,
        "lang": args.lang,
        "n_queries": len(out),
        "min_score": args.min_score if args.model != "florence2" else None,
        "text_threshold": gd.TEXT_THRESHOLD if args.model == "gdino" else None,
        "florence2_task": args.task if args.model == "florence2" else None,
        "selection": "class prompt + spatial rules" if args.model == "gdino" else None,
        "prompt_example": {
            "query": queries[0][text_key],
            "prompt": prompt_of(queries[0][text_key]),
        },
        "latency_ms": {
            "mean": round(statistics.mean(latencies), 1),
            "median": round(statistics.median(latencies), 1),
            "min": min(latencies),
            "max": max(latencies),
        },
        "n_queries_with_box": sum(bool(p["boxes"]) for p in out),
        "python": platform.python_version(),
        "created_utc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    save_json(meta, args.out.with_suffix(".meta.json"))
    print(f"[OK] {len(out)} prediksi -> {args.out}")
    print(json.dumps(meta["latency_ms"]), f"device={device}")


if __name__ == "__main__":
    main()
