"""Grounding metrics computed from predicted and ground-truth boxes.

Each evaluation sample is one (image, query) pair with exactly one ground-truth
box. The prediction for a sample is the top-scoring box returned by predict(),
or None when the model found nothing; a missing prediction counts as IoU 0.

Loading annotations and running predict() over the test set will be added once
the annotation format in data/README.md is agreed.
"""

from collections.abc import Sequence

from src.utils import Box, box_iou


def sample_ious(predictions: Sequence[Box | None], ground_truths: Sequence[Box]) -> list[float]:
    """IoU of each prediction with its ground truth, in sample order."""
    if len(predictions) != len(ground_truths):
        raise ValueError(
            f"Got {len(predictions)} predictions for {len(ground_truths)} ground-truth boxes."
        )
    return [
        0.0 if predicted is None else box_iou(predicted, truth)
        for predicted, truth in zip(predictions, ground_truths, strict=True)
    ]


def accuracy_at_iou(ious: Sequence[float], iou_threshold: float = 0.5) -> float:
    """Fraction of samples whose IoU reaches the threshold (Acc@IoU)."""
    if not ious:
        raise ValueError("Cannot compute accuracy over zero samples.")
    return sum(iou >= iou_threshold for iou in ious) / len(ious)


def mean_iou(ious: Sequence[float]) -> float:
    """Average IoU over all samples, misses included."""
    if not ious:
        raise ValueError("Cannot compute mean IoU over zero samples.")
    return sum(ious) / len(ious)
