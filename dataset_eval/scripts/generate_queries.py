"""Langkah 3 — Bangkitkan referring expression (query teks) dari box deteksi.

Dataset deteksi (RDD2022 dll.) hanya punya (gambar, box, kelas). Visual grounding
butuh (gambar, KALIMAT, box target). Script ini membuat kalimat dari template,
dengan satu aturan utama: SETIAP QUERY HARUS MERUJUK TEPAT SATU BOX.
Kalau sebuah kalimat bisa cocok ke 2 box, query itu tidak dibuat.

Tipe query:
  class        "the pothole"                 → hanya jika kelas itu cuma 1 di gambar
  abs_position "the pothole on the left side" → ada >1 box sekelas; posisi (sepertiga
                                                kiri/tengah/kanan) jadi pembeda
  rel_position "the leftmost pothole"         → ada >1 box sekelas; selisih posisi jelas
  distance     "the pothole closest to the camera" (y2 terbesar = paling dekat kamera)
  size         "the largest pothole"          → rasio luas ke kandidat berikutnya ≥ 1.5
  absent       "the pothole" padahal tidak ada lubang → target = null; model
               seharusnya TIDAK mengembalikan box (uji error handling)

Tipe posisi/jarak/ukuran sengaja hanya dibuat saat ada >1 box sekelas, supaya
informasi spasial benar-benar DIPERLUKAN (kalau kelasnya cuma satu, model bisa benar
tanpa paham kata "left").

    python scripts/generate_queries.py --ann work/annotations_split.json --out work/queries.json \
        --max-per-image 3 --absent-ratio 0.1 --seed 42
"""
from __future__ import annotations

import argparse
import random
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import CLASSES, box_area, load_json, save_json  # noqa: E402

# Ambang pembeda (relatif ke ukuran gambar) — supaya query tidak ambigu di batas.
BORDER_MARGIN = 0.04   # jarak minimal pusat box ke garis sepertiga
REL_GAP = 0.08         # selisih minimal posisi-x box paling kiri/kanan dgn berikutnya
DIST_GAP = 0.06        # selisih minimal y2 utk paling dekat/jauh
SIZE_RATIO = 1.5       # rasio luas minimal utk terbesar/terkecil

T = {  # (template EN, template ID); {c} = nama kelas
    "class": [("the {c}", "{c} di jalan"), ("the {c} on the road surface", "{c} pada permukaan jalan")],
    "abs_left": [("the {c} on the left side of the image", "{c} di sisi kiri gambar")],
    "abs_center": [("the {c} in the middle of the image", "{c} di bagian tengah gambar")],
    "abs_right": [("the {c} on the right side of the image", "{c} di sisi kanan gambar")],
    "rel_left": [("the leftmost {c}", "{c} yang paling kiri")],
    "rel_right": [("the rightmost {c}", "{c} yang paling kanan")],
    "near": [("the {c} closest to the camera", "{c} yang paling dekat dengan kamera"),
             ("the nearest {c}", "{c} yang paling dekat")],
    "far": [("the {c} farthest from the camera", "{c} yang paling jauh dari kamera")],
    "large": [("the largest {c}", "{c} yang paling besar"), ("the biggest {c}", "{c} terbesar")],
    "small": [("the smallest {c}", "{c} yang paling kecil")],
}


def cx(b):
    return (b[0] + b[2]) / 2


