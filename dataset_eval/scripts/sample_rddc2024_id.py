"""Langkah 0b — Ambil subset dari zip RDDC2024-ID (dataset kerusakan jalan Indonesia,
Endurance Challenge Indonesia, github.com/endurancechallengeindonesia/RDDC2024-ID)
TANPA mengekstrak seluruh zip (3,7 GB).

Zip aslinya punya: "RDDC 2024_image/<id>.jpg|png", "RDDC 2024_label/<id>.txt" (YOLO),
"RDDC 2024_label/classes.txt" (urutan: longitudinal, lateral, alligator, pothole, others).
Hasil: <out>/images/rddc_<id>.<ext>, <out>/labels/rddc_<id>.txt, <out>/classes.txt,
<out>/selection.json (daftar id terpilih, supaya sampel bisa diaudit/diulang).

Pemilihan (seed tetap):
  - hanya gambar yang punya >=1 box kelas utama (id 0-3); kelas 4 "others" tidak dipakai
  - --frac-spatial (default 0.7) dari sampel diambil dari gambar yang punya >=2 box SEKELAS,
    karena hanya gambar seperti itu yang bisa menghasilkan query posisi/ukuran/jarak.
    Sisanya dari gambar lain (tipe query 'class' dan 'absent').

    python scripts/sample_rddc2024_id.py --zip "Road Data Driven Challenge 2024.zip" \
        --out data/indonesia --n 300
"""
from __future__ import annotations

import argparse
import collections
import json
import random
import sys
import zipfile
from pathlib import Path

MAIN = {0, 1, 2, 3}
IMG_EXT = (".jpg", ".jpeg", ".png")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--zip", required=True)
    ap.add_argument("--out", default="data/indonesia")
    ap.add_argument("--n", type=int, default=300)
    ap.add_argument("--frac-spatial", type=float, default=0.7)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--image-prefix", default="RDDC 2024_image/")
    ap.add_argument("--label-prefix", default="RDDC 2024_label/")
    args = ap.parse_args()

    z = zipfile.ZipFile(args.zip)
    imgs, lbls, dup = {}, {}, 0
    for n in z.namelist():
        stem = Path(n).stem
        if n.startswith(args.image_prefix) and n.lower().endswith(IMG_EXT):
            dup += stem in imgs
            imgs[stem] = n
        elif n.startswith(args.label_prefix) and n.endswith(".txt") and Path(n).name != "classes.txt":
            lbls[stem] = n
    if not imgs or not lbls:
        sys.exit("Folder gambar/label tidak ketemu di zip. Cek --image-prefix / --label-prefix.")

    spatial, other = [], []
    for stem in sorted(lbls):
        if stem not in imgs:
            continue
        cls = []
        for line in z.read(lbls[stem]).decode().splitlines():
            t = line.split()
            if len(t) == 5 and t[0].isdigit():
                cls.append(int(t[0]))
        c = collections.Counter(x for x in cls if x in MAIN)
        if not c:
            continue
        (spatial if max(c.values()) >= 2 else other).append(stem)

    rng = random.Random(args.seed)
    rng.shuffle(spatial)
    rng.shuffle(other)
    k1 = min(round(args.n * args.frac_spatial), len(spatial))
    k2 = min(args.n - k1, len(other))
    chosen = spatial[:k1] + other[:k2]
    if len(chosen) < args.n:  # kolam 'other' habis → tambah dari kolam spatial
        chosen += spatial[k1:k1 + args.n - len(chosen)]
    chosen.sort(key=lambda s: (len(s), s))

    out = Path(args.out)
    (out / "images").mkdir(parents=True, exist_ok=True)
    (out / "labels").mkdir(parents=True, exist_ok=True)
    for stem in chosen:
        ext = Path(imgs[stem]).suffix.lower()
        (out / "images" / f"rddc_{stem}{ext}").write_bytes(z.read(imgs[stem]))
        (out / "labels" / f"rddc_{stem}.txt").write_bytes(z.read(lbls[stem]))
    cfile = args.label_prefix + "classes.txt"
    if cfile in z.namelist():
        (out / "classes.txt").write_bytes(z.read(cfile))
    (out / "selection.json").write_text(json.dumps(
        {"zip": Path(args.zip).name, "seed": args.seed, "n": len(chosen), "frac_spatial": args.frac_spatial,
         "pool_spatial": len(spatial), "pool_other": len(other), "ids": chosen}, indent=1), encoding="utf-8")
    print(f"[OK] {len(chosen)} gambar → {out}  (kolam: {len(spatial)} gambar >=2 box sekelas, {len(other)} lainnya)")
    if dup:
        print(f"  [!] {dup} id gambar ganda (jpg+png sama id); yang terakhir dipakai")


if __name__ == "__main__":
    main()
