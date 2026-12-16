"""Langkah 1b — Gabungkan beberapa annotations.json (mis. India VOC + Indonesia YOLO)
jadi satu, dengan penanda sumber per gambar.

Tiap hasil convert_dataset.py punya file_name relatif terhadap root masing-masing.
Script ini membuat semua file_name relatif ke SATU root bersama (--data-root, mis. "data"),
menyimpan root itu sebagai path RELATIF (jalankan script dari folder proyek, atau pakai
--images-root di evaluate.py bila gambar ada di tempat lain, mis. Colab), mengisi `source`
sesuai nama yang kamu beri, dan menomori ulang image_id.

    python scripts/merge_annotations.py --data-root data --out work/annotations.json \
        --inputs india=work/ann_india.json indonesia=work/ann_indonesia.json
"""
from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import CLASSES, load_json, save_json  # noqa: E402


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--inputs", nargs="+", required=True, help="nama=path.json (nama jadi nilai `source`)")
    ap.add_argument("--data-root", required=True, help="folder induk bersama semua dataset")
    ap.add_argument("--out", default="work/annotations.json")
    args = ap.parse_args()

    data_root = Path(args.data_root).resolve()
    images, dropped, k, missing = [], {}, 0, 0
    for item in args.inputs:
        if "=" not in item:
            sys.exit(f"format --inputs harus nama=path, dapat: {item}")
        name, path = item.split("=", 1)
        d = load_json(path)
        rel = os.path.relpath(Path(d["root"]).resolve(), data_root)
        if rel.startswith(".."):
            sys.exit(f"{name}: root {d['root']} berada di luar --data-root {data_root}")
        for img in d["images"]:
            fn = (Path(rel) / img["file_name"]).as_posix() if rel != "." else img["file_name"]
            if not (data_root / fn).is_file():
                missing += 1
            images.append({**img, "image_id": f"img{k:06d}", "file_name": fn, "source": name})
            k += 1
        for reason, n in d.get("dropped", {}).items():
            dropped[f"{name}:{reason}"] = n
        print(f"  {name:10s}: {len(d['images'])} gambar, {sum(len(i['boxes']) for i in d['images'])} box")

    save_json({"root": args.data_root, "classes": CLASSES, "images": images, "dropped": dropped}, args.out)
    print(f"[OK] {len(images)} gambar gabungan → {args.out}  (root = '{args.data_root}')")
    if missing:
        print(f"  [!] {missing} file gambar tidak ditemukan di {data_root}")


if __name__ == "__main__":
    main()
