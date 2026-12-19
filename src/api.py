"""REST API of the damage register, used by the /dinas page and testable with Postman."""

from __future__ import annotations

import csv
import io
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, Cookie, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, Response

from src import akun, eksperimen, rekap
from src.backend import MODEL_NAME, InferenceNotAvailableError, predict
from src.utils import downscale, load_image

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


def account(jalantau_sesi: Annotated[str | None, Cookie()] = None) -> dict:
    """Any signed-in user, citizen or agency."""
    user = akun.user_of(jalantau_sesi)
    if user is None:
        raise HTTPException(401, "Silakan masuk terlebih dahulu.")
    return user


def staff(user: Annotated[dict, Depends(account)]) -> dict:
    if user["peran"] not in ("admin", "petugas"):
        raise HTTPException(403, "Hanya petugas Dinas PU yang boleh melakukan ini.")
    return user


def admin(user: Annotated[dict, Depends(staff)]) -> dict:
    if user["peran"] != "admin":
        raise HTTPException(403, "Hanya admin yang boleh melakukan ini.")
    return user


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
        SESSION_COOKIE, token, max_age=akun.SESSION_SECONDS, httponly=True, samesite="strict"
    )
    return akun.user_of(token)


@router.post("/keluar", status_code=204)
def sign_out(response: Response, jalantau_sesi: Annotated[str | None, Cookie()] = None) -> None:
    if jalantau_sesi:
        akun.logout(jalantau_sesi)
    response.delete_cookie(SESSION_COOKIE)


@router.get("/saya")
def me(user: Annotated[dict, Depends(account)]) -> dict:
    return user


@router.post("/daftar", status_code=201)
def register(
    request: Request,
    nama: Annotated[str, Form(max_length=40)],
    sandi: Annotated[str, Form(max_length=200)],
) -> dict:
    """Self-registration for the public. The role is always "warga"."""
    limit(request, "daftar", 5, 600)
    try:
        akun.create_user(nama, sandi, "warga")
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"nama": nama.strip().lower()}


@router.get("/pengguna", dependencies=ADMIN)
def users() -> list[dict]:
    return akun.list_users()


@router.post("/pengguna", status_code=201, dependencies=ADMIN)
def add_user(
    nama: Annotated[str, Form()], sandi: Annotated[str, Form()], peran: Annotated[str, Form()]
) -> dict:
    try:
        akun.create_user(nama, sandi, peran)
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    return {"nama": nama.strip().lower(), "peran": peran}


@router.post("/pengguna/{user_id}/aktif")
def toggle_user(
    user_id: int, aktif: Annotated[bool, Form()], user: Annotated[dict, Depends(admin)]
) -> dict:
    if user_id == user["id"]:
        raise HTTPException(422, "Admin tidak bisa menonaktifkan akunnya sendiri.")
    if not akun.set_active(user_id, aktif):
        raise HTTPException(404, "Pengguna tidak ditemukan.")
    return {"aktif": aktif}


@router.post("/laporan", status_code=201, dependencies=STAFF)
def create_report(
    foto: Annotated[UploadFile, File()],
    ruas: Annotated[str, Form(min_length=1, max_length=100)],
    catatan: Annotated[str, Form(max_length=300)] = "",
    ambang: Annotated[float, Form(ge=0.0, le=1.0)] = DEFAULT_THRESHOLD,
) -> dict:
    """Detect all four damage classes in one road photo and store the result."""
    ruas = " ".join(ruas.split())
    if not ruas:
        raise HTTPException(422, "Nama ruas jalan wajib diisi.")
    content = foto.file.read(MAX_BYTES + 1)
    if len(content) > MAX_BYTES:
        raise HTTPException(413, "Ukuran foto maksimal 10 MB.")
    temp = rekap.data_dir() / "foto" / f"{uuid.uuid4().hex}.tmp"
    temp.write_bytes(content)
    try:
        image = downscale(load_image(temp))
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
    name = f"{temp.stem}.jpg"
    image.save(temp.with_name(name), quality=88)
    report_id = rekap.save_report(
        ruas, catatan.strip(), name, MODEL_NAME, latency, image.size, findings
    )
    return {"id": report_id, "jumlah_temuan": len(findings), "latensi_ms": round(latency, 1)}


