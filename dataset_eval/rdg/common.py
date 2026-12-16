"""Fungsi bersama: definisi kelas, operasi bounding box, baca/tulis JSON.

Konvensi box di seluruh proyek: [x1, y1, x2, y2] dalam piksel gambar asli
(x ke kanan, y ke bawah), x2 > x1 dan y2 > y1.
"""
from __future__ import annotations

import json
from pathlib import Path

# Kelas utama RDD2022 (Arya et al., 2022). Label lain di dataset lain
# dipetakan ke kode ini lewat --label-map (lihat README).
CLASSES = {
    "D00": {"en": "longitudinal crack", "idn": "retak memanjang"},
    "D10": {"en": "transverse crack", "idn": "retak melintang"},
    "D20": {"en": "alligator crack", "idn": "retak kulit buaya"},
    "D40": {"en": "pothole", "idn": "lubang"},
}

# Pemetaan default untuk nama label yang sering muncul di dataset publik lain.
DEFAULT_LABEL_MAP = {
    "D00": "D00", "D10": "D10", "D20": "D20", "D40": "D40",
    "pothole": "D40", "potholes": "D40", "lubang": "D40",
    "longitudinal crack": "D00", "longitudinal_crack": "D00",
    "transverse crack": "D10", "transverse_crack": "D10",
    "alligator crack": "D20", "alligator_crack": "D20",
}


def box_area(b) -> float:
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def iou(a, b) -> float:
    """Intersection over Union dua box [x1,y1,x2,y2]."""
    ix1, iy1 = max(a[0], b[0]), max(a[1], b[1])
    ix2, iy2 = min(a[2], b[2]), min(a[3], b[3])
    inter = max(0.0, ix2 - ix1) * max(0.0, iy2 - iy1)
    union = box_area(a) + box_area(b) - inter
    return inter / union if union > 0 else 0.0


def clip_box(b, w, h):
    x1, y1, x2, y2 = b
    return [max(0.0, min(x1, w)), max(0.0, min(y1, h)),
            max(0.0, min(x2, w)), max(0.0, min(y2, h))]


def size_bucket(b, w, h) -> str:
    """Ukuran relatif terhadap luas gambar (bukan piksel absolut seperti COCO),
    karena resolusi gambar antar negara di RDD2022 berbeda-beda."""
    r = box_area(b) / float(w * h)
    if r < 0.01:
        return "small (<1%)"
    if r < 0.05:
        return "medium (1-5%)"
    return "large (>5%)"


def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(obj, path):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, ensure_ascii=False, indent=2)
