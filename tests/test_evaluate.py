import pytest

from src.evaluate import accuracy_at_iou, mean_iou, sample_ious


def test_sample_ious_counts_missing_prediction_as_zero():
    predictions = [(0, 0, 10, 10), None]
    ground_truths = [(0, 0, 10, 10), (0, 0, 10, 10)]
    assert sample_ious(predictions, ground_truths) == [1.0, 0.0]


def test_sample_ious_rejects_length_mismatch():
    with pytest.raises(ValueError, match="predictions"):
        sample_ious([(0, 0, 1, 1)], [])


def test_accuracy_at_iou_includes_threshold_boundary():
    assert accuracy_at_iou([0.5, 0.49, 0.9, 0.0], iou_threshold=0.5) == 0.5


def test_mean_iou_averages_all_samples():
    assert mean_iou([1.0, 0.0, 0.5]) == pytest.approx(0.5)


@pytest.mark.parametrize("metric", [accuracy_at_iou, mean_iou])
def test_metrics_reject_empty_input(metric):
    with pytest.raises(ValueError, match="zero samples"):
        metric([])