@router.post("/lapor", status_code=201)
def citizen_report(
    request: Request,
    foto: Annotated[UploadFile, File()],
    ruas: Annotated[str, Form(min_length=1, max_length=100)],
    catatan: Annotated[str, Form(max_length=300)] = "",
    jalantau_sesi: Annotated[str | None, Cookie()] = None,
) -> dict:
    """A report from the public, with or without an account. Returns the ticket code."""
    limit(request, "lapor", 10, 600)
    created = create_report(foto, ruas, catatan, DEFAULT_THRESHOLD)
    user = akun.user_of(jalantau_sesi)
    return {"kode": rekap.open_ticket(created["id"], user["id"] if user else None)}


@router.get("/laporan-saya")
def my_reports(user: Annotated[dict, Depends(account)]) -> list[dict]:
    return rekap.tickets_of(user["id"])


Message = Annotated[str, Form(min_length=1, max_length=500)]


def _message(report_id: int | None, sender: str, text: str) -> dict:
    if not text.strip():
        raise HTTPException(422, "Pesan tidak boleh kosong.")
    if report_id is None or not rekap.add_message(report_id, sender, text.strip()):
        raise HTTPException(404, "Laporan tidak ditemukan.")
    return {"terkirim": True}


@router.post("/tiket/{kode}/pesan", status_code=201)
def complain(request: Request, kode: str, isi: Message) -> dict:
    """A complaint or question on a report, by whoever holds its ticket code."""
    limit(request, "pesan", 10, 600)
    return _message(rekap.report_of(kode), "warga", isi)


@router.post("/laporan/{report_id}/pesan", status_code=201, dependencies=STAFF)
def reply(report_id: int, isi: Message) -> dict:
    return _message(report_id, "dinas", isi)


@router.get("/tiket/{kode}")
def ticket(request: Request, kode: str) -> dict:
    limit(request, "tiket", 30, 300)
    found = rekap.ticket_status(kode)
    if found is None:
        raise HTTPException(404, "Kode tiket tidak ditemukan.")
    return found


@router.post("/laporan/{report_id}/status", dependencies=STAFF)
def update_status(
    report_id: int,
    status: Annotated[str, Form()],
    keterangan: Annotated[str, Form(max_length=300)] = "",
) -> dict:
    try:
        found = rekap.set_status(report_id, status, keterangan.strip())
    except ValueError as error:
        raise HTTPException(422, str(error)) from error
    if not found:
        raise HTTPException(404, "Laporan tidak ditemukan.")
    return {"status": status}


@router.get("/laporan", dependencies=STAFF)
def reports() -> list[dict]:
    return rekap.list_reports()


@router.get("/rekap", dependencies=STAFF)
def summary() -> dict:
    items = rekap.list_reports()
    mean = sum(r["latensi_ms"] for r in items) / len(items) if items else 0.0
    return {
        "ruas": rekap.summarize(items),
        "total_foto": len(items),
        "total_temuan": sum(len(r["temuan"]) for r in items),
        "latensi_rata_ms": round(mean, 1),
        "fps": round(1000 / mean, 2) if mean else 0.0,
        "model": MODEL_NAME,
    }


@router.get("/rekap.csv", dependencies=STAFF)
def export_csv() -> Response:
    def safe(value):
        # Stop spreadsheet programs from running a cell as a formula.
        text = str(value)
        return f"'{text}" if text[:1] in ("=", "+", "-", "@") else text

    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(["id", "waktu", "ruas", "catatan", "jumlah_temuan", "prioritas", "tingkat"])
    for r in rekap.list_reports():
        row = [
            r["id"],
            r["dibuat"],
            r["ruas"],
            r["catatan"],
            len(r["temuan"]),
            r["prioritas"],
            r["tingkat"],
        ]
        writer.writerow([safe(v) for v in row])
    return Response(
        out.getvalue(),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": "attachment; filename=rekap-jalantau.csv"},
    )


@router.get("/foto/{report_id}", dependencies=STAFF)
def photo(report_id: int) -> FileResponse:
    for r in rekap.list_reports():
        if r["id"] == report_id:
            return FileResponse(rekap.data_dir() / "foto" / r["foto"], media_type="image/jpeg")
    raise HTTPException(404, "Laporan tidak ditemukan.")


@router.delete("/laporan/{report_id}", status_code=204, dependencies=ADMIN)
def remove(report_id: int) -> None:
    if not rekap.delete_report(report_id):
        raise HTTPException(404, "Laporan tidak ditemukan.")


@router.get("/eksperimen")
def experiments() -> list[dict]:
    return eksperimen.load()
