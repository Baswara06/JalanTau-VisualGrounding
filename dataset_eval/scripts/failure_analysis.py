"""Analisis kegagalan tambahan: seberapa sering box top-1 menutupi hampir seluruh gambar.

Contoh:
  python3 scripts/failure_analysis.py --queries work/queries.json --split test --thr 0.0 \
      --pred gdino=preds/gdino_test.json florence2=preds/florence2_test.json \
      --out results/failure_analysis

--thr dipakai sama seperti di evaluate.py (isi dengan threshold hasil tuning di val).
Hasil: <out>/failure_analysis.md dan <out>/failure_analysis.json
"""
import argparse, json, os
from collections import defaultdict

FULL = 0.80    # box dianggap "hampir seluruh gambar" kalau luasnya >= 80% luas gambar
TINY = 0.002   # box dianggap sangat kecil kalau luasnya < 0,2% luas gambar


def area(b):
    return max(0.0, b[2] - b[0]) * max(0.0, b[3] - b[1])


def contains(big, small, tol=0.0):
    return (big[0] <= small[0] + tol and big[1] <= small[1] + tol and
            big[2] >= small[2] - tol and big[3] >= small[3] - tol)


def top1(pred, thr):
    if not pred:
        return None
    cand = [(s, b) for b, s in zip(pred.get("boxes", []), pred.get("scores", [])) if s >= thr]
    if not cand:
        return None
    return max(cand, key=lambda x: x[0])[1]


def pct(n, d):
    return 100.0 * n / d if d else float("nan")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--queries", required=True)
    ap.add_argument("--split", default="test")
    ap.add_argument("--thr", type=float, default=0.0)
    ap.add_argument("--pred", nargs="+", required=True, help="nama=path.json")
    ap.add_argument("--out", default="results/failure_analysis")
    a = ap.parse_args()

    qs = json.load(open(a.queries, encoding="utf-8"))["queries"]
    qs = [q for q in qs if q["split"] == a.split]
    present = [q for q in qs if q.get("bbox")]
    absent = [q for q in qs if not q.get("bbox")]
    os.makedirs(a.out, exist_ok=True)

    result, lines = {}, []
    lines.append(f"# Analisis kegagalan tambahan (split {a.split}, threshold {a.thr})\n")
    lines.append(f"Query dengan objek: {len(present)}, query absent: {len(absent)}.\n")
    lines.append(f"Definisi: *hampir seluruh gambar* = luas box top-1 >= {FULL*100:.0f}% luas gambar; "
                 f"*sangat kecil* = < {TINY*100:.1f}%; *melingkupi target* = box top-1 memuat penuh box target dan luasnya > 1,5x target "
                 f"(IoU rendah karena terlalu besar, bukan salah tempat).\n")

    for spec in a.pred:
        name, path = spec.split("=", 1)
        preds = {p["query_id"]: p for p in json.load(open(path, encoding="utf-8"))}
        stat = defaultdict(lambda: dict(n=0, nopred=0, full=0, tiny=0, wrap=0, ratio=[]))
        for q in present:
            W, H = q["width"], q["height"]
            img_area = float(W * H)
            for key in ("ALL", q["label"]):
                s = stat[key]
                s["n"] += 1
                b = top1(preds.get(q["query_id"]), a.thr)
                if b is None:
                    s["nopred"] += 1
                    continue
                r = area(b) / img_area
                s["ratio"].append(r)
                if r >= FULL: s["full"] += 1
                if r < TINY: s["tiny"] += 1
                if contains(b, q["bbox"], tol=2.0) and r < FULL and area(b) > 1.5 * area(q["bbox"]): s["wrap"] += 1
        fa = sum(1 for q in absent if top1(preds.get(q["query_id"]), a.thr) is not None)
        res = {}
        lines.append(f"\n## {name}\n")
        lines.append("| Kelas | n | tanpa box | hampir seluruh gambar | sangat kecil | box lebih besar dari target (memuat target) | median luas box (% gambar) |")
        lines.append("|---|---|---|---|---|---|---|")
        for key in ["ALL"] + sorted(k for k in stat if k != "ALL"):
            s = stat[key]
            rr = sorted(s["ratio"])
            med = 100 * rr[len(rr) // 2] if rr else float("nan")
            res[key] = dict(n=s["n"], nopred=s["nopred"], full=s["full"], tiny=s["tiny"], wrap=s["wrap"], median_area_pct=med)
            lines.append(f"| {'semua' if key=='ALL' else key} | {s['n']} | {s['nopred']} ({pct(s['nopred'],s['n']):.1f}%) | "
                         f"{s['full']} ({pct(s['full'],s['n']):.1f}%) | {s['tiny']} ({pct(s['tiny'],s['n']):.1f}%) | "
                         f"{s['wrap']} ({pct(s['wrap'],s['n']):.1f}%) | {med:.1f} |")
        lines.append(f"\nQuery absent yang tetap dijawab dengan box (false alarm): {fa} dari {len(absent)}.")
        res["absent_false_alarm"] = fa
        result[name] = res

    lines.append("\nCatatan: persentase dihitung dari query yang punya objek. Angka ini hanya dilaporkan di laporan "
                 "kalau berasal dari file prediksi resmi dan threshold hasil tuning di val.")
    open(os.path.join(a.out, "failure_analysis.md"), "w", encoding="utf-8").write("\n".join(lines) + "\n")
    json.dump(result, open(os.path.join(a.out, "failure_analysis.json"), "w", encoding="utf-8"), indent=2, ensure_ascii=False)
    print("\n".join(lines))


if __name__ == "__main__":
    main()