def candidates_for(img, rng):
    """Semua query unik yang mungkin untuk satu gambar → list (type, key, target_box)."""
    W, H = img["width"], img["height"]
    out = []
    for t in img["boxes"]:
        same = [b for b in img["boxes"] if b["label"] == t["label"] and b is not t]
        tb = t["bbox"]
        if not same:
            out.append(("class", "class", t))
            continue
        # --- posisi absolut (sepertiga gambar)
        x = cx(tb) / W
        bucket = "abs_left" if x < 1 / 3 else "abs_center" if x < 2 / 3 else "abs_right"
        margin = min(abs(x - 1 / 3), abs(x - 2 / 3))

        def bucket_of(b):
            v = cx(b["bbox"]) / W
            return "abs_left" if v < 1 / 3 else "abs_center" if v < 2 / 3 else "abs_right"

        if margin >= BORDER_MARGIN and all(bucket_of(b) != bucket for b in same):
            out.append(("abs_position", bucket, t))
        # --- posisi relatif
        xs = sorted(cx(b["bbox"]) for b in same)
        if cx(tb) < xs[0] and (xs[0] - cx(tb)) / W >= REL_GAP:
            out.append(("rel_position", "rel_left", t))
        if cx(tb) > xs[-1] and (cx(tb) - xs[-1]) / W >= REL_GAP:
            out.append(("rel_position", "rel_right", t))
        # --- jarak ke kamera (dashcam: makin bawah = makin dekat)
        ys = sorted(b["bbox"][3] for b in same)
        if tb[3] > ys[-1] and (tb[3] - ys[-1]) / H >= DIST_GAP:
            out.append(("distance", "near", t))
        if tb[3] < ys[0] and (ys[0] - tb[3]) / H >= DIST_GAP:
            out.append(("distance", "far", t))
        # --- ukuran
        areas = sorted(box_area(b["bbox"]) for b in same)
        a = box_area(tb)
        if a >= SIZE_RATIO * areas[-1]:
            out.append(("size", "large", t))
        if areas[0] >= SIZE_RATIO * a:
            out.append(("size", "small", t))
    return out


def pick_diverse(cands, k, rng):
    """Ambil ≤k query, diusahakan beda tipe & beda target box."""
    rng.shuffle(cands)
    chosen, used_types, used_boxes = [], Counter(), Counter()
    for _ in range(k):
        if not cands:
            break
        cands.sort(key=lambda c: (used_types[c[0]], used_boxes[id(c[2])]))
        c = cands.pop(0)
        chosen.append(c)
        used_types[c[0]] += 1
        used_boxes[id(c[2])] += 1
    return chosen


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ann", required=True, help="annotations_split.json")
    ap.add_argument("--out", default="work/queries.json")
    ap.add_argument("--max-per-image", type=int, default=3)
    ap.add_argument("--absent-ratio", type=float, default=0.1,
                    help="proporsi gambar yg diberi 1 query 'absent' (kelas yg tidak ada)")
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    data = load_json(args.ann)
    rng = random.Random(args.seed)
    queries = []
    for img in data["images"]:
        chosen = pick_diverse(candidates_for(img, rng), args.max_per_image, rng)
        present = {b["label"] for b in img["boxes"]}
        absent_cls = [c for c in CLASSES if c not in present]
        if absent_cls and rng.random() < args.absent_ratio:
            chosen.append(("absent", "class", None, rng.choice(absent_cls)))
        for n, c in enumerate(chosen):
            qtype, key, target = c[0], c[1], c[2]
            label = target["label"] if target else c[3]
            en, idn = rng.choice(T[key])
            names = CLASSES[label]
            queries.append({
                "query_id": f"{img['image_id']}_q{n}",
                "image_id": img["image_id"],
                "file_name": img["file_name"],
                "width": img["width"], "height": img["height"],
                "source": img["source"], "split": img.get("split", "test"),
                "query_type": qtype, "label": label,
                "query_en": en.format(c=names["en"]),
                "query_idn": idn.format(c=names["idn"]).capitalize(),
                "target_box_id": target["box_id"] if target else None,
                "bbox": target["bbox"] if target else None,
                # box lain di gambar → dipakai evaluate.py utk deteksi "wrong_instance"
                "other_boxes": [{"label": b["label"], "bbox": b["bbox"]}
                                for b in img["boxes"] if b is not target],
                "origin": "template",
            })

    save_json({"root": data.get("root", ""), "queries": queries}, args.out)
    by = Counter((q["split"], q["query_type"]) for q in queries)
    print(f"[OK] {len(queries)} query → {args.out}")
    for s in ("train", "val", "test"):
        row = {t: n for (sp, t), n in sorted(by.items()) if sp == s}
        if row:
            print(f"     {s:5s}:", row)


if __name__ == "__main__":
    main()
