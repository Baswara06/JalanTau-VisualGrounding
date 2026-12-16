"""Metrik evaluasi visual grounding (fungsi murni, mudah diuji).

Definisi (dipakai juga di report):
- Untuk tiap query, prediksi model = daftar box + skor. Box dgn skor < threshold dibuang.
- top-1 = box dengan skor tertinggi yang tersisa.
- IoU(A,B) = luas(A∩B) / luas(A∪B).
- Acc@t   = proporsi query positif yang IoU(top-1, GT) ≥ t   (standar RefCOCO: t = 0.5)
- mIoU    = rata-rata IoU(top-1, GT); query tanpa prediksi dihitung IoU = 0
- AnyHit@0.5 = proporsi query positif yg SALAH SATU box prediksinya IoU ≥ 0.5 (recall)
- BoxPrec@0.5 = (#box prediksi yg IoU≥0.5 dgn GT) / (#semua box prediksi)  (micro)
- NoPred  = proporsi query positif tanpa box sama sekali (setelah threshold)
- RejAcc  = proporsi query 'absent' yg benar tidak dijawab box apa pun
- Overall = (hit@0.5 + reject benar) / semua query → dipakai utk memilih threshold di VAL
"""
from __future__ import annotations

import random
from collections import defaultdict

from .common import iou, size_bucket

FAIL_CATS = ["no_prediction", "wrong_instance", "poor_localization", "wrong_region"]


def score_query(q, pred, thr=0.0):
    """Hitung semua angka untuk satu query. pred = {"boxes": [...], "scores": [...]} atau None."""
    boxes = (pred or {}).get("boxes") or []
    scores = (pred or {}).get("scores") or [1.0] * len(boxes)
    kept = [(s, b) for s, b in zip(scores, boxes) if s >= thr]
    kept.sort(key=lambda x: -x[0])
    r = {"query_id": q["query_id"], "n_pred": len(kept),
         "top1_box": kept[0][1] if kept else None, "top1_score": kept[0][0] if kept else None}
    if q["bbox"] is None:  # query absent
        r.update(positive=False, rejected=len(kept) == 0)
        return r
    gt = q["bbox"]
    ious = [iou(b, gt) for _, b in kept]
    i1 = ious[0] if ious else 0.0
    r.update(positive=True, iou=i1,
             hit25=i1 >= 0.25, hit50=i1 >= 0.5, hit75=i1 >= 0.75,
             any_hit=any(v >= 0.5 for v in ious), n_match=sum(v >= 0.5 for v in ious))
    if not r["hit50"]:
        if not kept:
            cat = "no_prediction"
        elif any(iou(kept[0][1], o["bbox"]) >= 0.5 for o in q.get("other_boxes", [])):
            cat = "wrong_instance"      # nunjuk kerusakan LAIN yg ada di gambar
        elif i1 >= 0.1:
            cat = "poor_localization"   # objeknya benar, box-nya meleset/kebesaran
        else:
            cat = "wrong_region"        # nunjuk area tanpa kerusakan (halusinasi)
        r["failure"] = cat
    return r


def aggregate(rows):
    pos = [r for r in rows if r["positive"]]
    neg = [r for r in rows if not r["positive"]]
    n = len(pos)
    m = {"n_pos": n, "n_absent": len(neg)}
    if n:
        m["Acc@0.25"] = sum(r["hit25"] for r in pos) / n
        m["Acc@0.5"] = sum(r["hit50"] for r in pos) / n
        m["Acc@0.75"] = sum(r["hit75"] for r in pos) / n
        m["mIoU"] = sum(r["iou"] for r in pos) / n
        m["AnyHit@0.5"] = sum(r["any_hit"] for r in pos) / n
        npred = sum(r["n_pred"] for r in pos)
        m["BoxPrec@0.5"] = sum(r["n_match"] for r in pos) / npred if npred else 0.0
        m["NoPred"] = sum(r["n_pred"] == 0 for r in pos) / n
    if neg:
        m["RejAcc"] = sum(r["rejected"] for r in neg) / len(neg)
    tot = len(rows)
    if tot:
        m["Overall"] = (sum(r.get("hit50", False) for r in pos) + sum(r["rejected"] for r in neg)) / tot
    return m


def failure_breakdown(rows):
    pos = [r for r in rows if r["positive"]]
    cnt = defaultdict(int)
    for r in pos:
        if "failure" in r:
            cnt[r["failure"]] += 1
    return {c: cnt[c] for c in FAIL_CATS}


def bootstrap_ci(rows, queries_by_id, key="hit50", n_boot=1000, seed=0, alpha=0.05):
    """CI 95% utk Acc@0.5 dengan *cluster bootstrap per gambar*: query dari gambar yang
    sama itu saling berkorelasi, jadi yang di-resample adalah gambar, bukan query."""
    pos = [r for r in rows if r["positive"]]
    if not pos:
        return (float("nan"), float("nan"))
    by_img = defaultdict(list)
    for r in pos:
        by_img[queries_by_id[r["query_id"]]["image_id"]].append(r[key])
    groups = list(by_img.values())
    rng = random.Random(seed)
    stats = []
    for _ in range(n_boot):
        sample = [groups[rng.randrange(len(groups))] for _ in groups]
        flat = [v for g in sample for v in g]
        stats.append(sum(flat) / len(flat))
    stats.sort()
    lo = stats[int(alpha / 2 * n_boot)]
    hi = stats[min(n_boot - 1, int((1 - alpha / 2) * n_boot))]
    return lo, hi


def group_metrics(rows, queries_by_id, field):
    """Breakdown metrik per nilai field (query_type, label, source, origin, size)."""
    groups = defaultdict(list)
    for r in rows:
        q = queries_by_id[r["query_id"]]
        if field == "size":
            if q["bbox"] is None:
                continue
            key = size_bucket(q["bbox"], q["width"], q["height"])
        else:
            key = q.get(field, "-")
        groups[key].append(r)
    return {k: aggregate(v) for k, v in sorted(groups.items())}


def threshold_sweep(queries, preds, thresholds):
    out = []
    for t in thresholds:
        rows = [score_query(q, preds.get(q["query_id"]), t) for q in queries]
        m = aggregate(rows)
        out.append({"thr": t, **m})
    return out
