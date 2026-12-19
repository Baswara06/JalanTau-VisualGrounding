"""REST API of the damage register, used by the /dinas page and testable with Postman."""

from __future__ import annotations

import csv
import hashlib
import io
import sqlite3
import time
import uuid
from contextlib import closing
from typing import Annotated, Literal

from fastapi import (
    APIRouter,
    Cookie,
    Depends,
    File,
    Form,
    HTTPException,
    Query,
    Request,
    UploadFile,
)
from fastapi.responses import FileResponse, Response

from src import akun, eksperimen, rekap
from src.backend import MODEL_NAME, InferenceNotAvailableError, predict
from src.db import connect, data_dir
from src.utils import downscale, load_image, photo_location

MAX_BYTES = 10 * 1024 * 1024
DEFAULT_THRESHOLD = 0.20

SESSION_COOKIE = "jalantau_sesi"

router = APIRouter(prefix="/api")
_attempts: dict[tuple[str, str], list[float]] = {}


def limit(request: Request, action: str, maximum: int, seconds: int) -> None:
    """In-memory rate limit per client address; enough for one local server process."""
    key = (action, request.client.host if request.client else "-")
    now = time.monotonic()
    recent = [t for t in _attempts.get(key, []) if now - t < seconds]
    if len(recent) >= maximum:
        raise HTTPException(429, "Terlalu banyak percobaan. Coba lagi beberapa menit lagi.")
    _attempts[key] = [*recent, now]


def staff(jalantau_sesi: Annotated[str | None, Cookie()] = None) -> dict:
    user = akun.user_of(jalantau_sesi)
    if user is None:
        raise HTTPException(401, "Silakan masuk terlebih dahulu.")
    return user


def admin(user: Annotated[dict, Depends(staff)]) -> dict:
    if user["peran"] != "admin":
        raise HTTPException(403, "Hanya admin yang boleh melakukan ini.")
    return user


Staff = Annotated[dict, Depends(staff)]
Admin = Annotated[dict, Depends(admin)]
# Rough bounds of Indonesia; a swapped latitude and longitude falls outside them.
Latitude = Annotated[float | None, Form(ge=-11.5, le=6.5)]
Longitude = Annotated[float | None, Form(ge=94.5, le=141.5)]
STAFF = [Depends(staff)]
ADMIN = [Depends(admin)]


@router.post("/masuk")
def sign_in(
    request: Request,
    response: Response,
    nama: Annotated[str, Form(max_length=40)],
    sandi: Annotated[str, Form(max_length=200)],
) -> dict:
    limit(request, "masuk", 8, 300)
    token = akun.login(nama, sandi)
    if token is None:
        raise HTTPException(401, "Nama pengguna atau kata sandi salah.")
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=akun.SESSION_SECONDS,
        httponly=True,
        samesite="strict",
        secure=request.url.scheme == "https",
    )
    user = akun.user_of(token)
    rekap.record(user["nama"], "masuk")
    return user


@router.post("/keluar", status_code=204)
def sign_out(response: Response, jalantau_sesi: Annotated[str | None, Cookie()] = None) -> None:
    if jalantau_sesi:
        akun.logout(jalantau_sesi)
    response.delete_cookie(SESSION_COOKIE)


@router.get("/saya")
def me(user: Staff) -> dict:
    return user


@router.post("/sandi", status_code=204)
def change_password(
    request: Request,
    response: Response,
    user: Staff,
    lama: Annotated[str, Form(max_length=200)],
    baru: Annotated[str, Form(max_length=200)],
) -> None:
    """Change your own password. Every session ends, so sign in again afterwards."""
    limit(request, "sandi", 8, 300)
    try:
        changed = akun.set_password(user["id"], baru, lama)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not changed:
        raise HTTPException(403, "Kata sandi lama salah.")
    response.delete_cookie(SESSION_COOKIE)


@router.get("/sehat")
def health() -> dict:
    """For uptime checks after deployment: the server answers and the database opens."""
    with closing(connect()) as db:
        version = db.execute("PRAGMA user_version").fetchone()[0]
    return {"status": "ok", "versi_database": version, "model": MODEL_NAME}


@router.get("/pengguna", dependencies=ADMIN)
def users() -> list[dict]:
    return akun.list_users()


