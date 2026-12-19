import io
import itertools
import sqlite3
import zipfile
from contextlib import closing
from datetime import date, timedelta

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import ExifTags, Image

from src import akun, api, db, eksperimen, rekap
from src.predict import Detection

_shades = itertools.count()


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv(db.DATA_DIR_ENV, str(tmp_path))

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
    test_client.post("/api/proyek", data={"nama": "Survei 1", "daerah": "Kab. Bandung"})
    return test_client


def jpeg(gps=None):
    """A new, unique photo, optionally with GPS data as (degrees, minutes, seconds) pairs."""
    shade = next(_shades)
    image = Image.new("RGB", (320, 240), (shade % 256, shade // 256, 90))
    exif = Image.Exif()
    if gps:
        exif.get_ifd(ExifTags.IFD.GPSInfo).update({1: "S", 2: gps[0], 3: "E", 4: gps[1]})
    out = io.BytesIO()
    image.save(out, "JPEG", exif=exif)
    return out.getvalue() + str(shade).encode()  # similar shades can compress to equal bytes


def upload(client, ruas="Jalan A", wilayah="Bojongsoang", photo=None, **data):
    data = {"proyek": 1, "wilayah": wilayah, "ruas": ruas, **data}
    return client.post("/api/laporan", files={"foto": ("a.jpg", photo or jpeg())}, data=data)


def test_priority_prefers_large_potholes():
    assert rekap.priority("pothole", 0.8, 0.1) == 95.0
    assert rekap.priority("pothole", 0.8, 0.1) > rekap.priority("longitudinal crack", 0.8, 0.1)


def test_severity_is_only_for_potholes():
    assert [rekap.severity("pothole", a) for a in (0.001, 0.01, 0.02)] == [
        "Ringan",
        "Sedang",
        "Berat",
    ]
    assert rekap.severity("alligator crack", 0.5) is None


def test_report_is_stored_ranked_and_deleted(client):
    assert upload(client).status_code == 201
    summary = client.get("/api/rekap").json()
    assert summary["ruas"][0]["tingkat"] == "Tinggi"
    assert summary["wilayah"][0]["berat"] == 1
    assert summary["total_temuan"] == 1
    assert client.get("/api/foto/1").status_code == 200
    assert client.delete("/api/laporan/1").status_code == 204
    assert client.delete("/api/laporan/1").status_code == 404
    assert client.get("/api/foto/1").status_code == 404


def test_regions_are_compared_and_closed_reports_leave_the_queue(client):
    upload(client, wilayah="Dayeuhkolot", ruas="Jalan B")
    upload(client, wilayah="Bojongsoang", ruas="Jalan A")
    upload(client, wilayah="Bojongsoang", ruas="Jalan A", ambang="0.9")  # nothing found
    rows = client.get("/api/rekap").json()["wilayah"]
    assert [(r["wilayah"], r["foto"], r["rata_skor"]) for r in rows] == [
        ("Dayeuhkolot", 1, 95.0),
        ("Bojongsoang", 2, 47.5),
    ]
    chosen = client.get("/api/rekap", params={"wilayah": "Bojongsoang"}).json()
    assert chosen["total_foto"] == 2 and len(chosen["wilayah"]) == 2

    assert client.post("/api/laporan/1/status", data={"status": "Selesai"}).status_code == 200
    after = client.get("/api/rekap").json()
    assert [r["wilayah"] for r in after["wilayah"]] == ["Bojongsoang"]
    assert after["per_status"]["Selesai"] == 1 and after["rata_hari_selesai"] == 0.0


def test_same_photo_is_not_stored_twice(client, tmp_path):
    photo = jpeg()
    assert upload(client, photo=photo).status_code == 201
    assert upload(client, photo=photo, ruas="Jalan lain").status_code == 409
    assert len(list((tmp_path / "foto").iterdir())) == 1


def test_location_comes_from_photo_or_form(client):
    gps = ((6.0, 58.0, 24.0), (107.0, 37.0, 48.0))
    assert upload(client, photo=jpeg(gps)).json()["berlokasi"] is True
    point = client.get("/api/peta").json()[0]
    assert point["lintang"] == pytest.approx(-6.97333, abs=1e-4)
    assert point["bujur"] == pytest.approx(107.63, abs=1e-4)

    assert upload(client).json()["berlokasi"] is False
    data = {"wilayah": "Baleendah", "ruas": "Jalan C", "lintang": "-7.0", "bujur": "107.6"}
    assert client.post("/api/laporan/2/data", data=data).status_code == 200
    assert len(client.get("/api/peta").json()) == 2
    assert client.post("/api/laporan/9/data", data=data).status_code == 404
    assert upload(client, lintang="-6.9").status_code == 422
    assert upload(client, lintang="107.6", bujur="-6.9").status_code == 422


def test_findings_below_threshold_are_not_recorded(client):
    assert upload(client, ambang="0.9").json()["jumlah_temuan"] == 0


def test_rejects_non_image_blank_fields_and_unknown_source(client, tmp_path):
    assert upload(client, photo=b"x").status_code == 422
    assert upload(client, ruas="   ").status_code == 422
    assert upload(client, wilayah="   ").status_code == 422
    assert upload(client, sumber="Internet").status_code == 422
    assert not list((tmp_path / "foto").iterdir())


def test_csv_neutralises_formulas(client):
    upload(client, ruas="=1+1", lintang="-6.9", bujur="107.6")
    text = client.get("/api/rekap.csv").text
    assert "'=1+1" in text and ",-6.9,107.6" in text


def test_three_experiments_come_from_results():
    result = eksperimen.load()
    assert len(result) == 3
    assert result[2]["baris"][0]["metrik"]["Acc@0.5"].startswith("36.9")


def test_pages_need_login_and_roles(client):
    upload(client)
    new = {"nama": "Budi", "sandi": "sandi-petugas-1", "peran": "petugas"}
    assert client.post("/api/pengguna", data=new).status_code == 201
    assert client.post("/api/pengguna", data=new | {"sandi": "pendek"}).status_code == 422
    assert client.post("/api/pengguna", data=new | {"peran": "warga"}).status_code == 422

    client.post("/api/keluar")
    closed = [
        "proyek",
        "laporan",
        "rekap",
        "rekap.csv",
        "foto/1",
        "peta",
        "pengguna",
        "audit",
        "saya",
    ]
    for name in closed:
        assert client.get(f"/api/{name}").status_code == 401, name
    assert upload(client).status_code == 401
    assert client.delete("/api/laporan/1").status_code == 401

    client.post("/api/masuk", data={"nama": "budi", "sandi": "sandi-petugas-1"})
    assert client.get("/api/laporan").status_code == 200
    for name in ["pengguna", "audit"]:
        assert client.get(f"/api/{name}").status_code == 403
    assert client.delete("/api/laporan/1").status_code == 403


def test_disabled_account_and_repeated_guesses_are_refused(client):
    akun.create_user("sari", "sandi-petugas-2", "petugas")
    assert client.post("/api/pengguna/2/aktif", data={"aktif": "false"}).status_code == 200
    wrong = {"nama": "sari", "sandi": "sandi-petugas-2"}
    assert client.post("/api/masuk", data=wrong).status_code == 401
    codes = [client.post("/api/masuk", data=wrong).status_code for _ in range(10)]
    assert codes[-1] == 429


def test_assignment_deadline_filters_and_audit(client):
    upload(client, ruas="Jalan F")
    upload(client, ruas="Jalan G", sumber="Laporan warga")
    akun.create_user("dedi", "sandi-petugas-3", "petugas")
    past = (date.today() - timedelta(days=1)).isoformat()
    task = {"petugas_id": 2, "tenggat": date.today().isoformat()}
    assert client.post("/api/laporan/1/tugas", data=task).status_code == 200
    assert client.post("/api/laporan/1/tugas", data=task | {"tenggat": past}).status_code == 422
    assert client.post("/api/laporan/1/tugas", data=task | {"petugas_id": 9}).status_code == 422
    assert client.post("/api/laporan/9/tugas", data=task).status_code == 404
    with closing(db.connect()) as base, base:
        base.execute("UPDATE penugasan SET tenggat = ?", (past,))
    assert client.get("/api/rekap").json()["terlambat"] == 1

    def names(**params):
        return [r["ruas"] for r in client.get("/api/laporan", params=params).json()["data"]]

    assert names(khusus="terlambat") == ["Jalan F"]
    assert names(cari="jalan g") == ["Jalan G"]
    assert names(sumber="Laporan warga") == ["Jalan G"]
    assert names(per=1, halaman=2) == ["Jalan G"]
    actions = [a["aksi"] for a in client.get("/api/audit").json()]
    assert any("menugaskan laporan #1 ke dedi" in a for a in actions)
    assert client.post("/api/laporan/1/status", data={"status": "Apa saja"}).status_code == 422

    client.post("/api/masuk", data={"nama": "dedi", "sandi": "sandi-petugas-3"})
    assert names(khusus="tugas-saya") == ["Jalan F"]
    assert client.post("/api/laporan/1/tugas", data=task).status_code == 403


def test_password_change_and_admin_reset(client):
    akun.create_user("ani", "sandi-petugas-1", "petugas")
    reset = "/api/pengguna/2/sandi"
    assert client.post(reset, data={"baru": "pendek"}).status_code == 422
    assert client.post(reset, data={"baru": "sandi-baru-002"}).status_code == 204
    client.post("/api/masuk", data={"nama": "ani", "sandi": "sandi-baru-002"})
    wrong = {"lama": "bukan-sandinya", "baru": "sandi-baru-003"}
    assert client.post("/api/sandi", data=wrong).status_code == 403
    assert client.post("/api/pengguna/1/sandi", data={"baru": "ambil-alih-123"}).status_code == 403
    right = {"lama": "sandi-baru-002", "baru": "sandi-baru-003"}
    assert client.post("/api/sandi", data=right).status_code == 204
    assert client.get("/api/saya").status_code == 401
    assert akun.login("ani", "sandi-baru-003")


def test_old_database_is_migrated_without_losing_reports(tmp_path, monkeypatch):
    monkeypatch.setenv(db.DATA_DIR_ENV, str(tmp_path))
    old = sqlite3.connect(tmp_path / "jalantau.db")
    old.executescript(db.MIGRATIONS[0])
    old.execute("INSERT INTO laporan VALUES (1, '2026-12-19T10:00:00', 'Lama', '', 'a', 'm', 1)")
    old.commit()
    old.close()
    report = rekap.list_reports()[0]
    assert report["ruas"] == "Lama" and report["wilayah"] == "Belum diisi"
    assert (
        rekap.list_projects()[0] | {"nama": "Data lama", "total_foto": 1}
        == (rekap.list_projects()[0])
    )


def test_backup_has_photos_but_no_sessions(client, tmp_path):
    upload(client)
    target = db.backup(tmp_path / "cadangan" / "a.zip")
    with zipfile.ZipFile(target) as archive:
        assert len(archive.namelist()) == 2
        archive.extract("jalantau.db", tmp_path / "hasil")
    copy = sqlite3.connect(tmp_path / "hasil" / "jalantau.db")
    assert copy.execute("SELECT COUNT(*) FROM laporan").fetchone()[0] == 1
    assert copy.execute("SELECT COUNT(*) FROM sesi").fetchone()[0] == 0
    copy.close()
    assert client.get("/api/sehat").json()["status"] == "ok"


def test_projects_keep_their_photos_apart(client):
    two = {"nama": "Survei 2", "daerah": "Kota Bandung"}
    assert client.post("/api/proyek", data=two).status_code == 201
    assert client.post("/api/proyek", data=two).status_code == 409
    assert client.post("/api/proyek", data={"nama": " ", "daerah": "x"}).status_code == 422
    upload(client, ruas="Jalan A")
    upload(client, ruas="Jalan B", proyek=2)
    upload(client, ruas="Jalan C", proyek=2, ambang="0.9")
    assert upload(client, proyek=9).status_code == 404
    client.post("/api/laporan/2/status", data={"status": "Selesai"})

    rows = {p["nama"]: p for p in client.get("/api/proyek").json()}
    assert rows["Survei 1"]["rata_skor"] == 95.0
    assert (rows["Survei 2"]["total_foto"], rows["Survei 2"]["ditutup"]) == (2, 1)
    assert client.get("/api/rekap", params={"proyek": 2}).json()["total_foto"] == 2
    assert client.get("/api/laporan", params={"proyek": 1}).json()["total"] == 1
    assert "Jalan A" not in client.get("/api/rekap.csv", params={"proyek": 2}).text

    assert client.delete("/api/proyek/1").status_code == 409
    client.delete("/api/laporan/1")
    assert client.delete("/api/proyek/1").status_code == 204
    renamed = {"nama": "Survei 2", "daerah": "Kota Cimahi"}
    assert client.post("/api/proyek/2", data=renamed).json()["daerah"] == "Kota Cimahi"
    assert client.post("/api/proyek/1", data=two | {"nama": "x"}).status_code == 404


def test_env_file_sets_folder_and_creates_admin_once(tmp_path, monkeypatch):
    names = (db.DATA_DIR_ENV, "JALANTAU_ADMIN_NAMA", "JALANTAU_ADMIN_SANDI")
    for name in names:
        monkeypatch.setenv(name, "x")  # so monkeypatch restores it after the test
        monkeypatch.delenv(name)
    env = tmp_path / ".env"
    lines = [f"{db.DATA_DIR_ENV}={tmp_path / 'data'}", "# catatan=1", "JALANTAU_ADMIN_NAMA=Raihan"]
    env.write_text("\n".join([*lines, 'JALANTAU_ADMIN_SANDI="sandi#panjang=1"']), "utf-8-sig")
    db.load_env(env)
    assert "dibuat" in akun.admin_from_env()
    assert akun.login("raihan", "sandi#panjang=1")
    assert akun.admin_from_env() is None
    monkeypatch.setenv("JALANTAU_ADMIN_NAMA", "lain")
    monkeypatch.setenv("JALANTAU_ADMIN_SANDI", "pendek")
    assert "minimal 10" in akun.admin_from_env()
    assert len(akun.list_users()) == 1
