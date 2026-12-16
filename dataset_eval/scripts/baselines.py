"""Langkah 6a — Baseline pembanding (supaya angka model punya konteks).

  random_box       box acak (ukuran 5–30% sisi gambar)               → batas bawah "asal tebak"
  center_prior     satu box tetap di tengah-bawah gambar (area jalan) → apakah model lebih baik
                   daripada "tebak posisi paling umum"?
  class_oracle     ambil ACAK salah satu box GT dengan kelas yang benar. Ini bukan model sungguhan
                   (pakai GT), tapi menunjukkan skor detektor sempurna yang TIDAK paham kata
                   posisi/ukuran. Kalau model ≈ class_oracle di query rel_position/size, artinya
                   model mengabaikan kata spasial.

    python scripts/baselines.py --queries work/queries.json --split test --out preds/
    # untuk val juga (kalau mau --tune-on):
    python scripts/baselines.py --queries work/queries.json --split val --out preds/
"""
from __future__ import annotations

import argparse
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import load_json, save_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--out", default="preds")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()
    rng = random.Random(args.seed)
    qs = [q for q in load_json(args.queries)["queries"] if q["split"] == args.split]

    rand, center, oracle = [], [], []
    for q in qs:
        W, H = q["width"], q["height"]
        bw, bh = rng.uniform(.05, .3) * W, rng.uniform(.05, .3) * H
        x, y = rng.uniform(0, W - bw), rng.uniform(0, H - bh)
        rand.append({"query_id": q["query_id"], "boxes": [[x, y, x + bw, y + bh]], "scores": [rng.random()]})
        center.append({"query_id": q["query_id"], "boxes": [[.35 * W, .6 * H, .65 * W, .85 * H]], "scores": [0.5]})
        cands = [o["bbox"] for o in q.get("other_boxes", []) if o["label"] == q["label"]]
        if q["bbox"]:
            cands.append(q["bbox"])
        oracle.append({"query_id": q["query_id"], "boxes": [rng.choice(cands)] if cands else [],
                       "scores": [1.0] if cands else []})
    out = Path(args.out)
    for name, p in (("random_box", rand), ("center_prior", center), ("class_oracle", oracle)):
        save_json(p, out / f"{name}_{args.split}.json")
    print(f"[OK] 3 baseline untuk {len(qs)} query {args.split} → {out}/")


if __name__ == "__main__":
    main()
