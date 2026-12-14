"""OWLv2 as a second comparison model for evaluation (not used by the app).

Same input handling as ``src.predict.predict`` (validate_image + prepare_query), with
``google/owlv2-base-patch16-ensemble`` (Apache-2.0) through Transformers.

OWLv2 is an open-vocabulary detector: the whole query is passed as a single text label. Its
CLIP text encoder reads at most 16 tokens, so longer sentences are truncated.
"""

from __future__ import annotations

import threading

from PIL import Image

from src.predict import Detection, InferenceNotAvailableError, _clip_box
from src.prompts import prepare_query
from src.utils import validate_image

MODEL_ID = "google/owlv2-base-patch16-ensemble"
# OWLv2 scores run much lower than Grounding DINO's, so the saved predictions keep more.
DEFAULT_MIN_SCORE = 0.01

_lock = threading.Lock()
_cache: dict[str, object] = {}


def _load_model():
    """Return (processor, model, device), loading them once per process."""
    if not _cache:
        with _lock:
            if not _cache:
                try:
                    import torch
                    from transformers import Owlv2ForObjectDetection, Owlv2Processor
                except ImportError as error:
                    raise InferenceNotAvailableError(
                        "Dependensi model (torch, transformers) belum terpasang."
                    ) from error
                device = "cuda" if torch.cuda.is_available() else "cpu"
                processor = Owlv2Processor.from_pretrained(MODEL_ID)
                model = Owlv2ForObjectDetection.from_pretrained(MODEL_ID)
                _cache.update(processor=processor, model=model.to(device).eval(), device=device)
    return _cache["processor"], _cache["model"], _cache["device"]


def model_device() -> str:
    return _load_model()[2]


def predict_owlv2(
    image: Image.Image, query: str, score_threshold: float = DEFAULT_MIN_SCORE
) -> list[Detection]:
    """Boxes for ``query`` in ``image`` pixels, sorted by descending score."""
    if not 0.0 <= score_threshold <= 1.0:
        raise ValueError(f"score_threshold must be within [0, 1], got {score_threshold}.")

    image = validate_image(image)
    text = prepare_query(query)
    processor, model, device = _load_model()
    import torch

    inputs = processor(
        text=[[text]],
        images=image,
        return_tensors="pt",
        padding="max_length",
        truncation=True,
    ).to(device)
    with torch.inference_mode():
        outputs = model(**inputs)
    result = processor.post_process_grounded_object_detection(
        outputs, threshold=score_threshold, target_sizes=[(image.height, image.width)]
    )[0]
    detections = [
        Detection(
            box=_clip_box(tuple(box), image.width, image.height), score=float(score), label=text
        )
        for box, score in zip(result["boxes"].tolist(), result["scores"].tolist(), strict=True)
        if score >= score_threshold
    ]
    return sorted(detections, key=lambda det: det.score, reverse=True)
