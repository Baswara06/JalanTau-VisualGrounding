"""Hitung masalah data: ketajaman (variansi Laplacian), box tumpang tindih, objek kecil, distribusi kelas.

  python3 scripts/data_issues.py --ann work/annotations_split.json --data data --out results/data_issues
Hasil: <out>/data_issues.json
"""
import argparse, collections, json, os
import cv2
import numpy as np
from PIL import Image


def overlap_pair(a, b):
    x1, y1, x2, y2 = max(a[0], b[0]), max(a[1], b[1]), min(a[2], b[2]), min(a[3], b[3])
    inter = max(0, x2 - x1) * max(0, y2 - y1)
    small = min((a[2] - a[0]) * (a[3] - a[1]), (b[2] - b[0]) * (b[3] - b[1]))
    return inter / (small + 1e-9) > 0.5


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ann", required=True)
    ap.add_argument("--data", default="data")
    ap.add_argument("--out", default="results/data_issues")
    a = ap.parse_args()
    ann = json.load(open(a.ann, encoding="utf-8"))
    rows = []
    for im in ann["images"]:
        g = np.array(Image.open(os.path.join(a.data, im["file_name"])).convert("L"))
        h, w = g.shape
        s = 640 / max(h, w)
        if s < 1:
            g = cv2.resize(g, (int(w * s), int(h * s)), interpolation=cv2.INTER_AREA)
        lap = float(cv2.Laplacian(g, cv2.CV_64F).var())
        bx = [b["bbox"] for b in im["boxes"]]
        ov = sum(1 for i in range(len(bx)) for j in range(i + 1, len(bx)) if overlap_pair(bx[i], bx[j]))
        rows.append(dict(id=im["image_id"], src=im["source"], split=im["split"], lap=lap, ov=ov, n=len(bx),
                         areas=[(b[2] - b[0]) * (b[3] - b[1]) / (im["width"] * im["height"]) for b in bx],
                         labels=[b["label"] for b in im["boxes"]]))
    out = {}
    for src in ["india", "indonesia", "all"]:
        r = [x for x in rows if src == "all" or x["src"] == src]
        l = np.array([x["lap"] for x in r])
        out[src] = dict(n=len(r), lap_median=round(float(np.median(l)), 1),
                        p10=round(float(np.percentile(l, 10)), 1), p25=round(float(np.percentile(l, 25)), 1),
                        imgs_with_overlap=sum(1 for x in r if x["ov"] > 0), boxes=sum(x["n"] for x in r),
                        small_lt0p5pct=sum(1 for x in r for ar in x["areas"] if ar < 0.005),
                        labels=dict(collections.Counter(lb for x in r for lb in x["labels"])))
    thr = float(np.percentile(np.array([x["lap"] for x in rows]), 10))
    for src in ["india", "indonesia"]:
        out[src]["below_global_p10"] = sum(1 for x in rows if x["src"] == src and x["lap"] < thr)
    out["global_p10"] = round(thr, 1)
    out["blurriest"] = [(x["id"], x["src"], x["split"], round(x["lap"], 1)) for x in sorted(rows, key=lambda x: x["lap"])[:12]]
    out["blur_by_split"] = {s: sum(1 for x in rows if x["split"] == s and x["lap"] < thr) for s in ["train", "val", "test"]}
    os.makedirs(a.out, exist_ok=True)
    json.dump(dict(per_image=[{k: v for k, v in x.items() if k in ("id", "src", "split", "lap", "ov", "n")} for x in rows],
                   summary=out), open(os.path.join(a.out, "data_issues.json"), "w"), indent=1)
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
