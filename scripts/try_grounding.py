"""Smoke test Grounding DINO pada foto lokal di samples_local/.

Menjalankan predict() untuk setiap (foto, kalimat), menyimpan gambar berkotak ke outputs/,
dan mencetak waktu inferensi. Untuk kalimat berbahasa Indonesia, script juga menjalankan
versi "mentah" (dinormalisasi tetapi tidak diterjemahkan) agar efek src/prompts.py terlihat.

    python scripts/try_grounding.py
    python scripts/try_grounding.py --queries "pothole" "lubang di jalan" --threshold 0.3

Output: outputs/try_grounding/<foto>__<mode>__<kalimat>.jpg, summary.csv, results.json.
Foto uji dan outputs/ tidak di-commit.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import statistics
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

import src.predict as gd  # noqa: E402
from src.prompts import normalize_query, prepare_query  # noqa: E402
from src.utils import draw_boxes, load_image  # noqa: E402

DEFAULT_QUERIES = ["pothole", "crack on the road", "lubang di jalan", "retak di jalan"]
IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp"}


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def run_raw(image, query: str, threshold: float) -> list[gd.Detection]:
    """Like predict(), but skips the Indonesian -> English term translation."""
    prompt = gd.to_grounding_dino_prompt(normalize_query(query))
    raw = gd._infer(image, prompt, threshold)
    dets = [
        gd.Detection(gd._clip_box(b, image.width, image.height), s, lab.strip() or prompt)
        for b, s, lab in raw
        if s >= threshold
    ]
    return sorted(dets, key=lambda d: d.score, reverse=True)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--samples", type=Path, default=ROOT / "samples_local")
    ap.add_argument("--out", type=Path, default=ROOT / "outputs" / "try_grounding")
    ap.add_argument("--queries", nargs="+", default=DEFAULT_QUERIES)
    ap.add_argument("--threshold", type=float, default=gd.DEFAULT_SCORE_THRESHOLD)
    args = ap.parse_args()

    images = sorted(p for p in args.samples.iterdir() if p.suffix.lower() in IMAGE_EXTS)
    if not images:
        sys.exit(f"Tidak ada foto di {args.samples}")
    args.out.mkdir(parents=True, exist_ok=True)

    t0 = time.perf_counter()
    device = gd.model_device()
    first = load_image(images[0])
    gd.predict(first, args.queries[0], args.threshold)  # warm-up, tidak dihitung
    print(f"Load model + warm-up: {time.perf_counter() - t0:.1f} s, device={device}")

    rows, results, times = [], [], []
    for path in images:
        image = load_image(path)
        for query in args.queries:
            translated = prepare_query(query)
            modes = [("terjemahan", lambda q=query, im=image: gd.predict(im, q, args.threshold))]
            if translated != normalize_query(query):
                modes.append(("mentah", lambda q=query, im=image: run_raw(im, q, args.threshold)))
            for mode, fn in modes:
                start = time.perf_counter()
                dets = fn()
                ms = (time.perf_counter() - start) * 1000
                times.append(ms)
                prompt = gd.to_grounding_dino_prompt(
                    translated if mode == "terjemahan" else normalize_query(query)
                )
                draw_boxes(image, [(d.box, f"{d.label} {d.score:.2f}") for d in dets]).save(
                    args.out / f"{path.stem}__{mode}__{slug(query)}.jpg", quality=90
                )
                top = f"{dets[0].score:.3f}" if dets else ""
                rows.append(
                    {
                        "foto": path.name,
                        "kalimat": query,
                        "mode": mode,
                        "prompt": prompt,
                        "jumlah_box": len(dets),
                        "skor_tertinggi": top,
                        "ms": round(ms, 1),
                    }
                )
                results.append(
                    {
                        **rows[-1],
                        "detections": [
                            {
                                "box": [round(v, 1) for v in d.box],
                                "score": round(d.score, 4),
                                "label": d.label,
                            }
                            for d in dets
                        ],
                    }
                )
                print(
                    f"{path.name:16s} {mode:10s} {prompt!r:26s} box={len(dets):2d} "
                    f"top={top or '-':6s} {ms:7.1f} ms"
                )

    with open(args.out / "summary.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
    (args.out / "results.json").write_text(
        json.dumps(results, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(
        f"\nModel {gd.MODEL_ID} | device {device} | score_threshold {args.threshold} "
        f"| text_threshold {gd.TEXT_THRESHOLD}"
    )
    print(
        f"Latensi per panggilan predict (n={len(times)}): rata-rata "
        f"{statistics.mean(times):.1f} ms, median {statistics.median(times):.1f} ms, "
        f"min {min(times):.1f}, max {max(times):.1f}"
    )


if __name__ == "__main__":
    main()
