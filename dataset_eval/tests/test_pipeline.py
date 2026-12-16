"""Tes: jalankan `python -m pytest tests -q` dari folder proyek."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from rdg.common import box_area, iou  # noqa: E402
from rdg.metrics import aggregate, score_query  # noqa: E402


# ---------- IoU dihitung manual
def test_iou_values():
    assert iou([0, 0, 10, 10], [0, 0, 10, 10]) == 1.0
    assert iou([0, 0, 10, 10], [20, 20, 30, 30]) == 0.0
    # irisan 5x10=50, union 100+100-50=150 → 1/3
    assert iou([0, 0, 10, 10], [5, 0, 15, 10]) == pytest.approx(1 / 3)
    # box di dalam box: 25/100
    assert iou([0, 0, 10, 10], [0, 0, 5, 5]) == pytest.approx(0.25)


def _q(bbox, others=()):
    return {"query_id": "q", "bbox": bbox, "other_boxes": [{"label": "D40", "bbox": o} for o in others]}


def test_failure_categories():
    gt, other = [0, 0, 100, 100], [200, 0, 300, 100]
    assert score_query(_q(gt), {"boxes": [[0, 0, 100, 100]], "scores": [.9]})["hit50"]
    assert score_query(_q(gt), {"boxes": [], "scores": []})["failure"] == "no_prediction"
    assert score_query(_q(gt, [other]), {"boxes": [other], "scores": [.9]})["failure"] == "wrong_instance"
    assert score_query(_q(gt), {"boxes": [[50, 0, 150, 100]], "scores": [.9]})["failure"] == "poor_localization"
    assert score_query(_q(gt), {"boxes": [[500, 500, 600, 600]], "scores": [.9]})["failure"] == "wrong_region"


def test_top1_uses_highest_score_and_threshold():
    gt = [0, 0, 100, 100]
    pred = {"boxes": [[500, 500, 600, 600], [0, 0, 100, 100]], "scores": [0.3, 0.8]}
    r = score_query(_q(gt), pred)
    assert r["hit50"] and r["n_pred"] == 2 and r["n_match"] == 1
    r = score_query(_q(gt), pred, thr=0.9)          # semua terbuang
    assert r["failure"] == "no_prediction"


def test_absent_and_aggregate():
    rows = [score_query(_q(None), {"boxes": [], "scores": []}),
            score_query(_q(None), {"boxes": [[0, 0, 5, 5]], "scores": [.2]}),
            score_query(_q([0, 0, 10, 10]), {"boxes": [[0, 0, 10, 10]], "scores": [1]}),
            score_query(_q([0, 0, 10, 10]), {"boxes": [[0, 0, 10, 4]], "scores": [1]})]  # IoU .4
    m = aggregate(rows)
    assert m["RejAcc"] == 0.5
    assert m["Acc@0.5"] == 0.5 and m["Acc@0.25"] == 1.0
    assert m["mIoU"] == pytest.approx((1 + 0.4) / 2)
    assert m["Overall"] == pytest.approx(2 / 4)


# ---------- pipeline end-to-end di data sintetis
@pytest.fixture(scope="module")
def work(tmp_path_factory):
    w = tmp_path_factory.mktemp("e2e")
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, cwd=ROOT,
                                    capture_output=True, text=True)
    run("tests/make_synthetic.py", w / "data")
    run("scripts/convert_dataset.py", "--format", "voc", "--root", w / "data", "--out", w / "ann.json")
    run("scripts/split_dataset.py", "--ann", w / "ann.json", "--out", w / "ann_split.json")
    run("scripts/generate_queries.py", "--ann", w / "ann_split.json", "--out", w / "q.json",
        "--absent-ratio", "0.3", "--max-per-image", "4")
    run("scripts/baselines.py", "--queries", w / "q.json", "--split", "test", "--out", w / "preds")
    run("scripts/baselines.py", "--queries", w / "q.json", "--split", "val", "--out", w / "preds")
    run("scripts/dataset_stats.py", "--ann", w / "ann_split.json", "--queries", w / "q.json", "--out", w / "stats")
    run("scripts/evaluate.py", "--queries", w / "q.json", "--split", "test", "--out", w / "eval",
        "--pred", *[f"{n}={w}/preds/{n}_test.json" for n in ("random_box", "class_oracle")],
        "--pred-val", *[f"{n}={w}/preds/{n}_val.json" for n in ("random_box", "class_oracle")],
        "--tune-on", "val", "--bootstrap", "200")
    return w


def test_conversion_drops(work):
    ann = json.loads((work / "ann.json").read_text())
    assert ann["dropped"].get("label_lain:D43", 0) > 0
    assert ann["dropped"].get("box_terlalu_kecil_sisi", 0) > 0
    assert all(b["label"] in {"D00", "D10", "D20", "D40"} for i in ann["images"] for b in i["boxes"])


def test_no_split_leakage(work):
    qs = json.loads((work / "q.json").read_text())["queries"]
    split_of = {}
    for q in qs:
        assert split_of.setdefault(q["image_id"], q["split"]) == q["split"]


def test_queries_are_unambiguous(work):
    """Cek ulang semantik tiap query template: harus merujuk tepat satu box."""
    qs = json.loads((work / "q.json").read_text())["queries"]
    for q in qs:
        same = [o["bbox"] for o in q["other_boxes"] if o["label"] == q["label"]]
        t = q["bbox"]
        if q["query_type"] == "absent":
            assert t is None and not same
            continue
        cx = lambda b: (b[0] + b[2]) / 2
        if q["query_type"] == "class":
            assert not same
        elif "leftmost" in q["query_en"]:
            assert all(cx(t) < cx(b) for b in same)
        elif "rightmost" in q["query_en"]:
            assert all(cx(t) > cx(b) for b in same)
        elif "largest" in q["query_en"] or "biggest" in q["query_en"]:
            assert all(box_area(t) > box_area(b) for b in same)
        elif "smallest" in q["query_en"]:
            assert all(box_area(t) < box_area(b) for b in same)
        elif "closest" in q["query_en"] or "nearest" in q["query_en"]:
            assert all(t[3] > b[3] for b in same)
        elif "farthest" in q["query_en"]:
            assert all(t[3] < b[3] for b in same)
        if q["query_type"] != "class":
            assert same, "query spasial hanya dibuat jika ada >1 box sekelas"


def test_eval_outputs(work):
    s = (work / "eval" / "summary.md").read_text()
    assert "class_oracle" in s and "random_box" in s
    assert (work / "eval" / "gallery" / "class_oracle" / "success.png").exists()
    import csv
    rows = list(csv.DictReader(open(work / "eval" / "per_query_class_oracle.csv")))
    pos = [r for r in rows if r["positive"] == "True"]
    # class_oracle pada query tipe 'class' pasti benar (cuma 1 kandidat)
    cls = [r for r in pos if r["query_type"] == "class"]
    assert cls and all(r["hit50"] == "True" for r in cls)


# ---------- alur dua sumber: India (VOC) + Indonesia (YOLO dari zip RDDC2024-ID)
@pytest.fixture(scope="module")
def work2(tmp_path_factory):
    w = tmp_path_factory.mktemp("two")
    run = lambda *a: subprocess.run([sys.executable, *map(str, a)], check=True, cwd=ROOT,
                                    capture_output=True, text=True).stdout
    sys.path.insert(0, str(ROOT / "tests"))
    from make_synthetic import make_rddc_zip, make
    (w / "data").mkdir()
    make(w / "data" / "india", n_per_country=0)        # struktur VOC; diisi manual di bawah
    make(w / "tmp_voc", n_per_country=20)
    # India = satu folder datar berisi jpg + xml (seperti rdd_india_300)
    import shutil
    (w / "data" / "india").mkdir(exist_ok=True)
    for p in list((w / "tmp_voc" / "Japan" / "train" / "images").glob("*.jpg")) + \
             list((w / "tmp_voc" / "Japan" / "train" / "annotations" / "xmls").glob("*.xml")):
        shutil.copy(p, w / "data" / "india" / p.name)
    make_rddc_zip(w / "rddc.zip")
    out = run("scripts/sample_rddc2024_id.py", "--zip", w / "rddc.zip", "--out", w / "data" / "indonesia", "--n", 15)
    run("scripts/convert_dataset.py", "--format", "voc", "--root", w / "data" / "india", "--out", w / "ann_india.json")
    run("scripts/convert_dataset.py", "--format", "yolo", "--root", w / "data" / "indonesia",
        "--class-names", "D00", "D10", "D20", "D40", "other", "--out", w / "ann_id.json")
    run("scripts/merge_annotations.py", "--data-root", w / "data", "--out", w / "ann.json",
        "--inputs", f"india={w}/ann_india.json", f"indonesia={w}/ann_id.json")
    run("scripts/split_dataset.py", "--ann", w / "ann.json", "--out", w / "ann_split.json")
    run("scripts/generate_queries.py", "--ann", w / "ann_split.json", "--out", w / "q.json")
    return w, out


def test_sampling_only_main_classes(work2):
    w, out = work2
    sel = json.loads((w / "data" / "indonesia" / "selection.json").read_text())
    assert sel["n"] == 15
    for stem in sel["ids"]:                       # tidak ada gambar tanpa box kelas utama
        lines = (w / "data" / "indonesia" / "labels" / f"rddc_{stem}.txt").read_text().split("\n")
        assert any(l.split()[0] in "0123" for l in lines if l.strip())
        assert int(stem) % 10 != 0                # gambar tanpa label tidak ikut


def test_merge_sources_and_paths(work2):
    w, _ = work2
    ann = json.loads((w / "ann.json").read_text())
    assert {i["source"] for i in ann["images"]} == {"india", "indonesia"}
    assert len({i["image_id"] for i in ann["images"]}) == len(ann["images"])
    for i in ann["images"]:                        # semua path relatif ke root bersama & benar-benar ada
        assert (w / "data" / i["file_name"]).is_file(), i["file_name"]
    id_boxes = [b for i in ann["images"] if i["source"] == "indonesia" for b in i["boxes"]]
    assert id_boxes and all(b["label"] in {"D00", "D10", "D20", "D40"} for b in id_boxes)
    # YOLO ternormalisasi → piksel: box harus berada di dalam gambar 800x600
    for i in ann["images"]:
        if i["source"] == "indonesia":
            assert (i["width"], i["height"]) == (800, 600)
            assert all(0 <= b["bbox"][0] < b["bbox"][2] <= 800 and 0 <= b["bbox"][1] < b["bbox"][3] <= 600
                       for b in i["boxes"])


def test_queries_carry_source(work2):
    w, _ = work2
    qs = json.loads((w / "q.json").read_text())["queries"]
    assert {q["source"] for q in qs} == {"india", "indonesia"}
