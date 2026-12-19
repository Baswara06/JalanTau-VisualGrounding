"""REST API of the damage register, used by the /dinas page and testable with Postman."""

from __future__ import annotations

import csv
import io
import time
import uuid
from typing import Annotated

from fastapi import APIRouter, File, Form, HTTPException, UploadFile
from fastapi.responses import FileResponse, Response

from src import eksperimen, rekap
from src.backend import MODEL_NAME, InferenceNotAvailableError, predict
from src.utils import downscale, load_image

MAX_BYTES = 10 * 1024 * 1024
DEFAULT_THRESHOLD = 0.20

router = APIRouter(prefix="/api")


@router.post("/laporan", status_code=201)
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
    foto: Annotated[UploadFile, File()],
    ruas: Annotated[str, Form(min_length=1, max_length=100)],
    catatan: Annotated[str, Form(max_length=300)] = "",
) -> dict:
    """A report from the public. Returns only the ticket code used to check its status."""
    created = create_report(foto, ruas, catatan, DEFAULT_THRESHOLD)
    return {"kode": rekap.open_ticket(created["id"])}


@router.get("/tiket/{kode}")
def ticket(kode: str) -> dict:
    found = rekap.ticket_status(kode)
    if found is None:
        raise HTTPException(404, "Kode tiket tidak ditemukan.")
    return found


@router.post("/laporan/{report_id}/status")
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


@router.get("/laporan")
def reports() -> list[dict]:
    return rekap.list_reports()


@router.get("/rekap")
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


@router.get("/rekap.csv")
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


@router.get("/foto/{report_id}")
def photo(report_id: int) -> FileResponse:
    for r in rekap.list_reports():
        if r["id"] == report_id:
            return FileResponse(rekap.data_dir() / "foto" / r["foto"], media_type="image/jpeg")
    raise HTTPException(404, "Laporan tidak ditemukan.")


@router.delete("/laporan/{report_id}", status_code=204)
def remove(report_id: int) -> None:
    if not rekap.delete_report(report_id):
        raise HTTPException(404, "Laporan tidak ditemukan.")


@router.get("/eksperimen")
def experiments() -> list[dict]:
    return eksperimen.load()
