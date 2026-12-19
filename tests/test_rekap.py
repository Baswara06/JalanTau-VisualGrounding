import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from src import api, eksperimen, rekap
from src.predict import Detection


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(rekap.DATA_DIR_ENV, str(tmp_path))

    def fake_predict(image, query, threshold):
        if query != "lubang":
            return []
        return [Detection(box=(0.0, 0.0, 160.0, 120.0), score=0.8, label="pothole")]

    monkeypatch.setattr(api, "predict", fake_predict)
    server = FastAPI()
    server.include_router(api.router)
    return TestClient(server)


def upload(client, tmp_path, ruas="Jalan A"):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    with path.open("rb") as photo:
        return client.post("/api/laporan", files={"foto": photo}, data={"ruas": ruas})


def test_priority_prefers_large_potholes():
    assert rekap.priority("pothole", 0.8, 0.1) == 95.0
    assert rekap.priority("pothole", 0.8, 0.1) > rekap.priority("longitudinal crack", 0.8, 0.1)


def test_report_is_stored_ranked_and_deleted(client, tmp_path):
    assert upload(client, tmp_path).status_code == 201
    summary = client.get("/api/rekap").json()
    assert summary["ruas"][0]["tingkat"] == "Tinggi"
    assert summary["total_temuan"] == 1
    report_id = client.get("/api/laporan").json()[0]["id"]
    assert client.get(f"/api/foto/{report_id}").status_code == 200
    assert client.delete(f"/api/laporan/{report_id}").status_code == 204
    assert client.delete(f"/api/laporan/{report_id}").status_code == 404


def test_findings_below_threshold_are_not_recorded(client, tmp_path):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    with path.open("rb") as photo:
        data = {"ruas": "A", "ambang": "0.9"}
        response = client.post("/api/laporan", files={"foto": photo}, data=data)
    assert response.json()["jumlah_temuan"] == 0


def test_rejects_non_image_and_blank_road(client, tmp_path):
    bad = client.post("/api/laporan", files={"foto": ("a.jpg", b"x")}, data={"ruas": "A"})
    assert bad.status_code == 422
    assert upload(client, tmp_path, ruas="   ").status_code == 422
    assert not list((tmp_path / "foto").iterdir())


def test_csv_neutralises_formulas(client, tmp_path):
    upload(client, tmp_path, ruas="=1+1")
    assert "'=1+1" in client.get("/api/rekap.csv").text


def test_three_experiments_come_from_results():
    result = eksperimen.load()
    assert len(result) == 3
    assert result[2]["baris"][0]["metrik"]["Acc@0.5"].startswith("36.9")


def test_citizen_ticket_follows_status(client, tmp_path):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    with path.open("rb") as photo:
        sent = client.post("/api/lapor", files={"foto": photo}, data={"ruas": "Jalan B"})
    code = sent.json()["kode"]
    assert sent.status_code == 201 and code.startswith("JT-") and len(code) == 11

    report_id = client.get("/api/laporan").json()[0]["id"]
    data = {"status": "Dijadwalkan", "keterangan": "Minggu depan"}
    assert client.post(f"/api/laporan/{report_id}/status", data=data).status_code == 200
    ticket = client.get(f"/api/tiket/{code.lower()}").json()
    assert ticket["status"] == "Dijadwalkan"
    assert [h["status"] for h in ticket["riwayat"]] == ["Diterima", "Dijadwalkan"]
    assert "temuan" not in ticket and "foto" not in ticket

    bad = client.post(f"/api/laporan/{report_id}/status", data={"status": "Apa saja"})
    assert bad.status_code == 422
    assert client.get("/api/tiket/JT-TIDAKADA").status_code == 404
