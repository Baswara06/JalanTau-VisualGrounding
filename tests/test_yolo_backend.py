import threading
from types import SimpleNamespace

import pytest
from PIL import Image

from src import yolo_backend
from src.backend import resolve_backend
from src.predict import InferenceNotAvailableError
from src.utils import InvalidImageError


class FakeTensor(list):
    def tolist(self):
        return list(self)


class FakeModel:
    """Stands in for ultralytics.YOLO: returns the given (class index, box, confidence) triples."""

    def __init__(self, found):
        self.found = found
        self.calls = []

    def predict(self, image, **kwargs):
        self.calls.append(kwargs)
        boxes = SimpleNamespace(
            xyxy=FakeTensor([box for _, box, _ in self.found]),
            cls=FakeTensor([cls for cls, _, _ in self.found]),
            conf=FakeTensor([score for _, _, score in self.found]),
        )
        return [SimpleNamespace(boxes=boxes)]


# Class index 3 = D40 (pothole), 0 = D00 (longitudinal crack). Image below is 1000 x 400.
LEFT = (3, (10.0, 100.0, 110.0, 200.0), 0.05)
MIDDLE = (3, (400.0, 100.0, 500.0, 200.0), 0.30)
RIGHT = (3, (800.0, 100.0, 900.0, 200.0), 0.60)
CRACK = (0, (0.0, 300.0, 900.0, 380.0), 0.90)
IMAGE = Image.new("RGB", (1000, 400))


@pytest.fixture
def run(monkeypatch):
    def _run(found, query, threshold=0.07):
        model = FakeModel(found)
        monkeypatch.setattr(yolo_backend, "_load_model", lambda: (model, threading.Lock()))
        return yolo_backend.predict(IMAGE, query, threshold), model

    return _run


def test_position_rule_picks_among_confident_boxes(run):
    detections, _ = run([LEFT, MIDDLE, RIGHT, CRACK], "the leftmost pothole", threshold=0.1)
    assert [det.box for det in detections] == [MIDDLE[1]]


def test_position_rule_falls_back_to_best_box_when_none_is_confident(run):
    detections, _ = run([LEFT, MIDDLE, RIGHT], "the leftmost pothole", threshold=0.95)
    assert [det.box for det in detections] == [RIGHT[1]]


def test_without_position_word_shows_boxes_above_threshold_by_score(run):
    detections, _ = run([LEFT, MIDDLE, RIGHT, CRACK], "pothole", threshold=0.2)
    assert [det.box for det in detections] == [RIGHT[1], MIDDLE[1]]


def test_without_position_word_still_shows_best_box_below_threshold(run):
    detections, _ = run([LEFT, MIDDLE], "pothole", threshold=0.95)
    assert [det.box for det in detections] == [MIDDLE[1]]


def test_only_the_named_class_is_returned_with_a_readable_label(run):
    detections, _ = run([RIGHT, CRACK], "longitudinal crack")
    assert [(det.label, det.box) for det in detections] == [("longitudinal crack", CRACK[1])]


def test_indonesian_query_is_understood(run):
    detections, _ = run([LEFT, MIDDLE, RIGHT], "lubang yang paling kiri", threshold=0.01)
    assert [det.box for det in detections] == [LEFT[1]]


def test_query_without_a_known_damage_class_returns_nothing_and_skips_the_model(run):
    detections, model = run([RIGHT], "white car")
    assert detections == []
    assert model.calls == []


def test_no_matching_box_returns_nothing(run):
    detections, _ = run([CRACK], "the leftmost pothole")
    assert detections == []


def test_boxes_are_clipped_to_the_image(run):
    detections, _ = run([(3, (-20.0, -5.0, 1200.0, 500.0), 0.5)], "pothole")
    assert detections[0].box == (0.0, 0.0, 1000.0, 400.0)


def test_detector_is_asked_for_every_box_at_the_evaluated_image_size(run):
    _, model = run([RIGHT], "pothole")
    assert model.calls == [{"imgsz": 960, "conf": 0.01, "verbose": False}]


def test_invalid_threshold_and_image_are_rejected():
    with pytest.raises(ValueError, match="score_threshold"):
        yolo_backend.predict(IMAGE, "pothole", 1.5)
    with pytest.raises(InvalidImageError):
        yolo_backend.predict("not an image", "pothole")


def test_missing_weights_raise_inference_not_available(monkeypatch, tmp_path):
    monkeypatch.setattr(yolo_backend, "_model_cache", {})
    monkeypatch.setenv(yolo_backend.WEIGHTS_ENV, str(tmp_path / "nope.pt"))
    with pytest.raises(InferenceNotAvailableError, match="Bobot YOLO"):
        yolo_backend.predict(IMAGE, "pothole")


@pytest.mark.parametrize(
    ("choice", "weights", "ultralytics", "expected"),
    [
        (None, True, True, "yolo-hybrid"),
        ("auto", True, True, "yolo-hybrid"),
        ("auto", False, True, "dino"),
        ("auto", True, False, "dino"),
        ("dino", True, True, "dino"),
        ("YOLO-hybrid", False, False, "yolo-hybrid"),
    ],
)
def test_resolve_backend(choice, weights, ultralytics, expected):
    assert resolve_backend(choice, weights, ultralytics) == expected


def test_resolve_backend_rejects_unknown_choice():
    with pytest.raises(ValueError, match="ROADSPOT_BACKEND"):
        resolve_backend("gpt", True, True)
