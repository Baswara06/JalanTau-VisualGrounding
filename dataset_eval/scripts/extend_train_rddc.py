"""Tambah data latih detektor dari zip RDDC2024-ID tanpa membocorkan val/test.

Semua citra berlabel yang belum dipakai disaring berurutan:
  1. buang citra yang sudah ada di annotations.json (split mana pun);
  2. buang citra yang mirip citra val/test: kemiripan kosinus fitur ResNet-18 (grid 3x3) > --max-sim,
     atau jarak dHash 256 bit <= --min-hash. Frame dataset ini diambil dari video, jadi lokasi yang sama
     bisa muncul berkali-kali dengan nomor file berbeda;
  3. buang citra yang nyaris sama satu sama lain (kemiripan > --dedup-sim);
  4. pakai filter box yang sama dengan convert_dataset.py (sisi >= 8 px, luas >= 0,05% citra).
Citra train lama (dari export_yolo.py) ikut dipakai, dan citra India diulang --repeat-india kali supaya
tidak tenggelam oleh data Indonesia. Val tetap memakai folder val lama.

  python dataset_eval/scripts/extend_train_rddc.py --zip "Road Data Driven Challenge 2024.zip" \
      --ann data/annotations/annotations.json --base yolo_export_v2 --out yolo_export_v3
"""
import argparse, io, json, threading, zipfile
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

NAMES = ["D00", "D10", "D20", "D40"]  # urutan classes.txt RDDC: longitudinal, lateral, alligator, pothole, others
MAX_SIDE = 960


def features(open_image, ids):
    """Fitur ResNet-18 ternormalisasi dan dHash untuk tiap id."""
    import torch
    from torchvision.models import ResNet18_Weights, resnet18

    net = resnet18(weights=ResNet18_Weights.IMAGENET1K_V1).eval()
    net = torch.nn.Sequential(*list(net.children())[:-2], torch.nn.AdaptiveAvgPool2d(3), torch.nn.Flatten())
    mean, std = np.array([.485, .456, .406]), np.array([.229, .224, .225])

    def load(i):
        im = open_image(i)
        g = np.asarray(im.convert("L").resize((17, 16), Image.BILINEAR), float)
        x = (np.asarray(im.resize((224, 224), Image.BILINEAR)) / 255 - mean) / std
        return x.transpose(2, 0, 1).astype(np.float32), (g[:, 1:] > g[:, :-1]).ravel()

    emb, hashes = [], []
    with ThreadPoolExecutor(8) as ex, torch.inference_mode():
        for k in range(0, len(ids), 64):
            xs, hs = zip(*ex.map(load, ids[k:k + 64]))
            emb.append(net(torch.from_numpy(np.stack(xs))).numpy())
            hashes += hs
    emb = np.concatenate(emb)
    emb -= emb.mean(0)
    return emb / np.linalg.norm(emb, axis=1, keepdims=True), np.array(hashes)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--zip", required=True)
    ap.add_argument("--ann", required=True)
    ap.add_argument("--base", required=True, type=Path, help="hasil export_yolo.py")
    ap.add_argument("--out", required=True, type=Path)
    ap.add_argument("--max-sim", type=float, default=0.60)
    ap.add_argument("--min-hash", type=int, default=75)
    ap.add_argument("--dedup-sim", type=float, default=0.85)
    ap.add_argument("--repeat-india", type=int, default=4)
    a = ap.parse_args()
    if a.out.exists():
        raise SystemExit(f"{a.out} sudah ada; pakai folder baru.")

    z, loc = zipfile.ZipFile(a.zip), threading.local()
    stem = lambda n: n.split("/")[-1].rsplit(".", 1)[0]
    img = {stem(n): n for n in z.namelist() if "_image/" in n and n.lower().endswith((".jpg", ".jpeg", ".png"))}
    lab = {stem(n): n for n in z.namelist() if "_label/" in n and n.endswith(".txt") and stem(n) != "classes"}
    ids = sorted(set(img) & set(lab))
    pos = {i: k for k, i in enumerate(ids)}

    def open_image(i):
        if not hasattr(loc, "z"):
            loc.z = zipfile.ZipFile(a.zip)
        return Image.open(io.BytesIO(loc.z.read(img[i]))).convert("RGB")

    ann = json.load(open(a.ann, encoding="utf-8"))["images"]
    used = {stem(i["file_name"]).split("rddc_")[1]: i["split"] for i in ann if i["source"] == "indonesia"}
    emb, dh = features(open_image, ids)
    held = [pos[i] for i, s in used.items() if s != "train"]
    log = Counter(berlabel=len(ids), sudah_dipakai=len(used))
    keep = []
    for k, i in enumerate(ids):
        if i in used:
            continue
        if (emb[held] @ emb[k]).max() > a.max_sim or (dh[held] != dh[k]).sum(1).min() <= a.min_hash:
            log["mirip_val_test"] += 1
        elif keep and (emb[keep] @ emb[k]).max() > a.dedup_sim:
            log["nyaris_duplikat"] += 1
        else:
            keep.append(k)

    for sub in ("images/train", "labels/train"):
        (a.out / sub).mkdir(parents=True)

    def write(k):
        i, im = ids[k], open_image(ids[k])
        rows = []
        for line in loc.z.read(lab[i]).decode().splitlines():
            if not line.strip():
                continue
            c, x, y, w, h = line.split()[:5]
            c, (x, y, w, h) = int(float(c)), map(float, (x, y, w, h))
            x1, y1, x2, y2 = max(x - w / 2, 0), max(y - h / 2, 0), min(x + w / 2, 1), min(y + h / 2, 1)
            w, h = x2 - x1, y2 - y1
            if c < 4 and min(w * im.width, h * im.height) >= 8 and w * h >= 0.0005:
                rows.append((c, (x1 + x2) / 2, (y1 + y2) / 2, w, h))
        if not rows:
            return None
        im.thumbnail((MAX_SIDE, MAX_SIDE), Image.BILINEAR)
        im.save(a.out / f"images/train/rddc_{i}.jpg", quality=93)
        (a.out / f"labels/train/rddc_{i}.txt").write_text("".join("%d %.6f %.6f %.6f %.6f\n" % r for r in rows))
        return i, [r[0] for r in rows]

    with ThreadPoolExecutor(8) as ex:
        done = [r for r in ex.map(write, keep) if r]
    log["tanpa_box_valid"], log["ditambahkan"] = len(keep) - len(done), len(done)

    root = a.base.resolve()
    india = {i["image_id"] for i in ann if i["source"] == "india"}
    lines = [str(p) for p in sorted((a.out.resolve() / "images/train").iterdir())]
    for p in sorted((root / "images/train").iterdir()):
        lines += [str(p)] * (a.repeat_india if p.stem in india else 1)
    (a.out / "train.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    (a.out / "data.yaml").write_text(
        f"path: {a.out.resolve().as_posix()}\ntrain: train.txt\nval: {(root / 'images/val').as_posix()}\nnames:\n"
        + "".join(f"  {k}: {n}\n" for k, n in enumerate(NAMES)), encoding="utf-8")
    boxes = Counter(NAMES[c] for _, cs in done for c in cs)
    info = {"jumlah": dict(log), "box_baru": dict(boxes), "baris_train_per_epoch": len(lines),
            "parameter": {k: v for k, v in vars(a).items() if isinstance(v, (int, float))}, "id": [i for i, _ in done]}
    (a.out / "selection.json").write_text(json.dumps(info, indent=1), encoding="utf-8")
    print(json.dumps({k: v for k, v in info.items() if k != "id"}, indent=1))


if __name__ == "__main__":
    main()
