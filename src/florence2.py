"""Florence-2 as a comparison model for evaluation (not used by the app).

Same input handling as ``src.predict.predict`` (validate_image + prepare_query), but the model is
``florence-community/Florence-2-large`` (MIT) through Transformers' native Florence-2 support.

Florence-2 generates boxes as text and gives no confidence score, so every box gets score 1.0.
A score threshold therefore has no effect, and the model can only "reject" a query by returning
no box at all.
"""

from __future__ import annotations

import threading

from PIL import Image

from src.predict import Detection, InferenceNotAvailableError, _clip_box
from src.prompts import prepare_query
from src.utils import validate_image

MODEL_ID = "florence-community/Florence-2-large"
TASKS = ("<CAPTION_TO_PHRASE_GROUNDING>", "<OPEN_VOCABULARY_DETECTION>")
DEFAULT_TASK = TASKS[0]
MAX_NEW_TOKENS = 256

_lock = threading.Lock()
_cache: dict[str, object] = {}


def _load_model():
    """Return (processor, model, device, dtype), loading them once per process."""
    if not _cache:
        with _lock:
            if not _cache:
                try:
                    import torch
                    from transformers import AutoProcessor, Florence2ForConditionalGeneration
                except ImportError as error:
                    raise InferenceNotAvailableError(
                        "Dependensi model (torch, transformers) belum terpasang."
                    ) from error
                device = "cuda" if torch.cuda.is_available() else "cpu"
                dtype = torch.float16 if device == "cuda" else torch.float32
                processor = AutoProcessor.from_pretrained(MODEL_ID)
                model = Florence2ForConditionalGeneration.from_pretrained(MODEL_ID, dtype=dtype)
                _cache.update(
                    processor=processor, model=model.to(device).eval(), device=device, dtype=dtype
                )
    return _cache["processor"], _cache["model"], _cache["device"], _cache["dtype"]


def model_device() -> str:
    return _load_model()[2]


def predict_florence2(image: Image.Image, query: str, task: str = DEFAULT_TASK) -> list[Detection]:
    """Boxes for ``query`` in ``image`` pixels, in the order Florence-2 generated them."""
    if task not in TASKS:
        raise ValueError(f"task must be one of {TASKS}, got {task!r}.")
    import torch

    image = validate_image(image)
    text = prepare_query(query)
    processor, model, device, dtype = _load_model()

    inputs = processor(text=task + text, images=image, return_tensors="pt").to(device, dtype)
    with torch.inference_mode():
        generated = model.generate(
            input_ids=inputs["input_ids"],
            pixel_values=inputs["pixel_values"],
            max_new_tokens=MAX_NEW_TOKENS,
            num_beams=3,
            do_sample=False,
        )
    decoded = processor.batch_decode(generated, skip_special_tokens=False)[0]
    parsed = processor.post_process_generation(
        decoded, task=task, image_size=(image.width, image.height)
    )[task]
    boxes = parsed.get("bboxes", [])
    labels = parsed.get("labels", parsed.get("bboxes_labels", [""] * len(boxes)))
    return [
        Detection(
            box=_clip_box(tuple(box), image.width, image.height),
            score=1.0,
            label=(label or text).strip(),
        )
        for box, label in zip(boxes, labels, strict=False)
    ]