@router.post("/pengguna", status_code=201)
def add_user(
    user: Admin,
    nama: Annotated[str, Form()],
    sandi: Annotated[str, Form(max_length=200)],
    peran: Annotated[str, Form()],
) -> dict:
    try:
        akun.create_user(nama, sandi, peran)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    nama = nama.strip().lower()
    rekap.record(user["nama"], f"menambah akun {nama} ({peran})")
    return {"nama": nama, "peran": peran}


@router.post("/pengguna/{user_id}/aktif")
def toggle_user(
    user_id: int, aktif: Annotated[bool, Form()], user: Annotated[dict, Depends(admin)]
) -> dict:
    if user_id == user["id"]:
        raise HTTPException(422, "Admin tidak bisa menonaktifkan akunnya sendiri.")
    if not akun.set_active(user_id, aktif):
        raise HTTPException(404, "Pengguna tidak ditemukan.")
    action = "mengaktifkan" if aktif else "menonaktifkan"
    rekap.record(user["nama"], f"{action} akun {akun.name_of(user_id)}")
    return {"aktif": aktif}


@router.post("/pengguna/{user_id}/sandi", status_code=204)
def reset_password(user_id: int, baru: Annotated[str, Form(max_length=200)], user: Admin) -> None:
    """For a forgotten password: an admin sets a new one and the user changes it later."""
    try:
        changed = akun.set_password(user_id, baru)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not changed:
        raise HTTPException(404, "Pengguna tidak ditemukan.")
    rekap.record(user["nama"], f"mengganti kata sandi akun {akun.name_of(user_id)}")


def _clean(value: str, label: str) -> str:
    value = " ".join(value.split())
    if not value:
        raise HTTPException(422, f"{label} wajib diisi.")
    return value


def _place(lat: float | None, lon: float | None) -> tuple:
    if (lat is None) != (lon is None):
        raise HTTPException(422, "Lintang dan bujur harus diisi berdua.")
    return lat, lon


ProjectText = Annotated[str, Form(min_length=1, max_length=100)]


@router.get("/proyek", dependencies=STAFF)
def projects() -> list[dict]:
    return rekap.list_projects()


@router.post("/proyek", status_code=201)
def add_project(user: Staff, nama: ProjectText, daerah: ProjectText) -> dict:
    nama, daerah = _clean(nama, "Nama proyek"), _clean(daerah, "Daerah")
    try:
        project_id = rekap.save_project(nama, daerah)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    rekap.record(user["nama"], f"membuat proyek {nama}")
    return {"id": project_id, "nama": nama, "daerah": daerah}


