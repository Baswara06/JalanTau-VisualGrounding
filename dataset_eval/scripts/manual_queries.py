"""Langkah 4 (opsional, tapi DISARANKAN) — Query tulisan manusia untuk test set.

Query template itu kaku. Untuk mengukur performa di kalimat yang natural
(seperti yang diketik petugas Dinas PU), tiap anggota menulis sendiri ±30–50 query.

(a) Buat lembar kerja: gambar test diberi nomor box + CSV kosong
    python scripts/manual_queries.py sheet --ann work/annotations_split.json \
        --out work/manual_sheet --n-images 60 --seed 7

(b) Isi kolom query_en / query_idn / annotator di work/manual_sheet/manual_queries.csv
    (lihat ANNOTATION_PROTOCOL.md), lalu gabungkan ke queries.json:
    python scripts/manual_queries.py import --csv work/manual_sheet/manual_queries.csv \
        --ann work/annotations_split.json --queries work/queries.json
"""
from __future__ import annotations

import argparse
import csv
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import CLASSES, load_json, save_json  # noqa: E402

COLORS = {"D00": (255, 170, 0), "D10": (0, 200, 255), "D20": (200, 0, 255), "D40": (255, 40, 40)}
FIELDS = ["image_id", "sheet_image", "box_id", "label", "label_en",
          "query_en", "query_idn", "annotator", "catatan"]


def cmd_sheet(args):
    from PIL import Image, ImageDraw, ImageFont
    data = load_json(args.ann)
    root = Path(data["root"])
    test = [i for i in data["images"] if i.get("split") == "test" and i["boxes"]]
    random.Random(args.seed).shuffle(test)
    test = test[: args.n_images]
    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 28)
    except OSError:
        font = ImageFont.load_default()
    rows = []
    for img in test:
        im = Image.open(root / img["file_name"]).convert("RGB")
        d = ImageDraw.Draw(im)
        for b in img["boxes"]:
            x1, y1, x2, y2 = b["bbox"]
            col = COLORS[b["label"]]
            d.rectangle([x1, y1, x2, y2], outline=col, width=4)
            tag = f"#{b['box_id']} {b['label']}"
            tx1, ty1, tx2, ty2 = d.textbbox((0, 0), tag, font=font)
            top = max(0, y1 - (ty2 - ty1) - 10)
            d.rectangle([x1, top, x1 + (tx2 - tx1) + 10, top + (ty2 - ty1) + 10], fill=col)
            d.text((x1 + 5, top + 5 - ty1), tag, fill=(0, 0, 0), font=font)
            rows.append({"image_id": img["image_id"], "sheet_image": f"images/{img['image_id']}.jpg",
                         "box_id": b["box_id"], "label": b["label"],
                         "label_en": CLASSES[b["label"]]["en"],
                         "query_en": "", "query_idn": "", "annotator": "", "catatan": ""})
        im.save(out / "images" / f"{img['image_id']}.jpg", quality=90)
    with open(out / "manual_queries.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    print(f"[OK] {len(test)} gambar, {len(rows)} baris box → {out}/manual_queries.csv")
    print("     Isi query HANYA untuk box yang bisa dideskripsikan secara unik; baris lain biarkan kosong.")


def cmd_import(args):
    data = load_json(args.ann)
    imgs = {i["image_id"]: i for i in data["images"]}
    qdata = load_json(args.queries)
    qdata["queries"] = [q for q in qdata["queries"] if q["origin"] != "manual"]  # idempoten
    n_ok, problems = 0, []
    with open(args.csv, encoding="utf-8-sig") as f:
        for line_no, r in enumerate(csv.DictReader(f), start=2):
            en, idn = (r.get("query_en") or "").strip(), (r.get("query_idn") or "").strip()
            if not en and not idn:
                continue
            img = imgs.get(r["image_id"])
            if img is None:
                problems.append(f"baris {line_no}: image_id {r['image_id']} tidak ada")
                continue
            box = next((b for b in img["boxes"] if str(b["box_id"]) == str(r["box_id"]).strip()), None)
            if box is None:
                problems.append(f"baris {line_no}: box_id {r['box_id']} tidak ada di {r['image_id']}")
                continue
            if not en:
                problems.append(f"baris {line_no}: query_en kosong (model grounding butuh EN) — dilewati")
                continue
            if not (r.get("annotator") or "").strip():
                problems.append(f"baris {line_no}: kolom annotator kosong (tetap diimpor)")
            qdata["queries"].append({
                "query_id": f"{img['image_id']}_m{box['box_id']}_{line_no}",
                "image_id": img["image_id"], "file_name": img["file_name"],
                "width": img["width"], "height": img["height"],
                "source": img["source"], "split": img.get("split", "test"),
                "query_type": "manual", "label": box["label"],
                "query_en": en, "query_idn": idn,
                "target_box_id": box["box_id"], "bbox": box["bbox"],
                "other_boxes": [{"label": b["label"], "bbox": b["bbox"]} for b in img["boxes"] if b is not box],
                "origin": "manual", "annotator": (r.get("annotator") or "").strip(),
            })
            n_ok += 1
    save_json(qdata, args.queries)
    print(f"[OK] {n_ok} query manual digabung ke {args.queries}")
    for p in problems:
        print("  [!]", p)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("sheet")
    s.add_argument("--ann", required=True)
    s.add_argument("--out", default="work/manual_sheet")
    s.add_argument("--n-images", type=int, default=60)
    s.add_argument("--seed", type=int, default=7)
    i = sub.add_parser("import")
    i.add_argument("--csv", required=True)
    i.add_argument("--ann", required=True)
    i.add_argument("--queries", required=True)
    args = ap.parse_args()
    cmd_sheet(args) if args.cmd == "sheet" else cmd_import(args)


if __name__ == "__main__":
    main()
