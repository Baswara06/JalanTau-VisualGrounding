"""Langkah 1 — Konversi anotasi deteksi (Pascal VOC XML atau YOLO txt) ke format
gabungan `annotations.json`.

Contoh (RDD2022, format VOC):
    python scripts/convert_dataset.py --format voc --root data/RDD2022 --out work/annotations.json

Contoh (dataset YOLO, mis. RoadHole / pothole dataset Roboflow):
    python scripts/convert_dataset.py --format yolo --root data/roadhole \
        --class-names pothole --out work/annotations.json

Output:
{
  "classes": {...},
  "images": [{"image_id", "file_name" (relatif thd --root), "width", "height",
              "source", "boxes": [{"box_id", "label", "bbox": [x1,y1,x2,y2]}]}],
  "dropped": {...statistik box/gambar yang dibuang beserta alasannya...}
}
"""
from __future__ import annotations

import argparse
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import CLASSES, DEFAULT_LABEL_MAP, clip_box, load_json, save_json  # noqa: E402

IMG_EXT = {".jpg", ".jpeg", ".png", ".bmp"}


def image_size(path: Path):
    from PIL import Image
    with Image.open(path) as im:
        return im.size  # (w, h)


def find_image(xml_path: Path, filename_tag: str | None) -> Path | None:
    """Cari file gambar pasangan XML. RDD2022: .../train/annotations/xmls/x.xml
    ↔ .../train/images/x.jpg. Juga cek folder yang sama."""
    stem = xml_path.stem
    candidates = []
    for d in (xml_path.parent, xml_path.parent.parent.parent / "images", xml_path.parent.parent / "images"):
        if filename_tag:
            candidates.append(d / filename_tag)
        candidates += [d / f"{stem}{e}" for e in IMG_EXT]
    for c in candidates:
        if c.is_file():
            return c
    return None


def source_of(path: Path, root: Path) -> str:
    """Asal gambar = folder pertama di bawah root (di RDD2022 = nama negara)."""
    rel = path.relative_to(root).parts
    return rel[0] if len(rel) > 1 else root.name


def parse_voc(root: Path, drop: Counter):
    images = []
    for xml_path in sorted(root.rglob("*.xml")):
        try:
            tree = ET.parse(xml_path).getroot()
        except ET.ParseError:
            drop["xml_rusak"] += 1
            continue
        img_path = find_image(xml_path, tree.findtext("filename"))
        if img_path is None:
            drop["gambar_tidak_ketemu"] += 1
            continue
        w, h = image_size(img_path)  # ukuran asli, jangan percaya tag <size>
        boxes = []
        for obj in tree.findall("object"):
            raw = (obj.findtext("name") or "").strip()
            bb = obj.find("bndbox")
            if bb is None:
                drop["box_tanpa_koordinat"] += 1
                continue
            b = [float(bb.findtext(k)) for k in ("xmin", "ymin", "xmax", "ymax")]
            boxes.append((raw, b))
        images.append((img_path, w, h, boxes))
    return images


def parse_yolo(root: Path, class_names, drop: Counter):
    images = []
    for img_path in sorted(p for p in root.rglob("*") if p.suffix.lower() in IMG_EXT):
        # konvensi YOLO: .../images/x.jpg ↔ .../labels/x.txt
        parts = list(img_path.parts)
        if "images" in parts:
            i = len(parts) - 1 - parts[::-1].index("images")
            parts[i] = "labels"
        lbl = Path(*parts).with_suffix(".txt")
        if not lbl.is_file():
            lbl = img_path.with_suffix(".txt")
        if not lbl.is_file():
            drop["label_txt_tidak_ada"] += 1
            continue
        w, h = image_size(img_path)
        boxes = []
        for line in lbl.read_text().splitlines():
            t = line.split()
            if len(t) < 5:
                continue
            if len(t) > 5:  # format polygon/segmentasi → skip
                drop["baris_polygon"] += 1
                continue
            c, cx, cy, bw, bh = int(t[0]), *map(float, t[1:5])
            if c >= len(class_names):
                drop["class_id_di_luar_daftar"] += 1
                continue
            boxes.append((class_names[c], [(cx - bw / 2) * w, (cy - bh / 2) * h,
                                           (cx + bw / 2) * w, (cy + bh / 2) * h]))
        images.append((img_path, w, h, boxes))
    return images


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--format", choices=["voc", "yolo"], required=True)
    ap.add_argument("--root", required=True, help="folder dataset")
    ap.add_argument("--out", default="work/annotations.json")
    ap.add_argument("--class-names", nargs="*", default=[], help="(YOLO) nama kelas sesuai urutan id")
    ap.add_argument("--label-map", help="JSON {label_asli: D00/D10/D20/D40} tambahan")
    ap.add_argument("--min-side", type=float, default=8, help="buang box dgn sisi < N piksel")
    ap.add_argument("--min-area-ratio", type=float, default=0.0005,
                    help="buang box yg luasnya < rasio ini thd gambar (terlalu kecil utk di-grounding)")
    ap.add_argument("--keep-empty", action="store_true",
                    help="simpan gambar tanpa kerusakan (berguna utk query 'absent')")
    args = ap.parse_args()

    root = Path(args.root).resolve()
    label_map = dict(DEFAULT_LABEL_MAP)
    if args.label_map:
        label_map.update(load_json(args.label_map))

    drop = Counter()
    raw = parse_voc(root, drop) if args.format == "voc" else parse_yolo(root, args.class_names, drop)

    images, kept_labels = [], Counter()
    for k, (img_path, w, h, boxes) in enumerate(raw):
        out_boxes = []
        for raw_label, b in boxes:
            code = label_map.get(raw_label) or label_map.get(raw_label.lower())
            if code not in CLASSES:
                drop[f"label_lain:{raw_label}"] += 1
                continue
            b = clip_box(b, w, h)
            bw, bh = b[2] - b[0], b[3] - b[1]
            if bw < args.min_side or bh < args.min_side:
                drop["box_terlalu_kecil_sisi"] += 1
                continue
            if bw * bh / (w * h) < args.min_area_ratio:
                drop["box_terlalu_kecil_luas"] += 1
                continue
            out_boxes.append({"box_id": len(out_boxes), "label": code, "bbox": [round(v, 1) for v in b]})
            kept_labels[code] += 1
        if not out_boxes and not args.keep_empty:
            drop["gambar_tanpa_box_valid"] += 1
            continue
        images.append({
            "image_id": f"img{k:06d}",
            "file_name": img_path.relative_to(root).as_posix(),
            "width": w, "height": h,
            "source": source_of(img_path, root),
            "boxes": out_boxes,
        })

    save_json({"root": str(root), "classes": CLASSES, "images": images,
               "dropped": dict(sorted(drop.items()))}, args.out)
    print(f"[OK] {len(images)} gambar, {sum(kept_labels.values())} box → {args.out}")
    print("     per kelas:", dict(sorted(kept_labels.items())))
    if drop:
        print("     dibuang :", dict(sorted(drop.items())))


if __name__ == "__main__":
    main()
