import builtins

import pytest
from PIL import Image

import src.predict as predict_module
from src.predict import (
    Detection,
    InferenceNotAvailableError,
    predict,
    to_grounding_dino_prompt,
)
from src.prompts import InvalidQueryError
from src.utils import InvalidImageError


@pytest.fixture
def road_image():
    return Image.new("RGB", (640, 480), "gray")


@pytest.fixture
def fake_infer(monkeypatch):
    """Replace the model call so tests run without torch or downloaded weights."""
    calls = []
    raw = []

    def _fake(image, prompt, box_threshold):
        calls.append({"image": image, "prompt": prompt, "box_threshold": box_threshold})
        return list(raw)

    monkeypatch.setattr(predict_module, "_infer", _fake)
    return calls, raw


def test_predict_rejects_invalid_image():
    with pytest.raises(InvalidImageError):
        predict(None, "lubang")


def test_predict_rejects_blank_query(road_image):
    with pytest.raises(InvalidQueryError):
        predict(road_image, "   ")


@pytest.mark.parametrize("threshold", [-0.1, 1.5])
def test_predict_rejects_threshold_out_of_range(road_image, threshold):
    with pytest.raises(ValueError, match="score_threshold"):
        predict(road_image, "lubang", score_threshold=threshold)


def test_validation_happens_before_model_is_used(road_image, fake_infer):
    calls, _ = fake_infer
    with pytest.raises(InvalidQueryError):
        predict(road_image, "")
    assert calls == []


@pytest.mark.parametrize(
    ("prepared", "expected"),
    [
        ("pothole", "pothole."),
        ("Pothole.", "pothole."),
        ("  crack   on the road  ", "crack on the road."),
        ("pothole. crack", "pothole. crack."),
    ],
)
def test_to_grounding_dino_prompt(prepared, expected):
    assert to_grounding_dino_prompt(prepared) == expected


def test_predict_sends_translated_prompt_and_threshold(road_image, fake_infer):
    calls, _ = fake_infer
    predict(road_image, "Lubang besar", score_threshold=0.4)
    assert calls[0]["prompt"] == "large pothole."
    assert calls[0]["box_threshold"] == 0.4


def test_predict_returns_empty_list_when_nothing_matches(road_image, fake_infer):
    assert predict(road_image, "lubang") == []


def test_predict_sorts_clips_and_filters(road_image, fake_infer):
    _, raw = fake_infer
    raw.extend(
        [
            ((10.0, 20.0, 100.0, 120.0), 0.35, "pothole"),
            ((-5.0, 400.0, 700.0, 500.0), 0.8, "pothole"),
            ((0.0, 0.0, 5.0, 5.0), 0.1, "pothole"),
        ]
    )
    detections = predict(road_image, "lubang", score_threshold=0.3)

    assert [det.score for det in detections] == [0.8, 0.35]
    assert detections[0].box == (0.0, 400.0, 640.0, 480.0)
    assert all(isinstance(det, Detection) for det in detections)


def test_predict_uses_query_as_label_when_model_gives_none(road_image, fake_infer):
    _, raw = fake_infer
    raw.append(((1.0, 1.0, 50.0, 50.0), 0.9, "  "))
    assert predict(road_image, "retak buaya")[0].label == "alligator crack"


def test_missing_dependencies_raise_inference_not_available(road_image, monkeypatch):
    real_import = builtins.__import__

    def _no_transformers(name, *args, **kwargs):
        if name in {"torch", "transformers"}:
            raise ImportError(name)
        return real_import(name, *args, **kwargs)

    monkeypatch.setattr(predict_module, "_model_cache", {})
    monkeypatch.setattr(builtins, "__import__", _no_transformers)
    with pytest.raises(InferenceNotAvailableError):
        predict(road_image, "lubang")


def test_predict_keeps_every_box_when_there_is_much_damage(road_image, fake_infer):
    _, raw = fake_infer
    raw.extend(((i * 10.0, 0.0, i * 10.0 + 8, 8.0), 0.4 + i / 100, "pothole") for i in range(40))
    detections = predict(road_image, "lubang")
    assert len(detections) == 40
    assert [det.score for det in detections] == sorted(det.score for det in detections)[::-1]


def test_predict_clips_box_larger_than_the_image(road_image, fake_infer):
    _, raw = fake_infer
    raw.append(((-200.0, -200.0, 5000.0, 5000.0), 0.9, "crack"))
    assert predict(road_image, "retak")[0].box == (0.0, 0.0, 640.0, 480.0)


@pytest.mark.parametrize("size", [(32, 32), (8000, 4500)])
def test_predict_returns_boxes_in_input_pixels_for_extreme_sizes(fake_infer, size):
    _, raw = fake_infer
    raw.append(((0.0, 0.0, float(size[0]), float(size[1])), 0.9, "pothole"))
    detections = predict(Image.new("RGB", size), "lubang")
    assert detections[0].box == (0.0, 0.0, float(size[0]), float(size[1]))


def test_predict_rejects_image_smaller_than_minimum():
    with pytest.raises(InvalidImageError, match="terlalu kecil"):
        predict(Image.new("RGB", (20, 20)), "lubang")


def test_predict_accepts_grayscale_image(fake_infer):
    calls, _ = fake_infer
    predict(Image.new("L", (640, 480)), "lubang")
    assert calls[0]["image"].mode == "RGB"
