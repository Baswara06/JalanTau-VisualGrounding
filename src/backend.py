"""Chooses the inference backend used by the app: Grounding DINO or the YOLO hybrid.

``ROADSPOT_BACKEND`` selects it:

- ``auto`` (default): YOLO hybrid when the weights file and ultralytics are present, otherwise
  Grounding DINO, so a fresh clone keeps working with no extra files.
- ``dino``: always Grounding DINO (zero-shot, src/predict.py).
- ``yolo-hybrid``: always the YOLO hybrid (src/yolo_backend.py); the app reports "Deteksi belum
  tersedia" if the weights are missing.

Only the app imports this module. The evaluation scripts keep calling src/predict.py directly,
so their results do not depend on this setting.
"""

from __future__ import annotations

import importlib.util
import os

from src import predict as dino
from src.predict import InferenceNotAvailableError

BACKEND_ENV = "ROADSPOT_BACKEND"
CHOICES = ("auto", "dino", "yolo-hybrid")

__all__ = [
    "BACKEND",
    "DEFAULT_SCORE_THRESHOLD",
    "MODEL_NAME",
    "InferenceNotAvailableError",
    "predict",
    "resolve_backend",
]


def resolve_backend(choice: str | None, weights_exist: bool, ultralytics_installed: bool) -> str:
    """ "dino" or "yolo-hybrid" for the requested ``choice``."""
    choice = (choice or "auto").strip().lower()
    if choice not in CHOICES:
        raise ValueError(f"{BACKEND_ENV} must be one of {', '.join(CHOICES)}, got {choice!r}.")
    if choice == "auto":
        return "yolo-hybrid" if weights_exist and ultralytics_installed else "dino"
    return choice


def _resolve_from_environment() -> str:
    from src.yolo_backend import weights_path

    return resolve_backend(
        os.environ.get(BACKEND_ENV),
        weights_exist=weights_path().is_file(),
        ultralytics_installed=importlib.util.find_spec("ultralytics") is not None,
    )


BACKEND = _resolve_from_environment()

if BACKEND == "yolo-hybrid":
    from src.yolo_backend import DEFAULT_SCORE_THRESHOLD, MODEL_NAME, predict
else:
    DEFAULT_SCORE_THRESHOLD = dino.DEFAULT_SCORE_THRESHOLD
    MODEL_NAME = dino.MODEL_ID.split("/")[-1]
    predict = dino.predict
