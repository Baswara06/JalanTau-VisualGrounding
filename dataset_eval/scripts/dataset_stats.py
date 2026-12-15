"""Langkah 5 — Statistik dataset untuk bagian "Dataset" di report.

    python scripts/dataset_stats.py --ann work/annotations_split.json \
        --queries work/queries.json --out results/dataset_stats

Output: stats.md (tabel siap tempel ke report) + 3 grafik PNG.
"""
from __future__ import annotations

import argparse
import sys
from collections import Counter
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import CLASSES, box_area, load_json, size_bucket  # noqa: E402

SPLITS = ["train", "val", "test"]


def md_table(header, rows):
    s = "| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n"
    return s + "".join("| " + " | ".join(str(c) for c in r) + " |\n" for r in rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ann", required=True)
    ap.add_argument("--queries", required=True)
    ap.add_argument("--out", default="results/dataset_stats")
    args = ap.parse_args()
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    data = load_json(args.ann)
    qs = load_json(args.queries)["queries"]
    imgs = data["images"]

    md = ["# Statistik Dataset\n"]
    # 1) gambar & box per split
    rows = []
    for s in SPLITS:
        im = [i for i in imgs if i.get("split") == s]
        rows.append([s, len(im), sum(len(i["boxes"]) for i in im),
                     sum(1 for q in qs if q["split"] == s)])
    rows.append(["total", len(imgs), sum(len(i["boxes"]) for i in imgs), len(qs)])
    md += ["## Jumlah per split\n", md_table(["Split", "Gambar", "Box", "Query"], rows)]

    # 2) box per kelas per split
    rows = []
    for c, names in CLASSES.items():
        r = [f"{c} ({names['en']})"]
        for s in SPLITS:
            r.append(sum(1 for i in imgs if i.get("split") == s for b in i["boxes"] if b["label"] == c))
        rows.append(r)
    md += ["\n## Box per kelas\n", md_table(["Kelas"] + SPLITS, rows)]

    # 3) gambar per source (negara)
    src = Counter((i["source"], i.get("split")) for i in imgs)
    rows = [[k] + [src[(k, s)] for s in SPLITS] for k in sorted({i["source"] for i in imgs})]
    md += ["\n## Gambar per sumber/negara\n", md_table(["Sumber"] + SPLITS, rows)]

    # 4) query per tipe per split
    qt = Counter((q["query_type"], q["split"]) for q in qs)
    types = sorted({q["query_type"] for q in qs})
    rows = [[t] + [qt[(t, s)] for s in SPLITS] for t in types]
    md += ["\n## Query per tipe\n", md_table(["Tipe query"] + SPLITS, rows)]

    # 5) ukuran box target (test)
    sz = Counter(size_bucket(q["bbox"], q["width"], q["height"]) for q in qs if q["split"] == "test" and q["bbox"])
    md += ["\n## Ukuran box target (test)\n",
           md_table(["Ukuran (luas relatif)", "Jumlah"], sorted(sz.items()))]

    # 6) contoh query
    md.append("\n## Contoh query (test)\n")
    seen = set()
    for q in qs:
        if q["split"] == "test" and q["query_type"] not in seen:
            seen.add(q["query_type"])
            md.append(f"- **{q['query_type']}**: \"{q['query_en']}\" / \"{q['query_idn']}\"\n")

    lens = [len(q["query_en"].split()) for q in qs]
    if lens:
        md.append(f"\nPanjang query EN: rata-rata {sum(lens)/len(lens):.1f} kata (min {min(lens)}, maks {max(lens)}).\n")
    if data.get("dropped"):
        md += ["\n## Data yang dibuang saat konversi\n", md_table(["Alasan", "Jumlah"], sorted(data["dropped"].items()))]
    (out / "stats.md").write_text("".join(md), encoding="utf-8")

    # --- grafik
    fig, ax = plt.subplots(figsize=(6, 3.5))
    counts = [sum(1 for i in imgs for b in i["boxes"] if b["label"] == c) for c in CLASSES]
    ax.bar([f"{c}\n{v['en']}" for c, v in CLASSES.items()], counts, color="#4C72B0")
    ax.set_ylabel("Jumlah box"); ax.set_title("Distribusi kelas kerusakan")
    for i, v in enumerate(counts):
        ax.text(i, v, str(v), ha="center", va="bottom", fontsize=8)
    fig.tight_layout(); fig.savefig(out / "class_distribution.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ax.bar(types, [sum(1 for q in qs if q["query_type"] == t) for t in types], color="#55A868")
    ax.set_ylabel("Jumlah query"); ax.set_title("Distribusi tipe query")
    plt.setp(ax.get_xticklabels(), rotation=20, ha="right")
    fig.tight_layout(); fig.savefig(out / "query_types.png", dpi=150); plt.close(fig)

    fig, ax = plt.subplots(figsize=(6, 3.5))
    ratios = [100 * box_area(b["bbox"]) / (i["width"] * i["height"]) for i in imgs for b in i["boxes"]]
    ax.hist(ratios, bins=40, color="#C44E52")
    ax.set_xlabel("Luas box (% luas gambar)"); ax.set_ylabel("Jumlah box"); ax.set_yscale("log")
    ax.set_title("Distribusi ukuran box")
    fig.tight_layout(); fig.savefig(out / "box_size_hist.png", dpi=150); plt.close(fig)
    print(f"[OK] statistik → {out}/stats.md (+3 grafik)")


if __name__ == "__main__":
    main()
