"""The three experiments, read from the committed evaluation summaries so numbers stay traceable."""

from __future__ import annotations

from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results"

# (title, summary file, {row name in the table: label shown})
EXPERIMENTS = [
    (
        "Eksperimen 1: model zero-shot",
        "eval_test_semua/summary.md",
        {"gdino-v2": "Grounding DINO + aturan", "owlv2": "OWLv2", "florence2": "Florence-2"},
    ),
    (
        "Eksperimen 2: YOLO11m dilatih (408 citra) + aturan",
        "eval_test_yolo-v3/summary.md",
        {"yolo-v2": "yolo-v2 + aturan"},
    ),
    (
        "Eksperimen 3: data latih diperluas + aturan",
        "eval_test_yolo-v3/summary.md",
        {"yolo-v3": "yolo-v3 + aturan"},
    ),
]
COLUMNS = [
    "Acc@0.25",
    "Acc@0.5",
    "Acc@0.75",
    "mIoU",
    "AnyHit@0.5",
    "BoxPrec@0.5",
    "NoPred",
    "RejAcc",
    "Latency (ms)",
]


def _main_table(text: str) -> dict[str, dict[str, str]]:
    """Rows of the first markdown table, keyed by model name."""
    header, rows = None, {}
    for line in text.splitlines():
        if line.startswith("|"):
            cells = [c.strip() for c in line.strip("|").split("|")]
            if header is None:
                header = cells
            elif not set(cells[0]) <= set("-: "):
                rows[cells[0]] = dict(zip(header, cells, strict=False))
        elif header is not None:
            break
    return rows


def load() -> list[dict]:
    experiments = []
    for title, path, models in EXPERIMENTS:
        table = _main_table((RESULTS / path).read_text(encoding="utf-8"))
        rows = []
        for name, label in models.items():
            metrics = {column: table[name].get(column, "-") for column in COLUMNS}
            latency = float(metrics["Latency (ms)"])
            metrics["FPS"] = f"{1000 / latency:.1f}"
            rows.append({"model": label, "metrik": metrics})
        experiments.append({"judul": title, "sumber": f"results/{path}", "baris": rows})
    return experiments
