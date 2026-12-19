import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from src import akun, api, eksperimen, rekap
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
    api._attempts.clear()
    akun.create_user("admin", "sandi-untuk-tes", "admin")
    test_client = TestClient(server)
    login = test_client.post("/api/masuk", data={"nama": "admin", "sandi": "sandi-untuk-tes"})
    assert login.status_code == 200
    return test_client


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


def test_staff_pages_need_login_and_roles(client, tmp_path):
    upload(client, tmp_path)
    new = {"nama": "Budi", "sandi": "sandi-petugas-1", "peran": "petugas"}
    assert client.post("/api/pengguna", data=new).status_code == 201
    short = {"nama": "x", "sandi": "pendek", "peran": "petugas"}
    assert client.post("/api/pengguna", data=short).status_code == 422

    client.post("/api/keluar")
    for url in ["/api/laporan", "/api/rekap", "/api/rekap.csv", "/api/foto/1", "/api/pengguna"]:
        assert client.get(url).status_code == 401, url
    assert client.delete("/api/laporan/1").status_code == 401

    client.post("/api/masuk", data={"nama": "budi", "sandi": "sandi-petugas-1"})
    assert client.get("/api/laporan").status_code == 200
    assert client.get("/api/pengguna").status_code == 403
    assert client.delete("/api/laporan/1").status_code == 403


def test_disabled_account_and_repeated_guesses_are_refused(client):
    akun.create_user("sari", "sandi-petugas-2", "petugas")
    assert client.post("/api/pengguna/2/aktif", data={"aktif": "false"}).status_code == 200
    wrong = {"nama": "sari", "sandi": "sandi-petugas-2"}
    assert client.post("/api/masuk", data=wrong).status_code == 401
    codes = [client.post("/api/masuk", data=wrong).status_code for _ in range(10)]
    assert codes[-1] == 429


def test_citizen_account_lists_own_reports_and_cannot_open_staff_data(client, tmp_path):
    client.post("/api/keluar")
    new = {"nama": "warga1", "sandi": "sandi-warga-01", "peran": "admin"}
    assert client.post("/api/daftar", data=new).status_code == 201
    client.post("/api/masuk", data=new)
    assert client.get("/api/saya").json()["peran"] == "warga"
    for url in ["/api/laporan", "/api/rekap", "/api/pengguna", "/api/foto/1"]:
        assert client.get(url).status_code == 403, url

    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    with path.open("rb") as photo:
        code = client.post("/api/lapor", files={"foto": photo}, data={"ruas": "C"}).json()["kode"]
    assert [r["kode"] for r in client.get("/api/laporan-saya").json()] == [code]

    client.post("/api/keluar")
    assert client.get("/api/laporan-saya").status_code == 401
    assert client.get(f"/api/tiket/{code}").status_code == 200
    assert client.post(f"/api/tiket/{code}/pesan", data={"isi": "x"}).status_code == 401
    with path.open("rb") as photo:
        anonymous = client.post("/api/lapor", files={"foto": photo}, data={"ruas": "C"})
    assert anonymous.status_code == 401


def test_complaint_and_reply_show_on_the_ticket(client, tmp_path):
    path = tmp_path / "road.jpg"
    Image.new("RGB", (320, 240), "gray").save(path)
    with path.open("rb") as photo:
        code = client.post("/api/lapor", files={"foto": photo}, data={"ruas": "D"}).json()["kode"]
    url = f"/api/tiket/{code}/pesan"
    assert client.post(url, data={"isi": "Kapan diperbaiki?"}).status_code == 201
    assert client.post(url, data={"isi": "   "}).status_code == 422
    assert client.post("/api/tiket/JT-TIDAKADA/pesan", data={"isi": "x"}).status_code == 404

    report_id = client.get("/api/laporan").json()[0]["id"]
    reply = client.post(f"/api/laporan/{report_id}/pesan", data={"isi": "Minggu depan."})
    assert reply.status_code == 201
    messages = client.get(f"/api/tiket/{code}").json()["pesan"]
    assert [m["dari"] for m in messages] == ["warga", "dinas"]
