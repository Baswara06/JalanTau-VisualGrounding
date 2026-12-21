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
    akun.create_user("admin", "sandi-untuk-tes")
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


def test_same_photo_can_be_uploaded_again(client, tmp_path):
    photo = jpeg()
    assert upload(client, photo=photo).status_code == 201
    assert upload(client, photo=photo, ruas="Jalan lain").status_code == 201
    assert len(list((tmp_path / "foto").iterdir())) == 2
    # each report owns its file, so deleting one leaves the other's photo
    assert client.delete("/api/laporan/1").status_code == 204
    assert client.get("/api/foto/2").status_code == 200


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


def test_pages_need_login(client):
    upload(client)
    client.post("/api/keluar")
    closed = [
        "proyek",
        "laporan",
        "rekap",
        "rekap.csv",
        "foto/1",
        "peta",
        "audit",
        "saya",
    ]
    for name in closed:
        assert client.get(f"/api/{name}").status_code == 401, name
    assert upload(client).status_code == 401
    assert client.delete("/api/laporan/1").status_code == 401


def test_anyone_can_register_and_is_signed_in(client):
    client.post("/api/keluar")
    new = {"nama": "Budi", "sandi": "sandi-budi-001"}
    assert client.post("/api/daftar", data=new | {"sandi": "pendek"}).status_code == 422
    assert client.post("/api/daftar", data=new).status_code == 201
    assert client.get("/api/saya").json() == {"id": 2, "nama": "budi"}
    assert client.post("/api/daftar", data=new).status_code == 422  # name already taken


def test_repeated_guesses_are_refused(client):
    wrong = {"nama": "admin", "sandi": "bukan-sandinya"}
    codes = [client.post("/api/masuk", data=wrong).status_code for _ in range(10)]
    assert codes[0] == 401 and codes[-1] == 429


def test_assignment_deadline_filters_and_audit(client):
    upload(client, ruas="Jalan F")
    upload(client, ruas="Jalan G", sumber="Laporan warga")
    akun.create_user("dedi", "sandi-petugas-3")
    past = (date.today() - timedelta(days=1)).isoformat()
    task = {"petugas": "dedi", "tenggat": date.today().isoformat()}
    assert client.post("/api/laporan/1/tugas", data=task).status_code == 200
    assert client.post("/api/laporan/1/tugas", data=task | {"tenggat": past}).status_code == 422
    assert client.post("/api/laporan/1/tugas", data=task | {"petugas": "   "}).status_code == 422
    assert client.post("/api/laporan/1/tugas", data=task | {"petugas": "x" * 61}).status_code == 422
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

    client.post("/api/laporan/2/tugas", data=task | {"petugas": "Admin"})
    assert names(khusus="tugas-saya") == ["Jalan G"]


def test_person_in_charge_can_be_any_name(client):
    upload(client)
    task = {"petugas": "  Tim   Lapangan A ", "tenggat": date.today().isoformat()}
    assert client.post("/api/laporan/1/tugas", data=task).json()["petugas"] == "Tim Lapangan A"
    report = client.get("/api/laporan").json()["data"][0]
    assert report["petugas"] == "Tim Lapangan A" and "petugas_id" not in report
    with closing(db.connect()) as base:
        stored = base.execute("SELECT petugas FROM penugasan").fetchone()
    assert stored["petugas"] == "Tim Lapangan A"


def test_assignments_keep_their_person_when_the_database_is_migrated(tmp_path, monkeypatch):
    monkeypatch.setenv(db.DATA_DIR_ENV, str(tmp_path))
    old = sqlite3.connect(tmp_path / "jalantau.db")
    for step in db.MIGRATIONS[:4]:  # the schema as it was before names replaced account ids
        for statement in step.split(";"):
            old.execute(statement)
    old.execute("PRAGMA user_version = 4")
    old.execute("INSERT INTO pengguna (id, nama, peran, sandi) VALUES (7, 'dedi', 'pengguna', 'x')")
    old.execute(
        "INSERT INTO laporan (id, dibuat, ruas, catatan, foto, model, latensi_ms, proyek_id)"
        " VALUES (1, '2026-12-19T10:00:00', 'Lama', '', 'a', 'm', 1, 1)"
    )
    old.execute("INSERT INTO penugasan VALUES (1, 7, '2027-01-31')")
    old.commit()
    old.close()
    report = rekap.list_reports()[0]
    assert (report["petugas"], report["tenggat"]) == ("dedi", "2027-01-31")


def test_password_change_ends_the_session(client):
    wrong = {"lama": "bukan-sandinya", "baru": "sandi-baru-003"}
    assert client.post("/api/sandi", data=wrong).status_code == 403
    right = {"lama": "sandi-untuk-tes", "baru": "sandi-baru-003"}
    assert client.post("/api/sandi", data=right).status_code == 204
    assert client.get("/api/saya").status_code == 401
    assert akun.login("admin", "sandi-baru-003")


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
    assert rows["Survei 2"]["belum_ditinjau"] == 1 and rows["Survei 2"]["sampul"] == [3]
    assert rows["Survei 2"]["sebaran"]["Tinggi"] == rows["Survei 2"]["sebaran"]["Tanpa temuan"] == 1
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


