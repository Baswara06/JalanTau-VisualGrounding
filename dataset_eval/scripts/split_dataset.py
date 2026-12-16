"""Langkah 2 — Bagi gambar ke train/val/test PER GAMBAR (bukan per query),
supaya query dari gambar yang sama tidak bocor antar split.

Stratifikasi: (source/negara, kelas dominan di gambar) agar proporsi negara
dan kelas kerusakan mirip di tiap split.

    python scripts/split_dataset.py --ann work/annotations.json --out work/annotations_split.json \
        --ratios 0.7 0.15 0.15 --max-images 2000 --seed 42

--max-images: RDD2022 punya ~47 ribu gambar; untuk eksperimen zero-shot model grounding
cukup ambil subset (mis. 2000) supaya inference muat di Colab. Subset diambil acak
terstratifikasi juga.
"""
from __future__ import annotations

import argparse
import random
import sys
from collections import Counter, defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import load_json, save_json  # noqa: E402


def stratum(img) -> str:
    labels = Counter(b["label"] for b in img["boxes"])
    dom = labels.most_common(1)[0][0] if labels else "empty"
    return f"{img['source']}|{dom}"


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ann", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ratios", nargs=3, type=float, default=[0.7, 0.15, 0.15], metavar=("TRAIN", "VAL", "TEST"))
    ap.add_argument("--max-images", type=int, default=0, help="0 = pakai semua")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()
    if abs(sum(args.ratios) - 1) > 1e-6:
        sys.exit("ratios harus berjumlah 1")

    data = load_json(args.ann)
    rng = random.Random(args.seed)
    groups = defaultdict(list)
    for img in data["images"]:
        groups[stratum(img)].append(img)

    n_total = len(data["images"])
    keep_frac = min(1.0, args.max_images / n_total) if args.max_images else 1.0
    selected = []
    for key in sorted(groups):
        g = groups[key]
        rng.shuffle(g)
        n_keep = max(1, round(len(g) * keep_frac))
        g = g[:n_keep]
        # test & val dihitung dulu (min. 1 jika stratum ≥3) supaya pembulatan
        # tidak menghabiskan jatah test; sisanya train.
        if len(g) < 3:  # stratum kecil: prioritaskan test supaya tiap kondisi teruji
            n_tr, n_va = 0, 0
        else:
            n_te = max(1, round(len(g) * args.ratios[2]))
            n_va = max(1, round(len(g) * args.ratios[1])) if args.ratios[1] > 0 else 0
            n_tr = max(0, len(g) - n_te - n_va)
        for i, img in enumerate(g):
            img["split"] = "train" if i < n_tr else "val" if i < n_tr + n_va else "test"
        selected += g

    selected.sort(key=lambda x: x["image_id"])
    data["images"] = selected
    data["split_info"] = {"seed": args.seed, "ratios": args.ratios, "max_images": args.max_images}
    save_json(data, args.out)
    c = Counter(i["split"] for i in selected)
    print(f"[OK] {len(selected)} gambar → {args.out}  ", dict(sorted(c.items())))


if __name__ == "__main__":
    main()
