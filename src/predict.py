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

Query pipeline: ``prepare_query()`` (normalize + translate Indonesian damage terms,
src/prompts.py) -> ``to_grounding_dino_prompt()`` (lowercase, ends with a period).

``score_threshold`` is Grounding DINO's box threshold (max token similarity of a box).
Pass 0.0 to get every box the model proposes, e.g. for threshold selection on val.
"""

from __future__ import annotations

import threading
from dataclasses import dataclass

from PIL import Image

from src.prompts import prepare_query
from src.utils import Box, validate_image

MODEL_ID = "IDEA-Research/grounding-dino-tiny"
DEFAULT_SCORE_THRESHOLD = 0.3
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


def predict(
    image: Image.Image,
    query: str,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
) -> list[Detection]:
    """Locate regions in ``image`` that match ``query``."""
    if not 0.0 <= score_threshold <= 1.0:
        raise ValueError(f"score_threshold must be within [0, 1], got {score_threshold}.")

    image = validate_image(image)
    prompt = to_grounding_dino_prompt(prepare_query(query))
    fallback_label = prompt.rstrip(".")

    detections = [
        Detection(
            box=_clip_box(box, image.width, image.height),
            score=score,
            label=label.strip() or fallback_label,
        )
        for box, score, label in _infer(image, prompt, score_threshold)
        if score >= score_threshold
    ]
    return sorted(detections, key=lambda det: det.score, reverse=True)
