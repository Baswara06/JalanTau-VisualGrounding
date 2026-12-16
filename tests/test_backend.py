"""The app picks its backend once, at import: both paths must work and fall back correctly."""

import importlib

import pytest

import src.backend as backend
from src import predict as dino
from src import yolo_backend


@pytest.fixture
def reload_backend(monkeypatch):
    def _reload(choice, weights):
        monkeypatch.setenv(backend.BACKEND_ENV, choice)
        monkeypatch.setenv(yolo_backend.WEIGHTS_ENV, str(weights))
        return importlib.reload(backend)

    yield _reload
    monkeypatch.undo()
    importlib.reload(backend)


def test_without_weights_the_app_uses_grounding_dino(reload_backend, tmp_path):
    loaded = reload_backend("auto", tmp_path / "missing.pt")
    assert loaded.BACKEND == "dino"
    assert loaded.predict is dino.predict
    assert loaded.DEFAULT_SCORE_THRESHOLD == dino.DEFAULT_SCORE_THRESHOLD == 0.2
    assert loaded.MODEL_NAME == "grounding-dino-tiny"


def test_with_weights_the_app_uses_the_yolo_hybrid(reload_backend, tmp_path, monkeypatch):
    weights = tmp_path / "roadspot-yolo.pt"
    weights.write_bytes(b"not a real model; the file only has to exist")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    loaded = reload_backend("auto", weights)
    assert loaded.BACKEND == "yolo-hybrid"
    assert loaded.predict is yolo_backend.predict
    assert loaded.DEFAULT_SCORE_THRESHOLD == yolo_backend.DEFAULT_SCORE_THRESHOLD == 0.03
    assert loaded.MODEL_NAME == yolo_backend.MODEL_NAME


def test_dino_can_be_forced_even_when_weights_exist(reload_backend, tmp_path, monkeypatch):
    weights = tmp_path / "roadspot-yolo.pt"
    weights.write_bytes(b"x")
    monkeypatch.setattr("importlib.util.find_spec", lambda name: object())
    assert reload_backend("dino", weights).BACKEND == "dino"
