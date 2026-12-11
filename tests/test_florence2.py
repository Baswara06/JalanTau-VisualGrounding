import pytest
from PIL import Image

import src.florence2 as florence2
from src.prompts import InvalidQueryError


class _FakeInputs(dict):
    def to(self, *args):
        return self


class _FakeProcessor:
    def __init__(self, parsed):
        self.parsed = parsed
        self.text = None

    def __call__(self, text, images, return_tensors):
        self.text = text
        return _FakeInputs(input_ids=None, pixel_values=None)

    def batch_decode(self, generated, skip_special_tokens):
        return ["<decoded>"]

    def post_process_generation(self, decoded, task, image_size):
        return {task: self.parsed}


class _FakeModel:
    def generate(self, **kwargs):
        return [[0]]


@pytest.fixture
def road_image():
    return Image.new("RGB", (640, 480), "gray")


@pytest.fixture
def fake_florence(monkeypatch):
    def _install(parsed):
        processor = _FakeProcessor(parsed)
        monkeypatch.setattr(
            florence2, "_load_model", lambda: (processor, _FakeModel(), "cpu", None)
        )
        return processor

    return _install


def test_rejects_unknown_task(road_image):
    with pytest.raises(ValueError, match="task"):
        florence2.predict_florence2(road_image, "lubang", task="<OD>")


def test_rejects_blank_query(road_image, fake_florence):
    fake_florence({"bboxes": [], "labels": []})
    with pytest.raises(InvalidQueryError):
        florence2.predict_florence2(road_image, "  ")


def test_returns_clipped_boxes_with_score_one(road_image, fake_florence):
    processor = fake_florence(
        {"bboxes": [[10, 20, 700, 300], [1, 1, 5, 5]], "labels": ["the pothole", ""]}
    )
    dets = florence2.predict_florence2(road_image, "Lubang", task="<OPEN_VOCABULARY_DETECTION>")

    assert processor.text == "<OPEN_VOCABULARY_DETECTION>pothole"
    assert [d.score for d in dets] == [1.0, 1.0]
    assert dets[0].box == (10, 20, 640, 300)
    assert dets[1].label == "pothole"


def test_no_boxes_means_empty_list(road_image, fake_florence):
    fake_florence({"bboxes": [], "labels": []})
    assert florence2.predict_florence2(road_image, "retak") == []
