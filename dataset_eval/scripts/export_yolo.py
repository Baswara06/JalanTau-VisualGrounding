"""Ekspor split dataset ke format YOLO (untuk melatih detektor sebagai baseline tanpa bahasa).

  python3 scripts/export_yolo.py --ann work/annotations_split.json --data data --out yolo_export
Hasil: yolo_export/{images,labels}/{train,val,test}/ dan yolo_export/data.yaml
Kelas: 0=D00, 1=D10, 2=D20, 3=D40. Nama file = image_id (+ ekstensi asli).
Split sama persis dengan evaluasi (per citra, seed 42), jadi citra test tidak ikut dilatih.
"""
import argparse, json, os, shutil

CLASSES = ["D00", "D10", "D20", "D40"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ann", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="yolo_export")
    a = ap.parse_args()
    ann = json.load(open(a.ann, encoding="utf-8"))
    count = {}
    for im in ann["images"]:
        sp = im["split"]
        ext = os.path.splitext(im["file_name"])[1]
        for sub in ("images", "labels"):
            os.makedirs(os.path.join(a.out, sub, sp), exist_ok=True)
        shutil.copy2(os.path.join(a.data, im["file_name"]), os.path.join(a.out, "images", sp, im["image_id"] + ext))
        W, H = float(im["width"]), float(im["height"])
        lines = []
        for b in im["boxes"]:
            x1, y1, x2, y2 = b["bbox"]
            lines.append(f"{CLASSES.index(b['label'])} {(x1+x2)/2/W:.6f} {(y1+y2)/2/H:.6f} {(x2-x1)/W:.6f} {(y2-y1)/H:.6f}")
        open(os.path.join(a.out, "labels", sp, im["image_id"] + ".txt"), "w").write("\n".join(lines) + ("\n" if lines else ""))
        c = count.setdefault(sp, [0, 0])
        c[0] += 1
        c[1] += len(lines)
    with open(os.path.join(a.out, "data.yaml"), "w") as f:
        f.write("path: .\ntrain: images/train\nval: images/val\ntest: images/test\nnames:\n")
        for i, n in enumerate(CLASSES):
            f.write(f"  {i}: {n}\n")
    for sp, (ni, nb) in count.items():
        print(f"{sp}: {ni} citra, {nb} box")


if __name__ == "__main__":
    main()
