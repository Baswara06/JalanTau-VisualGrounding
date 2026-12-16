"""Langkah 7 — Evaluasi satu atau beberapa model sekaligus + galeri kasus sukses/gagal.

    python scripts/evaluate.py --queries work/queries.json \
        --pred gdino=preds/gdino_test.json owlv2=preds/owlv2_test.json \
        --split test --tune-on val --out results/eval

--tune-on val : threshold skor dipilih otomatis dari split VAL (memaksimalkan
                "Overall"), lalu dipakai di TEST. Butuh file prediksi val juga:
                --pred-val gdino=preds/gdino_val.json ...
                Tanpa --tune-on, pakai --thr (default 0.0 = semua box dipakai).

Format file prediksi (kontrak dengan bagian Lutfi), lihat PREDICTION_FORMAT.md:
[
  {"query_id": "img000012_q0", "boxes": [[x1,y1,x2,y2], ...], "scores": [0.83, ...],
   "latency_ms": 412.5}
]

Output di --out:
  summary.md               tabel perbandingan model (siap tempel ke report)
  per_query_<model>.csv    angka per query (buat analisis lanjut)
  threshold_<model>.png    kurva Acc@0.5 & RejAcc vs threshold
  gallery/<model>/*.png    contoh sukses & tiap kategori gagal
"""
from __future__ import annotations

import argparse
import csv
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.patches as patches  # noqa: E402
import matplotlib.pyplot as plt  # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from rdg.common import load_json  # noqa: E402
from rdg.metrics import (FAIL_CATS, aggregate, bootstrap_ci, failure_breakdown,  # noqa: E402
                         group_metrics, score_query, threshold_sweep)

THRESHOLDS = [round(i * 0.05, 2) for i in range(20)]
MAIN_COLS = ["Acc@0.25", "Acc@0.5", "Acc@0.75", "mIoU", "AnyHit@0.5", "BoxPrec@0.5", "NoPred", "RejAcc"]


def convert_box(b, fmt, w, h):
    if fmt == "xyxy":
        return [float(v) for v in b]
    if fmt == "xywh":
        x, y, bw, bh = b
        return [x, y, x + bw, y + bh]
    if fmt == "cxcywh_norm":
        cx, cy, bw, bh = b
        return [(cx - bw / 2) * w, (cy - bh / 2) * h, (cx + bw / 2) * w, (cy + bh / 2) * h]
    raise ValueError(fmt)


def load_preds(path, qmap, fmt):
    raw = load_json(path)
    if isinstance(raw, dict):
        raw = raw.get("predictions", raw)
    preds, bad = {}, 0
    for p in raw:
        q = qmap.get(p.get("query_id"))
        if q is None:
            bad += 1
            continue
        boxes = [convert_box(b, fmt, q["width"], q["height"]) for b in (p.get("boxes") or [])]
        scores = p.get("scores") or [1.0] * len(boxes)
        if len(scores) != len(boxes):
            sys.exit(f"{path}: jumlah boxes ≠ scores di {p['query_id']}")
        preds[p["query_id"]] = {"boxes": boxes, "scores": [float(s) for s in scores],
                                "latency_ms": p.get("latency_ms")}
    if bad:
        print(f"  [!] {path}: {bad} prediksi dengan query_id tak dikenal diabaikan")
    return preds


def pct(v):
    return "-" if v is None else f"{100 * v:.1f}"


def md_table(header, rows):
    s = "| " + " | ".join(header) + " |\n|" + "---|" * len(header) + "\n"
    return s + "".join("| " + " | ".join(str(c) for c in r) + " |\n" for r in rows)


def draw_sheet(items, title, path, img_root, max_items=6):
    """Kontak sheet: hijau = GT, merah = top-1 prediksi, abu putus-putus = GT lain."""
    from PIL import Image
    items = items[:max_items]
    if not items:
        return False
    cols = min(3, len(items))
    rows_n = (len(items) + cols - 1) // cols
    fig, axes = plt.subplots(rows_n, cols, figsize=(5 * cols, 4.6 * rows_n), squeeze=False)
    for ax in axes.flat:
        ax.axis("off")
    for ax, (q, r) in zip(axes.flat, items):
        p = Path(img_root) / q["file_name"]
        if p.is_file():
            ax.imshow(Image.open(p).convert("RGB"))
        else:
            ax.set_xlim(0, q["width"]); ax.set_ylim(q["height"], 0)
            ax.text(q["width"] / 2, q["height"] / 2, "(gambar tidak ditemukan)", ha="center")
        for o in q.get("other_boxes", []):
            x1, y1, x2, y2 = o["bbox"]
            ax.add_patch(patches.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="#bbbbbb", lw=1.2, ls="--"))
        if q["bbox"]:
            x1, y1, x2, y2 = q["bbox"]
            ax.add_patch(patches.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="#00e000", lw=2.5))
        if r["top1_box"]:
            x1, y1, x2, y2 = r["top1_box"]
            ax.add_patch(patches.Rectangle((x1, y1), x2 - x1, y2 - y1, fill=False, ec="red", lw=2))
        info = f"IoU={r['iou']:.2f}" if r["positive"] else ("ditolak ✓" if r["rejected"] else "false alarm")
        sc = f", s={r['top1_score']:.2f}" if r["top1_score"] is not None else ""
        ax.set_title(f"\"{q['query_en']}\"\n{q['query_id']} | {info}{sc}", fontsize=9)
    fig.suptitle(title + "   (hijau = GT, merah = prediksi top-1, abu = kerusakan lain)", fontsize=11)
    fig.tight_layout()
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=110)
    plt.close(fig)
    return True


