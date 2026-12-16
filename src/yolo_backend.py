"""YOLO11 hybrid backend: fine-tuned detector boxes + the position/size rules of src/predict.py.

Why it exists: on the test split the zero-shot Grounding DINO reaches Acc@0.5 15.2%, while YOLO11m
fine-tuned on road damage with the "hybrid-fallback" rule below reaches 36.9%
(docs/hasil_peningkatan.md). This module lets the app use that pipeline.

The detector only knows the four damage classes, so a query must name one (in English or
Indonesian, see src/prompts.py); a query without a known class returns no detection.

Pipeline for one query ("hybrid-fallback", the configuration evaluated in the report):

1. Run YOLO once on the image (every box with confidence >= MIN_CONFIDENCE).
2. Keep the boxes of the damage class named in the query.
3. No position/size word: return the boxes at or above ``score_threshold`` (or the best box when
   none reaches it, so the evaluated top-1 answer is always shown).
4. With a position/size word ("leftmost", "largest", ...): apply the same rule as Grounding DINO
   (``_select``) to the boxes at or above ``score_threshold``; when none is that confident, use
   the best box.

``DEFAULT_SCORE_THRESHOLD`` (0.03) was tuned on the val split for the yolo-v3 weights: the best of
the grid 0.01-0.3 (Acc@0.5 val 33.5%), see results/eval_val_yolo-v3/ and docs/hasil_peningkatan.md.
Weights are not versioned (*.pt is git-ignored); see README for where to put them.
"""

from __future__ import annotations

import os
import threading
from pathlib import Path

from PIL import Image

from src.predict import (
    Detection,
    InferenceNotAvailableError,
    _clip_box,
    _merge_overlaps,
    _select,
)
from src.prompts import damage_class, prepare_query, spatial_relation
from src.utils import validate_image

ROOT = Path(__file__).resolve().parents[1]
WEIGHTS_ENV = "ROADSPOT_YOLO_WEIGHTS"
DEFAULT_WEIGHTS = ROOT / "models" / "roadspot-yolo.pt"
IMAGE_SIZE = 960
# Raw detector threshold; the user-facing threshold is applied afterwards (as in the evaluation).
MIN_CONFIDENCE = 0.01
DEFAULT_SCORE_THRESHOLD = 0.03
MODEL_NAME = "yolo11m-hybrid"

YOLO_CLASSES = ["D00", "D10", "D20", "D40"]
# Class names in src/prompts.py -> dataset codes (a "crack" without a type means any crack type).
NAME_TO_CODES = {
    "longitudinal crack": {"D00"},
    "transverse crack": {"D10"},
    "alligator crack": {"D20"},
    "pothole": {"D40"},
    "crack": {"D00", "D10", "D20"},
}
CODE_TO_LABEL = {
    "D00": "longitudinal crack",
    "D10": "transverse crack",
    "D20": "alligator crack",
    "D40": "pothole",
}

Raw = list[tuple[str, tuple, float]]


def weights_path() -> Path:
    return Path(os.environ.get(WEIGHTS_ENV) or DEFAULT_WEIGHTS)


def answer(
    raw: Raw,
    prepared: str,
    width: int,
    mode: str,
    select_thr: float = 0.0,
) -> list[Detection]:
    """Detections for one prepared query, given every YOLO box (class, box, score) of the image.

    Modes: ``yolo`` (class boxes only), ``hybrid`` and ``hybrid-fallback`` (see module docstring).
    """
    name = damage_class(prepared)
    if name is None:
        return []
    dets = sorted(
        (Detection(box=b, score=s, label=c) for c, b, s in raw if c in NAME_TO_CODES[name]),
        key=lambda det: det.score,
        reverse=True,
    )
    if mode == "yolo":
        return dets
    relation = spatial_relation(prepared)
    if mode == "hybrid-fallback":
        if not relation:
            return dets
        confident = _merge_overlaps([det for det in dets if det.score >= select_thr])
        return [_select(confident, relation, width)] if confident else dets[:1]
    dets = _merge_overlaps(dets)
    return [_select(dets, relation, width)] if relation and dets else dets


_model_lock = threading.Lock()
_model_cache: dict[str, object] = {}


def _load_model():
    """Return the YOLO model, loading it once per process."""
    if not _model_cache:
        with _model_lock:
            if not _model_cache:
                path = weights_path()
                if not path.is_file():
                    raise InferenceNotAvailableError(
                        f"Bobot YOLO tidak ditemukan di {path}. Letakkan file bobot di sana atau "
                        f"isi variabel lingkungan {WEIGHTS_ENV}."
                    )
                try:
                    from ultralytics import YOLO
                except ImportError as error:
                    raise InferenceNotAvailableError(
                        "Paket ultralytics belum terpasang (pip install -r requirements-yolo.txt)."
                    ) from error
                _model_cache["model"] = YOLO(str(path))
                _model_cache["run_lock"] = threading.Lock()
    return _model_cache["model"], _model_cache["run_lock"]


def _infer(image: Image.Image) -> Raw:
    """Every YOLO box of the image as (class code, xyxy box, confidence)."""
    model, run_lock = _load_model()
    with run_lock:
        result = model.predict(image, imgsz=IMAGE_SIZE, conf=MIN_CONFIDENCE, verbose=False)[0]
    return [
        (YOLO_CLASSES[int(cls)], tuple(float(v) for v in box), float(score))
        for box, cls, score in zip(
            result.boxes.xyxy.tolist(),
            result.boxes.cls.tolist(),
            result.boxes.conf.tolist(),
            strict=True,
        )
    ]


def predict(
    image: Image.Image,
    query: str,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
) -> list[Detection]:
    """Same contract as src.predict.predict, answered by the YOLO hybrid pipeline."""
    if not 0.0 <= score_threshold <= 1.0:
        raise ValueError(f"score_threshold must be within [0, 1], got {score_threshold}.")

    image = validate_image(image)
    prepared = prepare_query(query)
    if damage_class(prepared) is None:
        return []

    raw = [
        (code, _clip_box(box, image.width, image.height), score)
        for code, box, score in _infer(image)
    ]
    dets = answer(raw, prepared, image.width, "hybrid-fallback", score_threshold)
    if not spatial_relation(prepared):
        dets = [det for det in dets if det.score >= score_threshold] or dets[:1]
    return [Detection(box=det.box, score=det.score, label=CODE_TO_LABEL[det.label]) for det in dets]
