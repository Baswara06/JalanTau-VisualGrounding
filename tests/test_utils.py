import pytest
from PIL import Image

from src.utils import (
    MIN_IMAGE_SIDE,
    InvalidImageError,
    box_iou,
    downscale,
    draw_boxes,
    load_image,
    validate_image,
)


def test_load_image_rejects_missing_path():
    with pytest.raises(InvalidImageError, match="Unggah"):
        load_image(None)


def test_load_image_rejects_file_that_is_not_an_image(tmp_path):
    fake = tmp_path / "fake.jpg"
    fake.write_text("not an image")
    with pytest.raises(InvalidImageError, match="bukan gambar"):
        load_image(fake)


def test_load_image_rejects_truncated_image(tmp_path):
    path = tmp_path / "truncated.png"
    Image.new("RGB", (200, 200), "blue").save(path)
    path.write_bytes(path.read_bytes()[:100])
    with pytest.raises(InvalidImageError, match="bukan gambar"):
        load_image(path)


def test_load_image_returns_decoded_rgb_image(tmp_path):
    path = tmp_path / "road.png"
    Image.new("RGBA", (120, 80)).save(path)
    image = load_image(path)
    assert image.mode == "RGB"
    assert image.size == (120, 80)


def test_validate_image_rejects_missing_image():
    with pytest.raises(InvalidImageError, match="Unggah"):
        validate_image(None)


def test_validate_image_rejects_non_image():
    with pytest.raises(InvalidImageError, match="bukan gambar"):
        validate_image(b"not an image")


def test_validate_image_rejects_tiny_image():
    with pytest.raises(InvalidImageError, match="terlalu kecil"):
        validate_image(Image.new("RGB", (MIN_IMAGE_SIDE - 1, 200)))


@pytest.mark.parametrize("mode", ["RGBA", "L", "P"])
def test_validate_image_converts_to_rgb(mode):
    result = validate_image(Image.new(mode, (64, 64)))
    assert result.mode == "RGB"
    assert result.size == (64, 64)


def test_downscale_keeps_small_image_untouched():
    image = Image.new("RGB", (800, 600))
    assert downscale(image, max_side=1600) is image


def test_downscale_limits_longest_side_and_keeps_aspect_ratio():
    image = Image.new("RGB", (4000, 2000))
    result = downscale(image, max_side=1000)
    assert result.size == (1000, 500)
    assert image.size == (4000, 2000)


def test_box_iou_identical_boxes():
    assert box_iou((0, 0, 10, 10), (0, 0, 10, 10)) == 1.0


def test_box_iou_partial_overlap():
    # Intersection 5x10 = 50, union 100 + 100 - 50 = 150.
    assert box_iou((0, 0, 10, 10), (5, 0, 15, 10)) == pytest.approx(1 / 3)


@pytest.mark.parametrize("other", [(20, 20, 30, 30), (10, 0, 20, 10)])
def test_box_iou_disjoint_or_touching_boxes(other):
    assert box_iou((0, 0, 10, 10), other) == 0.0


def test_draw_boxes_returns_annotated_copy():
    image = Image.new("RGB", (100, 100), "white")
    result = draw_boxes(image, [((10, 20, 60, 80), "pothole 0.90")], color="#ff0000")

    assert result is not image
    assert image.getpixel((10, 50)) == (255, 255, 255)
    assert result.getpixel((10, 50)) == (255, 0, 0)