@router.post("/proyek/{project_id}")
def edit_project(project_id: int, user: Staff, nama: ProjectText, daerah: ProjectText) -> dict:
    nama, daerah = _clean(nama, "Nama proyek"), _clean(daerah, "Daerah")
    try:
        found = rekap.save_project(nama, daerah, project_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if found is None:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    rekap.record(user["nama"], f"mengubah proyek #{project_id} menjadi {nama}")
    return {"id": project_id, "nama": nama, "daerah": daerah}


@router.delete("/proyek/{project_id}", status_code=204)
def remove_project(project_id: int, user: Admin) -> None:
    try:
        found = rekap.delete_project(project_id)
    except ValueError as error:
        raise HTTPException(409, str(error)) from error
    if not found:
        raise HTTPException(404, "Proyek tidak ditemukan.")
    rekap.record(user["nama"], f"menghapus proyek #{project_id}")


@router.post("/laporan", status_code=201)
def create_report(
    user: Staff,
    foto: Annotated[UploadFile, File()],
    proyek: Annotated[int, Form()],
    wilayah: Annotated[str, Form(min_length=1, max_length=100)],
    ruas: Annotated[str, Form(min_length=1, max_length=100)],
    sumber: Annotated[Literal[rekap.SOURCES], Form()] = rekap.SOURCES[0],
    catatan: Annotated[str, Form(max_length=300)] = "",
    ambang: Annotated[float, Form(ge=0.0, le=1.0)] = DEFAULT_THRESHOLD,
    lintang: Latitude = None,
    bujur: Longitude = None,
) -> dict:
    """Detect all four damage classes in one photo of a batch and store the result.

    Without coordinates in the form, the GPS position saved in the photo file is used if any.
    """
    wilayah, ruas = _clean(wilayah, "Wilayah"), _clean(ruas, "Nama ruas jalan")
    location = _place(lintang, bujur)
    if not rekap.has_project(proyek):
        raise HTTPException(404, "Proyek tidak ditemukan.")
    content = foto.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "Ukuran foto maksimal 10 MB.")
    fingerprint = hashlib.sha256(content).hexdigest()
    if rekap.already_stored(fingerprint):
        raise HTTPException(409, "Foto yang sama sudah pernah diunggah.")
    temp = data_dir() / "foto" / f"{uuid.uuid4().hex}.tmp"
    temp.write_bytes(content)
    try:
        image = downscale(load_image(temp))
        if location == (None, None):
            location = photo_location(temp) or location
        started = time.perf_counter()
        findings = [
            (kind, found.score, found.box)
            for kind, (query, _, _) in rekap.CLASSES.items()
            for found in predict(image, query, ambang)
            # predict() may return its best box even below the threshold; the register must not.
            if found.score >= ambang
        ]
        latency = (time.perf_counter() - started) * 1000
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    except InferenceNotAvailableError as error:
        raise HTTPException(503, str(error)) from error
    finally:
        temp.unlink(missing_ok=True)
    photo_path = temp.with_suffix(".jpg")
    image.save(photo_path, quality=88)
    fields = {
        "proyek_id": proyek,
        "wilayah": wilayah,
        "ruas": ruas,
        "sumber": sumber,
        "catatan": catatan.strip(),
        "foto": photo_path.name,
        "sidik": fingerprint,
        "model": MODEL_NAME,
        "latensi_ms": latency,
        "lintang": location[0],
        "bujur": location[1],
    }
    try:
        report_id = rekap.save_report(fields, image.size, findings)
    except sqlite3.IntegrityError as error:
        photo_path.unlink(missing_ok=True)
        raise HTTPException(409, "Foto yang sama sudah pernah diunggah.") from error
    rekap.record(user["nama"], f"mengunggah foto #{report_id} ({wilayah}, {ruas})")
    return {
        "id": report_id,
        "jumlah_temuan": len(findings),
        "berlokasi": location[0] is not None,
        "latensi_ms": round(latency, 1),
    }


@router.post("/laporan/{report_id}/data")
def edit_report(
    report_id: int,
    user: Staff,
    wilayah: Annotated[str, Form(min_length=1, max_length=100)],
    ruas: Annotated[str, Form(min_length=1, max_length=100)],
    lintang: Latitude = None,
    bujur: Longitude = None,
) -> dict:
    """Correct the region, road, or position of a stored photo."""
    wilayah, ruas = _clean(wilayah, "Wilayah"), _clean(ruas, "Nama ruas jalan")
    if not rekap.update_report(report_id, wilayah, ruas, _place(lintang, bujur)):
        raise HTTPException(404, "Laporan tidak ditemukan.")
    rekap.record(user["nama"], f"mengubah data foto #{report_id}")
    return {"wilayah": wilayah, "ruas": ruas}


@router.post("/laporan/{report_id}/status")
def update_status(
    report_id: int,
    user: Staff,
    status: Annotated[str, Form()],
    keterangan: Annotated[str, Form(max_length=300)] = "",
) -> dict:
    try:
        found = rekap.set_status(report_id, status, keterangan.strip())
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not found:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    rekap.record(user["nama"], f"mengubah status laporan #{report_id} menjadi {status}")
    return {"status": status}


@router.post("/laporan/{report_id}/tugas")
def assign(
    report_id: int,
    petugas_id: Annotated[int, Form()],
    tenggat: Annotated[str, Form()],
    user: Admin,
) -> dict:
    try:
        found = rekap.assign(report_id, petugas_id, tenggat)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not found:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    name = akun.name_of(petugas_id)
    rekap.record(user["nama"], f"menugaskan laporan #{report_id} ke {name}, tenggat {tenggat}")
    return {"petugas": name, "tenggat": tenggat}