def parse_named(items):
    out = {}
    for it in items or []:
        if "=" not in it:
            sys.exit(f"format --pred harus nama=path, dapat: {it}")
        k, v = it.split("=", 1)
        out[k] = v
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--queries", required=True)
    ap.add_argument("--pred", nargs="+", required=True, help="nama=path.json (split yang dievaluasi)")
    ap.add_argument("--pred-val", nargs="*", help="nama=path.json prediksi split val (utk --tune-on)")
    ap.add_argument("--split", default="test")
    ap.add_argument("--tune-on", choices=["val"], help="pilih threshold di val")
    ap.add_argument("--thr", type=float, default=0.0)
    ap.add_argument("--box-format", default="xyxy", choices=["xyxy", "xywh", "cxcywh_norm"])
    ap.add_argument("--images-root", help="override folder gambar (default: 'root' di queries.json)")
    ap.add_argument("--gallery", type=int, default=6, help="contoh per kategori (0 = tanpa galeri)")
    ap.add_argument("--bootstrap", type=int, default=1000)
    ap.add_argument("--out", default="results/eval")
    args = ap.parse_args()

    qdata = load_json(args.queries)
    allq = qdata["queries"]
    qmap = {q["query_id"]: q for q in allq}
    queries = [q for q in allq if q["split"] == args.split]
    if not queries:
        sys.exit(f"tidak ada query di split {args.split}")
    img_root = args.images_root or qdata.get("root", ".")
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    pred_paths, val_paths = parse_named(args.pred), parse_named(args.pred_val)

    summary, details = [], {}
    for name, path in pred_paths.items():
        print(f"== {name}")
        preds = load_preds(path, qmap, args.box_format)
        missing = [q["query_id"] for q in queries if q["query_id"] not in preds]
        if missing:
            print(f"  [!] {len(missing)}/{len(queries)} query {args.split} tidak punya prediksi → dihitung 'no_prediction'")

        thr, thr_note = args.thr, "manual"
        if args.tune_on:
            if name not in val_paths:
                sys.exit(f"--tune-on butuh --pred-val {name}=...")
            vq = [q for q in allq if q["split"] == "val"]
            sweep_val = threshold_sweep(vq, load_preds(val_paths[name], qmap, args.box_format), THRESHOLDS)
            best = max(sweep_val, key=lambda m: (m.get("Overall", 0), -m["thr"]))
            thr, thr_note = best["thr"], f"tuned di val (Overall={pct(best.get('Overall'))}%)"
        print(f"  threshold skor = {thr} ({thr_note})")

        rows = [score_query(q, preds.get(q["query_id"]), thr) for q in queries]
        m = aggregate(rows)
        lo, hi = bootstrap_ci(rows, qmap, n_boot=args.bootstrap)
        lat = [p["latency_ms"] for p in preds.values() if p.get("latency_ms") is not None]
        m.update(thr=thr, thr_note=thr_note, ci=(lo, hi), latency=sum(lat) / len(lat) if lat else None)
        summary.append((name, m))
        details[name] = {"rows": rows, "fail": failure_breakdown(rows),
                         "by": {f: group_metrics(rows, qmap, f)
                                for f in ("query_type", "label", "size", "source", "origin")}}

        # per-query CSV
        with open(out / f"per_query_{name}.csv", "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(["query_id", "query_type", "label", "query_en", "positive", "iou", "hit50",
                        "n_pred", "top1_score", "failure", "rejected"])
            for r in rows:
                q = qmap[r["query_id"]]
                w.writerow([r["query_id"], q["query_type"], q["label"], q["query_en"], r["positive"],
                            f"{r.get('iou', ''):.4f}" if r["positive"] else "", r.get("hit50", ""),
                            r["n_pred"], r["top1_score"], r.get("failure", ""), r.get("rejected", "")])

        # kurva threshold di split yg dievaluasi (hanya ilustrasi; pemilihan thr pakai val)
        sw = threshold_sweep(queries, preds, THRESHOLDS)
        fig, ax = plt.subplots(figsize=(6, 3.6))
        ax.plot([s["thr"] for s in sw], [100 * s.get("Acc@0.5", 0) for s in sw], "o-", label="Acc@0.5")
        if any("RejAcc" in s for s in sw):
            ax.plot([s["thr"] for s in sw], [100 * s["RejAcc"] for s in sw], "s--", label="RejAcc (absent)")
        ax.plot([s["thr"] for s in sw], [100 * s.get("Overall", 0) for s in sw], "^:", label="Overall")
        ax.axvline(thr, color="gray", lw=1)
        ax.set_xlabel("threshold skor"); ax.set_ylabel("%"); ax.set_title(f"{name}: pengaruh threshold ({args.split})")
        ax.legend(); fig.tight_layout(); fig.savefig(out / f"threshold_{name}.png", dpi=140); plt.close(fig)

        # galeri
        if args.gallery:
            pos = [(qmap[r["query_id"]], r) for r in rows if r["positive"]]
            gdir = out / "gallery" / name
            succ = sorted([x for x in pos if x[1]["hit50"]], key=lambda x: -x[1]["iou"])
            draw_sheet(succ, f"{name} — SUKSES", gdir / "success.png", img_root, args.gallery)
            for cat in FAIL_CATS:
                items = [x for x in pos if x[1].get("failure") == cat]
                draw_sheet(items, f"{name} — GAGAL: {cat}", gdir / f"fail_{cat}.png", img_root, args.gallery)
            neg = [(qmap[r["query_id"]], r) for r in rows if not r["positive"] and not r["rejected"]]
            draw_sheet(neg, f"{name} — false alarm pada query absent", gdir / "fail_false_alarm.png",
                       img_root, args.gallery)

    # ---------- summary.md
    md = [f"# Hasil Evaluasi — split `{args.split}` ({len(queries)} query)\n\n",
          "Angka dalam %. Acc@0.5 disertai 95% CI (cluster bootstrap per gambar). "
          "Threshold skor dipilih di val bila `--tune-on val`.\n\n"]
    hdr = ["Model", "thr"] + MAIN_COLS + ["Latency (ms)"]
    body = []
    for name, m in summary:
        row = [name, m["thr"]]
        for c in MAIN_COLS:
            v = m.get(c)
            if c == "Acc@0.5" and v is not None:
                row.append(f"{pct(v)} [{pct(m['ci'][0])}–{pct(m['ci'][1])}]")
            else:
                row.append(pct(v))
        row.append(f"{m['latency']:.0f}" if m["latency"] else "-")
        body.append(row)
    md.append(md_table(hdr, body))

    md.append("\n## Kategori kegagalan (jumlah query positif dengan Acc@0.5 gagal)\n\n")
    md.append(md_table(["Model"] + FAIL_CATS,
                       [[n] + [details[n]["fail"][c] for c in FAIL_CATS] for n, _ in summary]))
    md.append("\nKeterangan: *no_prediction* = tidak ada box di atas threshold; *wrong_instance* = menunjuk "
              "kerusakan lain di gambar yang sama (gagal memahami kata posisi/ukuran); *poor_localization* = "
              "objek benar tapi box meleset (0.1 ≤ IoU < 0.5); *wrong_region* = menunjuk area tanpa kerusakan.\n")

    titles = {"query_type": "tipe query", "label": "kelas kerusakan", "size": "ukuran box target",
              "source": "sumber/negara", "origin": "asal query (template vs manual)"}
    for f, t in titles.items():
        md.append(f"\n## Acc@0.5 per {t}\n\n")
        keys = sorted({k for n in details for k in details[n]["by"][f]})
        rows_md = []
        for k in keys:
            r = [k]
            for n, _ in summary:
                g = details[n]["by"][f].get(k, {})
                if "Acc@0.5" in g:
                    r.append(f"{pct(g['Acc@0.5'])} (n={g['n_pos']})")
                elif "RejAcc" in g:
                    r.append(f"RejAcc {pct(g['RejAcc'])} (n={g['n_absent']})")
                else:
                    r.append("-")
            rows_md.append(r)
        md.append(md_table([t] + [n for n, _ in summary], rows_md))

    (out / "summary.md").write_text("".join(md), encoding="utf-8")
    print(f"[OK] ringkasan → {out}/summary.md")


if __name__ == "__main__":
    main()
