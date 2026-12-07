from pathlib import Path

import gradio as gr
import pytest
from gradio.data_classes import ImageData
from PIL import Image

from app import build_app, find_example_images, report_undecodable_uploads, search


@pytest.fixture
def road_photo(tmp_path):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    return str(path)


def test_search_reports_missing_image():
    image, message = search(None, "lubang", 0.3)
    assert image is None
    assert "Input tidak valid" in message


def test_search_reports_non_image_file(tmp_path):
    fake = tmp_path / "fake.jpg"
    fake.write_text("not an image")
    image, message = search(str(fake), "lubang", 0.3)
    assert image is None
    assert "bukan gambar" in message


@pytest.fixture
def image_input():
    component = gr.Image(type="filepath")
    report_undecodable_uploads(component)
    return component


def test_undecodable_upload_becomes_user_error(image_input, tmp_path):
    fake = tmp_path / "fake.jpg"
    fake.write_text("not an image")
    with pytest.raises(gr.Error, match="bukan gambar"):
        image_input.preprocess(ImageData(path=str(fake), orig_name="fake.jpg"))


def test_valid_upload_passes_through(image_input, road_photo):
    assert image_input.preprocess(ImageData(path=road_photo, orig_name="road.jpg")) == road_photo


def test_search_reports_blank_query(road_photo):
    image, message = search(road_photo, "  ", 0.3)
    assert image is None
    assert "Input tidak valid" in message


def test_search_shows_input_and_explains_missing_model(road_photo):
    image, message = search(road_photo, "lubang", 0.3)
    assert image is not None
    assert image.size == (320, 240)
    assert "belum tersedia" in message


def test_find_example_images_lists_only_images_sorted(tmp_path):
    for name in ["b.png", "a.JPG", "notes.txt", "c.webp"]:
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "nested.jpg").mkdir()
    found = find_example_images(tmp_path)
    assert [Path(path).name for path in found] == ["a.JPG", "b.png", "c.webp"]


def test_find_example_images_handles_missing_folder(tmp_path):
    assert find_example_images(tmp_path / "missing") == []


def test_app_builds_with_and_without_example_images(monkeypatch, road_photo):
    monkeypatch.setattr("app.find_example_images", lambda: [])
    build_app()
    monkeypatch.setattr("app.find_example_images", lambda: [road_photo])
    build_app()
