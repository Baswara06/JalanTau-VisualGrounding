"""Latih yolo-v3 dengan data tambahan, pilih ambang di val, lalu test SEKALI. Path di bawah khusus laptop Raffa.
Aman dijalankan ulang: training yang terputus dilanjutkan, test yang sudah jalan tidak diulang."""
import csv, ctypes, subprocess, sys, time
from pathlib import Path

SMOKE = "--smoke" in sys.argv
JAM = 6.0
B = Path("C:/Users/raffa/Documents/Kuliah/Computer Vision")
REPO = Path(__file__).resolve().parents[2]
DATA = B / "_roadspot_extract/raffa_dataset_eval/data"
LUTFI = B / "lutfi_preds/Prediksi Model (Lutfi)"
Q, M = REPO / "data/annotations/queries.json", REPO / "data/annotations/queries_manual_only.json"
NAME = "smoke-v3" if SMOKE else "yolo-v3"
RUN, PREDS = B / "runs" / NAME, (B / "runs/smoke-preds" if SMOKE else REPO / "preds")
GRID = (0.07, 0.3) if SMOKE else (0.01, 0.02, 0.03, 0.05, 0.07, 0.1, 0.15, 0.2, 0.3)
PATOKAN = 30.6  # Acc@0.5 val konfigurasi terbaik sekarang (yolo-v2 hybrid-fallback 0,07)


def lapor(teks):
    print(teks)
    with open(RUN / "ringkasan.txt", "a", encoding="utf-8") as f:
        f.write(teks + "\n")


def train():
    from ultralytics import YOLO
    selesai, last = RUN / "SELESAI", RUN / "weights/last.pt"
    if selesai.exists():
        return print("Training sudah selesai sebelumnya, lanjut evaluasi.")
    if last.exists():
        print("Melanjutkan training yang terputus.")
        YOLO(str(last)).train(resume=True)
    else:
        extra = dict(epochs=1, imgsz=320, fraction=0.002, device="cpu", batch=2) if SMOKE else dict(
            epochs=100, time=JAM, imgsz=960, device=0, batch=-1)
        YOLO(str(B / "runs/yolo11m.pt")).train(data=str(B / "yolo_export_v3/data.yaml"), patience=20, seed=42, workers=4,
                                 project=str(B / "runs"), name=NAME, exist_ok=True, plots=False, **extra)
    selesai.write_text(time.ctime())


def predict(queries, split, out, thr):
    cmd = [sys.executable, "scripts/run_yolo_predictions.py", "--weights", str(RUN / "weights/best.pt"), "--queries", str(queries),
           "--split", split, "--mode", "hybrid-fallback", "--min-score", "0.01", "--select-thr", str(thr),
           "--images-root", str(DATA), "--out", str(out)]
    subprocess.run(cmd + (["--limit", "5"] if SMOKE else []), cwd=REPO, check=True)


def evaluate(queries, split, out, preds):
    subprocess.run([sys.executable, "dataset_eval/scripts/evaluate.py", "--queries", str(queries), "--split", split, "--gallery", "0",
                    "--out", str(out), "--pred", *(f"{k}={v}" for k, v in preds.items())], cwd=REPO, check=True)


def acc(folder, name):
    rows = [r for r in csv.DictReader(open(folder / f"per_query_{name}.csv", encoding="utf-8")) if r["positive"] == "True"]
    return 100 * sum(r["hit50"] == "True" for r in rows) / len(rows)


def main():
    ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)  # cegah sleep selama script ini hidup
    import torch
    if not SMOKE and not torch.cuda.is_available():
        sys.exit("GPU tidak terdeteksi. Training dibatalkan.")
    train()
    PREDS.mkdir(parents=True, exist_ok=True)
    res = B / "runs/smoke-results" if SMOKE else REPO / "results"
    val = {f"v3-t{t}": PREDS / f"hybrid-fallback-{NAME}-t{t}_val.json" for t in GRID}
    for t, p in zip(GRID, val.values()):
        predict(Q, "val", p, t)
    evaluate(Q, "val", res / "eval_val_yolo-v3", val)
    skor = {t: acc(res / "eval_val_yolo-v3", f"v3-t{t}") for t in GRID}
    best = max(skor, key=skor.get)
    lapor(f"\nAcc@0.5 VAL per ambang: { {k: round(v, 1) for k, v in skor.items()} }")
    lapor(f"Terbaik di val: ambang {best} = {skor[best]:.1f} (patokan {PATOKAN})")
    if SMOKE:
        return print("SMOKE OK, test tidak disentuh.")
    if skor[best] <= PATOKAN:
        return lapor("Tidak lebih baik dari model sekarang di val, jadi test TIDAK dijalankan. Tetap pakai yolo-v2.")
    test = PREDS / f"hybrid-fallback-{NAME}_test.json"
    if not test.exists():  # prediksi test hanya dibuat sekali; evaluasinya boleh diulang
        predict(Q, "test", test, best)
    evaluate(Q, "test", res / "eval_test_yolo-v3", {"yolo-v3": test, "yolo-v2": PREDS / "hybrid-fallback-yolo-v2_test.json",
                                                    "gdino-v2": LUTFI / "gdino-v2_test.json"})
    man = PREDS / f"hybrid-fallback-{NAME}_manual.json"
    if not man.exists():
        predict(M, "test", man, best)
    evaluate(M, "test", res / "eval_manual_yolo-v3", {"yolo-v3": man})
    lapor(f"\n=== HASIL TEST yolo-v3: Acc@0.5 = {acc(res / 'eval_test_yolo-v3', 'yolo-v3'):.1f}% (yolo-v2 26,7%, Grounding DINO 15,2%)")
    lapor("Rincian: JalanTau-akurasi/results/eval_test_yolo-v3/summary.md")


if __name__ == "__main__":
    main()