def test_sentence_points_at_one_box_on_a_stored_photo(client):
    upload(client)
    url = "/api/laporan/1/tunjuk"
    found = client.post(url, data={"kalimat": "lubang"}).json()
    assert found["cocok"] == 1 and found["kotak"]["x2"] == 160.0
    stored = client.get("/api/laporan").json()["data"][0]["temuan"][0]
    for key in ("jenis", "nama", "keparahan", "prioritas"):
        assert found["kotak"][key] == stored[key]
    nothing = client.post(url, data={"kalimat": "lubang paling kiri"}).json()
    assert nothing == {"kotak": None, "cocok": 0}
    assert client.post(url, data={"kalimat": "mobil merah"}).status_code == 422
    assert client.post(url, data={"kalimat": "   "}).status_code == 422
    assert client.post("/api/laporan/9/tunjuk", data={"kalimat": "lubang"}).status_code == 404
    client.post("/api/keluar")
    assert client.post(url, data={"kalimat": "lubang"}).status_code == 401


def test_photo_can_be_analysed_again_and_returns_to_review(client):
    upload(client)
    client.post("/api/laporan/1/status", data={"status": "Diverifikasi", "keterangan": "cek"})
    url = "/api/laporan/1/analisis"
    fresh = client.post(url, data={"ambang": "0.9"}).json()
    assert fresh["temuan"] == [] and fresh["ambang"] == 0.9
    assert fresh["status"] == "Belum ditinjau" and fresh["riwayat"][-1]["keterangan"] == "cek"
    again = client.post(url, data={"ambang": "0.2"}).json()
    assert again["temuan"] and again["ambang"] == 0.2 and len(again["riwayat"]) == 2
    assert client.post(url, data={"ambang": "0"}).status_code == 422
    assert client.post("/api/laporan/9/analisis", data={"ambang": "0.2"}).status_code == 404
    client.post("/api/keluar")
    assert client.post(url, data={"ambang": "0.2"}).status_code == 401


def test_each_account_only_reaches_its_own_projects(client):
    upload(client, photo=jpeg(((6.0, 58.0, 24.0), (107.0, 37.0, 48.0))))
    client.post("/api/daftar", data={"nama": "baru", "sandi": "sandi-akun-baru"})  # signed in
    assert client.get("/api/proyek").json() == []
    assert client.get("/api/laporan").json()["total"] == 0
    assert client.get("/api/laporan", params={"proyek": 1}).json()["total"] == 0
    assert client.get("/api/peta").json() == [] == client.get("/api/peta?proyek=1").json()
    assert client.get("/api/rekap?proyek=1").json()["total_foto"] == 0
    assert "Jalan A" not in client.get("/api/rekap.csv?proyek=1").text
    assert not any("admin" in str(a) for a in client.get("/api/audit").json())

    # every route that names a photo or project answers as if it did not exist
    due = date.today().isoformat()
    forms = {
        "analisis": {"ambang": "0.2"},
        "tunjuk": {"kalimat": "lubang"},
        "data": {"wilayah": "X", "ruas": "Y"},
        "status": {"status": "Ditolak"},
        "tugas": {"petugas": "X", "tenggat": due},
    }
    names = {
        r.path for r in api.router.routes if "{report_id}" in r.path or "{project_id}" in r.path
    }
    checked = {f"/api/laporan/{{report_id}}/{name}" for name in forms}
    checked |= {"/api/foto/{report_id}", "/api/laporan/{report_id}", "/api/proyek/{project_id}"}
    assert names == checked  # a new route has to be added here
    for name, form in forms.items():
        assert client.post(f"/api/laporan/1/{name}", data=form).status_code == 404
    assert client.get("/api/foto/1").status_code == 404
    assert client.delete("/api/laporan/1").status_code == 404
    project = {"nama": "Survei 1", "daerah": "Garut"}
    assert client.post("/api/proyek/1", data=project).status_code == 404
    assert client.delete("/api/proyek/1").status_code == 404
    assert upload(client).status_code == 404

    # the same name is free for another account, and the first account lost nothing
    assert client.post("/api/proyek", data=project).status_code == 201
    client.post("/api/masuk", data={"nama": "admin", "sandi": "sandi-untuk-tes"})
    mine = client.get("/api/proyek").json()
    assert [(p["nama"], p["daerah"], p["total_foto"]) for p in mine] == [
        ("Survei 1", "Kab. Bandung", 1)
    ]


def test_projects_from_before_ownership_go_to_the_first_account(tmp_path, monkeypatch):
    monkeypatch.setenv(db.DATA_DIR_ENV, str(tmp_path))
    old = sqlite3.connect(tmp_path / "jalantau.db")
    for step in db.MIGRATIONS[:5]:
        for statement in step.split(";"):
            old.execute(statement)
    old.execute("PRAGMA user_version = 5")
    old.execute("INSERT INTO pengguna (id, nama, peran, sandi) VALUES (3, 'a', 'pengguna', 'x')")
    old.execute("INSERT INTO pengguna (id, nama, peran, sandi) VALUES (4, 'b', 'pengguna', 'x')")
    old.execute("INSERT INTO proyek (id, nama, daerah, dibuat) VALUES (6, 'Lama', 'Bandung', '')")
    old.execute(
        "INSERT INTO laporan (id, dibuat, ruas, catatan, foto, model, latensi_ms, proyek_id)"
        " VALUES (1, '2026-12-19T10:00:00', 'Lama', '', 'a', 'm', 1, 6)"
    )
    old.commit()
    old.close()
    assert [p["total_foto"] for p in rekap.list_projects(3)] == [1] and not rekap.list_projects(4)
    with closing(db.connect()) as base:
        assert not base.execute("PRAGMA foreign_key_check").fetchall()
    with pytest.raises(ValueError):  # the photo still protects its project
        rekap.delete_project(6)
    assert rekap.save_project("Baru", "Bandung", 4) == 7  # ids go on where they were
