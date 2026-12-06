"""Inference interface shared by the Gradio app and the evaluation script.

Contract (keep it stable so app.py and evaluate.py need no changes when the
model is plugged in):

    predict(image, query, score_threshold) -> list[Detection]

- ``image`` is a PIL image; boxes are returned in that image's pixel coordinates.
- ``query`` is the raw user text; it is validated and prepared here so every
  caller gets identical preprocessing.
- Detections are sorted by descending score; an empty list means nothing matched.
- Invalid input raises InvalidImageError / InvalidQueryError / ValueError.
- InferenceNotAvailableError is raised until a model is integrated.
"""

from dataclasses import dataclass

from PIL import Image

from src.prompts import prepare_query
from src.utils import Box, validate_image

DEFAULT_SCORE_THRESHOLD = 0.3


class InferenceNotAvailableError(RuntimeError):
    """Raised while no grounding model is integrated."""


@dataclass(frozen=True)
class Detection:
    box: Box
    score: float
    label: str


def predict(
    image: Image.Image,
    query: str,
    score_threshold: float = DEFAULT_SCORE_THRESHOLD,
) -> list[Detection]:
    """Locate regions in ``image`` that match ``query``."""
    if not 0.0 <= score_threshold <= 1.0:
        raise ValueError(f"score_threshold must be within [0, 1], got {score_threshold}.")

    validate_image(image)
    prepare_query(query)

    raise InferenceNotAvailableError(
        "Model grounding belum diintegrasikan. Input sudah valid, "
        "tetapi deteksi belum bisa dijalankan."
    )
