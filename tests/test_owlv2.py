import pytest
from PIL import Image

import src.owlv2 as owl
from src.prompts import InvalidQueryError


class _Inputs(dict):
    def to(self, device):
        return self


class _Processor:
    def __init__(self, boxes, scores):
        self.boxes, self.scores, self.texts = boxes, scores, []

    def __call__(self, text, **kwargs):
        self.texts.append(text)
        return _Inputs()

    def post_process_grounded_object_detection(self, outputs, threshold, target_sizes):
        torch = pytest.importorskip("torch")
        return [{"boxes": torch.tensor(self.boxes), "scores": torch.tensor(self.scores)}]


@pytest.fixture
def fake_model(monkeypatch):
    pytest.importorskip("torch")

    def _install(boxes, scores):
        processor = _Processor(boxes, scores)
        monkeypatch.setattr(owl, "_load_model", lambda: (processor, lambda **kw: None, "cpu"))
        return processor

    return _install


@pytest.fixture
def road_image():
    return Image.new("RGB", (640, 480), "gray")


def test_predict_owlv2_sorts_clips_and_translates(road_image, fake_model):
    processor = fake_model([[0.0, 0.0, 10.0, 10.0], [-5.0, 0.0, 900.0, 100.0]], [0.2, 0.6])
    detections = owl.predict_owlv2(road_image, "lubang")
    assert [round(det.score, 1) for det in detections] == [0.6, 0.2]
    assert detections[0].box == (0.0, 0.0, 640.0, 100.0)
    assert processor.texts == [[["pothole"]]]


def test_predict_owlv2_returns_empty_list(road_image, fake_model):
    fake_model([], [])
    assert owl.predict_owlv2(road_image, "lubang") == []


def test_predict_owlv2_rejects_blank_query(road_image, fake_model):
    fake_model([], [])
    with pytest.raises(InvalidQueryError):
        owl.predict_owlv2(road_image, " ")
