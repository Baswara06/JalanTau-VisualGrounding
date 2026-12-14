"""Inference interface shared by the Gradio app and the evaluation script.

Contract (keep it stable so app.py and evaluate.py need no changes when the
model is plugged in):

    predict(image, query, score_threshold) -> list[Detection]

- ``image`` is a PIL image; boxes are returned in that image's pixel coordinates.
- ``query`` is the raw user text; it is validated and prepared here so every
  caller gets identical preprocessing.
- Detections are sorted by descending score; an empty list means nothing matched.
- Invalid input raises InvalidImageError / InvalidQueryError / ValueError.
- InferenceNotAvailableError is raised when the model cannot be loaded
  (dependencies missing or weights not downloadable).

Model: Grounding DINO (Swin-T) through Hugging Face Transformers,
checkpoint ``IDEA-Research/grounding-dino-tiny`` (Apache-2.0). The model is loaded
lazily on the first call and cached for the lifetime of the process.

Query pipeline (src/prompts.py, then this module):

1. ``prepare_query()`` normalizes the text and translates Indonesian damage, position and
   size phrases ("lubang yang paling kiri" -> "leftmost pothole").
2. If the query names a damage class, the model is prompted with that class name only
   ("pothole."). Grounding DINO matches class names much better than whole sentences and does
   not understand position words, so those are applied afterwards as rules.
3. Boxes below ``score_threshold`` are dropped and overlapping boxes (IoU >= 0.5) are merged
   into the highest-scoring one.
4. If the query has a position or size relation ("leftmost", "largest", "nearest", "on the
   left side", ...), only the box that satisfies it is returned. Otherwise every remaining
   box is returned.

Queries that name no known damage class are sent to the model as a whole sentence.

``score_threshold`` is Grounding DINO's box threshold (max token similarity of a box). The
default and the rules were chosen on the val split (docs/decisions.md, 006).
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from PIL import Image

from src.prompts import damage_class, prepare_query, spatial_relation
from src.utils import Box, box_iou, validate_image

MODEL_ID = "IDEA-Research/grounding-dino-tiny"
DEFAULT_SCORE_THRESHOLD = 0.2
# Boxes overlapping a higher-scoring box at least this much are treated as the same damage.
OVERLAP_IOU = 0.5
# Minimum token score for a word of the prompt to appear in a detection's label.
# Only affects the label text, not which boxes are returned.
TEXT_THRESHOLD = 0.25


class InferenceNotAvailableError(RuntimeError):
    """Raised when the grounding model cannot be loaded."""


@dataclass(frozen=True)
class Detection:
    box: Box
    score: float
    label: str


def to_grounding_dino_prompt(prepared_query: str) -> str:
    """Grounding DINO expects lowercase phrases that end with a period ("pothole.")."""
    text = " ".join(prepared_query.lower().split()).rstrip(" .")
    return f"{text}."


_model_lock = threading.Lock()
_model_cache: dict[str, object] = {}


def _load_model():
    """Return (processor, model, device), loading them once per process."""
    if not _model_cache:
        with _model_lock:
            if not _model_cache:
                try:
                    import torch
                    from transformers import (
                        AutoModelForZeroShotObjectDetection,
                        AutoProcessor,
                    )
                except ImportError as error:
                    raise InferenceNotAvailableError(
                        "Dependensi model (torch, transformers) belum terpasang. "
                        "Jalankan: pip install -r requirements.txt"
                    ) from error

                device = "cuda" if torch.cuda.is_available() else "cpu"
                try:
                    processor = AutoProcessor.from_pretrained(MODEL_ID)
                    model = AutoModelForZeroShotObjectDetection.from_pretrained(MODEL_ID)
                except OSError as error:
                    raise InferenceNotAvailableError(
                        f"Model {MODEL_ID} gagal dimuat. Periksa koneksi internet untuk "
                        "unduhan pertama, lalu coba lagi."
                    ) from error
                _model_cache.update(
                    processor=processor, model=model.to(device).eval(), device=device
                )
    return _model_cache["processor"], _model_cache["model"], _model_cache["device"]


def model_device() -> str:
    """Device the model runs on ("cuda" or "cpu"); loads the model if needed."""
    return _load_model()[2]


def _infer(image: Image.Image, prompt: str, box_threshold: float) -> list[tuple[Box, float, str]]:
    """Run Grounding DINO and return raw (box, score, label) triples in image pixels."""
    # Load first: it turns a missing torch/transformers into InferenceNotAvailableError.
    processor, model, device = _load_model()
    import torch

    inputs = processor(images=image, text=prompt, return_tensors="pt").to(device)
    with torch.inference_mode():
        outputs = model(**inputs)
    result = processor.post_process_grounded_object_detection(
        outputs,
        inputs["input_ids"],
        threshold=box_threshold,
        text_threshold=TEXT_THRESHOLD,
        target_sizes=[(image.height, image.width)],
    )[0]
    # Transformers >= 4.51 puts strings in "text_labels"; "labels" is the older key.
    labels = result["text_labels"] if "text_labels" in result else result["labels"]
    return [
        (tuple(box), float(score), str(label))
        for box, score, label in zip(
            result["boxes"].tolist(), result["scores"].tolist(), labels, strict=True
        )
    ]


def _clip_box(box: Box, width: int, height: int) -> Box:
    x_min, y_min, x_max, y_max = box
    x_min, x_max = sorted((min(max(x_min, 0.0), width), min(max(x_max, 0.0), width)))
    y_min, y_max = sorted((min(max(y_min, 0.0), height), min(max(y_max, 0.0), height)))
    return (x_min, y_min, x_max, y_max)


def _merge_overlaps(detections: list[Detection]) -> list[Detection]:
    """Keep the highest-scoring box of every group that overlaps by OVERLAP_IOU or more."""
    kept: list[Detection] = []
    for det in detections:
        if all(box_iou(det.box, other.box) < OVERLAP_IOU for other in kept):
            kept.append(det)
    return kept


def _center_x(det: Detection) -> float:
    return (det.box[0] + det.box[2]) / 2


def _area(det: Detection) -> float:
    return (det.box[2] - det.box[0]) * (det.box[3] - det.box[1])


def _select(detections: list[Detection], relation: str, width: int) -> Detection:
    """The detection that satisfies ``relation``; ``detections`` is sorted by score."""
    if relation == "leftmost":
        return min(detections, key=_center_x)
    if relation == "rightmost":
        return max(detections, key=_center_x)
    if relation == "largest":
        return max(detections, key=_area)
    if relation == "smallest":
        return min(detections, key=_area)
    # The camera looks down the road, so nearer damage sits lower in the image.
    if relation == "nearest":
        return max(detections, key=lambda det: det.box[3])
    if relation == "farthest":
        return min(detections, key=lambda det: det.box[3])
    zones = {
        "left_side": lambda x: x < width / 3,
        "right_side": lambda x: x > 2 * width / 3,
        "middle": lambda x: width / 3 <= x <= 2 * width / 3,
    }
    in_zone = [det for det in detections if zones[relation](_center_x(det))]
    return (in_zone or detections)[0]


def predict(
    image: Image.Image,
    query: str,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
) -> list[Detection]:
    """Locate regions in ``image`` that match ``query``."""
    if not 0.0 <= score_threshold <= 1.0:
        raise ValueError(f"score_threshold must be within [0, 1], got {score_threshold}.")

    image = validate_image(image)
    prepared = prepare_query(query)
    damage = damage_class(prepared)
    prompt = to_grounding_dino_prompt(damage or prepared)
    fallback_label = prompt.rstrip(".")

    detections = sorted(
        (
            Detection(
                box=_clip_box(box, image.width, image.height),
                score=score,
                label=label.strip() or fallback_label,
            )
            for box, score, label in _infer(image, prompt, score_threshold)
            if score >= score_threshold
        ),
        key=lambda det: det.score,
        reverse=True,
    )
    if damage is None:
        return detections

    detections = _merge_overlaps(detections)
    relation = spatial_relation(prepared)
    if relation and detections:
        return [_select(detections, relation, image.width)]
    return detections