@router.get("/laporan")
def reports(
    user: Staff,
    proyek: int | None = None,
    status: str = "",
    tingkat: str = "",
    wilayah: str = "",
    sumber: str = "",
    cari: Annotated[str, Query(max_length=100)] = "",
    khusus: Literal["", "tugas-saya", "terlambat"] = "",
    halaman: Annotated[int, Query(ge=1)] = 1,
    per: Annotated[int, Query(ge=1, le=100)] = 12,
) -> dict:
    """Filtered reports, highest priority first, one page at a time."""
    text = cari.strip().lower()
    found = [
        r
        for r in rekap.list_reports(proyek)
        if (not status or r["status"] == status)
        and (not tingkat or r["tingkat"] == tingkat)
        and (not wilayah or r["wilayah"] == wilayah)
        and (not sumber or r["sumber"] == sumber)
        and (not text or text in f"{r['wilayah']} {r['ruas']} {r['catatan']}".lower())
        and (khusus != "tugas-saya" or r["petugas_id"] == user["id"])
        and (khusus != "terlambat" or r["terlambat"])
    ]
    start = (halaman - 1) * per
    return {"total": len(found), "halaman": halaman, "data": found[start : start + per]}


@router.get("/peta", dependencies=STAFF)
def map_points(proyek: int | None = None) -> list[dict]:
    keys = (
        "id",
        "proyek_id",
        "wilayah",
        "ruas",
        "lintang",
        "bujur",
        "tingkat",
        "keparahan",
        "status",
    )
    return [
        {k: r[k] for k in keys}
        for r in rekap.list_reports(proyek)
        if r["lintang"] is not None and r["status"] not in rekap.CLOSED
    ]


@router.get("/audit", dependencies=ADMIN)
def audit() -> list[dict]:
    return rekap.audit_trail()


@router.get("/rekap", dependencies=STAFF)
def summary(proyek: int | None = None, wilayah: str = "") -> dict:
    """One project, or all. The region table stays whole; other figures follow the region."""
    every = rekap.list_reports(proyek)
    items = [r for r in every if not wilayah or r["wilayah"] == wilayah]
    mean = sum(r["latensi_ms"] for r in items) / len(items) if items else 0.0
    return {
        "wilayah": rekap.by_region(every),
        "daftar_wilayah": sorted({r["wilayah"] for r in every}),
        "ruas": rekap.by_road(items),
        **rekap.statistics(items),
        "total_foto": len(items),
        "total_temuan": sum(len(r["temuan"]) for r in items),
        "latensi_rata_ms": round(mean, 1),
        "fps": round(1000 / mean, 2) if mean else 0.0,
        "model": MODEL_NAME,
    }


@router.get("/rekap.csv", dependencies=STAFF)
def export_csv(proyek: int | None = None) -> Response:
    def safe(value):
        # Stop spreadsheet programs from running a cell as a formula.
        text = str(value)
        return f"'{text}" if text[:1] in ("=", "+", "-", "@") else text

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(
        [
            "id",
            "proyek",
            "waktu",
            "wilayah",
            "ruas",
            "sumber",
            "catatan",
            "jumlah_temuan",
            "prioritas",
            "tingkat",
            "keparahan_lubang",
            "status",
            "petugas",
            "tenggat",
            "lintang",
            "bujur",
        ]
    )
    names = {p["id"]: p["nama"] for p in rekap.list_projects()}
    for r in rekap.list_reports(proyek):
        row = [
            r["id"],
            names.get(r["proyek_id"], ""),
            r["dibuat"],
            r["wilayah"],
            r["ruas"],
            r["sumber"],
            r["catatan"],
            len(r["temuan"]),
            r["prioritas"],
            r["tingkat"],
            r["keparahan"] or "",
            r["status"],
            r["petugas"] or "",
            r["tenggat"] or "",
        ]
        # Coordinates are numbers from the database; a minus sign there is not a formula.
        place = ["" if r[k] is None else r[k] for k in ("lintang", "bujur")]
        writer.writerow([safe(v) for v in row] + place)
    return Response(
        out.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=rekap-jalantau.csv"},
    )


@router.get("/foto/{report_id}", dependencies=STAFF)
def photo(report_id: int) -> FileResponse:
    name = rekap.photo_of(report_id)
    if name is None:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    return FileResponse(data_dir() / "foto" / name, media_type="image/jpeg")


@router.delete("/laporan/{report_id}", status_code=204)
def remove(report_id: int, user: Admin) -> None:
    if not rekap.delete_report(report_id):
        raise HTTPException(404, "Laporan tidak ditemukan.")
    rekap.record(user["nama"], f"menghapus laporan #{report_id}")


@router.get("/eksperimen")
def experiments() -> list[dict]:
    return eksperimen.load()
