import pytest
from PIL import Image

from src.predict import InferenceNotAvailableError, predict
from src.prompts import InvalidQueryError
from src.utils import InvalidImageError


@pytest.fixture
def road_image():
    return Image.new("RGB", (640, 480), "gray")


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


def test_predict_reports_missing_model_instead_of_returning_detections(road_image):
    with pytest.raises(InferenceNotAvailableError):
        predict(road_image, "lubang")
