from pathlib import Path

import gradio as gr
import pytest
from fastapi.testclient import TestClient
from gradio.data_classes import ImageData
from PIL import Image

from app import (
    DEMO_PAIRS_BY_BACKEND,
    build_app,
    build_server,
    find_demo_pairs,
    find_example_images,
    find_limit_pairs,
    query_from_url,
    report_undecodable_uploads,
    search,
    show_photo,
)


@pytest.fixture
def road_photo(tmp_path):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    return str(path)


def test_search_reports_missing_image():
    image, message, _ = search(None, "lubang", 0.3)
    assert "v-empty" in image
    assert "Input tidak valid" in message


def test_search_reports_non_image_file(tmp_path):
    fake = tmp_path / "fake.jpg"
    fake.write_text("not an image")
    image, message, _ = search(str(fake), "lubang", 0.3)
    assert "v-empty" in image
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
    image, message, _ = search(road_photo, "  ", 0.3)
    assert 'viewBox="0 0 320 240"' in image  # the photo stays visible
    assert "Input tidak valid" in message


def test_search_shows_input_and_explains_missing_model(road_photo, monkeypatch):
    from src.predict import InferenceNotAvailableError

    def _unavailable(image, query, threshold):
        raise InferenceNotAvailableError("Model belum tersedia.")

    monkeypatch.setattr("app.predict", _unavailable)
    image, message, _ = search(road_photo, "lubang", 0.3)
    assert 'viewBox="0 0 320 240"' in image
    assert 'class="v-box"' not in image
    assert "belum tersedia" in message


def test_find_example_images_lists_only_images_sorted(tmp_path):
    for name in ["b.png", "a.JPG", "notes.txt", "c.webp"]:
        (tmp_path / name).write_bytes(b"")
    (tmp_path / "nested.jpg").mkdir()
    found = find_example_images(tmp_path)
    assert [Path(path).name for path in found] == ["a.JPG", "b.png", "c.webp"]


def test_find_example_images_handles_missing_folder(tmp_path):
    assert find_example_images(tmp_path / "missing") == []


def test_find_demo_pairs_keeps_only_pairs_whose_photo_exists(tmp_path, monkeypatch):
    monkeypatch.setattr("app.DEMO_PAIRS", DEMO_PAIRS_BY_BACKEND["dino"])
    (tmp_path / "rddc_4709.jpg").write_bytes(b"")
    pairs = find_demo_pairs(tmp_path)
    assert [sentence for _, sentence in pairs] == ["lubang yang paling kanan", "lubang terbesar"]
    assert all(Path(path).name == "rddc_4709.jpg" for path, _ in pairs)


def test_find_demo_pairs_handles_missing_folder(tmp_path):
    assert find_demo_pairs(tmp_path / "missing") == []


@pytest.mark.parametrize("backend", sorted(DEMO_PAIRS_BY_BACKEND))
def test_every_demo_pair_has_its_photo_in_examples(backend, monkeypatch):
    monkeypatch.setattr("app.DEMO_PAIRS", DEMO_PAIRS_BY_BACKEND[backend])
    assert len(find_demo_pairs()) == len(DEMO_PAIRS_BY_BACKEND[backend])


def test_find_limit_pairs_skips_missing_photos(tmp_path, monkeypatch):
    monkeypatch.setattr("app.LIMIT_PAIRS", [("a.jpg", "lubang"), ("missing.jpg", "lubang")])
    (tmp_path / "a.jpg").write_bytes(b"")
    assert find_limit_pairs(tmp_path) == [[str(tmp_path / "a.jpg"), "lubang"]]


def test_yolo_backend_asks_for_a_damage_type_when_none_is_named(road_photo, monkeypatch):
    monkeypatch.setattr("app.BACKEND", "yolo-hybrid")
    monkeypatch.setattr("app.predict", lambda image, query, threshold: [])
    _, message, _ = search(road_photo, "kerusakan jalan", 0.03)
    assert "Sebutkan jenis kerusakannya" in message
    _, message, _ = search(road_photo, "lubang", 0.03)
    assert "Tidak ada temuan" in message


def test_app_builds_with_and_without_example_images(monkeypatch, road_photo):
    monkeypatch.setattr("app.find_example_images", lambda: [])
    build_app()
    monkeypatch.setattr("app.find_example_images", lambda: [road_photo])
    build_app()


def test_search_lists_detections_and_escapes_labels(monkeypatch, road_photo):
    from src.predict import Detection

    detections = [
        Detection(box=(10, 10, 100, 80), score=0.91, label="<b>pothole</b>"),
        Detection(box=(150, 60, 200, 120), score=0.42, label="crack"),
    ]
    monkeypatch.setattr("app.predict", lambda image, query, threshold: detections)
    image, message, analysis = search(road_photo, "lubang", 0.3)
    assert image.count('class="v-box"') == 2
    assert 'x="10.0" y="10.0" width="90.0" height="70.0"' in image
    assert "<b>pothole" not in image
    assert "2 temuan" in message
    assert "0,91" in analysis and "0,42" in analysis
    assert "<b>pothole</b>" not in analysis
    assert "&lt;b&gt;pothole&lt;/b&gt;" in analysis
    assert analysis.count("data-find=") == 2


def test_search_explains_empty_result(monkeypatch, road_photo):
    monkeypatch.setattr("app.predict", lambda image, query, threshold: [])
    _, message, _ = search(road_photo, "lubang", 0.45)
    assert "Tidak ada temuan" in message
    assert "0.45" in message


def test_status_card_escapes_text():
    from ui import status_card

    card = status_card("error", "<script>x</script>", "a < b", meta="1 ms")
    assert "<script>" not in card
    assert "&lt;script&gt;" in card and "a &lt; b" in card


def test_landing_links_to_workspace_without_login():
    client = TestClient(build_server())
    landing = client.get("/")
    assert landing.status_code == 200
    assert 'href="/app/"' in landing.text
    assert client.get("/app/").status_code == 200
    assert client.get("/static/hero.jpg").status_code == 200


def test_query_from_url_prefills_description():
    request = gr.Request(query_params={"q": "retak buaya"})
    assert query_from_url(request) == "retak buaya"
    assert query_from_url(gr.Request(query_params={})) == ""


def test_show_photo_previews_upload_and_reports_bad_file(road_photo, tmp_path):
    preview, _, _ = show_photo(road_photo)
    assert 'viewBox="0 0 320 240"' in preview
    assert "v-empty" in show_photo(None)[0]
    fake = tmp_path / "fake.jpg"
    fake.write_text("not an image")
    preview, message, _ = show_photo(str(fake))
    assert "v-empty" in preview and "bukan gambar" in message


def test_search_warns_when_query_is_not_about_road_damage(road_photo, monkeypatch):
    from src.predict import Detection

    found = [Detection((1.0, 1.0, 9.0, 9.0), 0.42, "x")]
    monkeypatch.setattr("app.predict", lambda *args: found)
    _, status, _ = search(road_photo, "pesawat terbang", 0.3)
    assert "tidak menyebut kerusakan jalan" in status
