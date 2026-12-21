"""Road-photo register for a public works agency: storage, pothole size, and repair priority.

Both scores are rules for ordering photos to inspect, not measurements of the road. They use the
box area in the photo, which depends on the camera distance, and say nothing about depth. Neither
has been validated with an agency.
"""

from __future__ import annotations

import sqlite3
from collections import Counter, defaultdict
from contextlib import closing
from datetime import date, datetime

from src.db import connect, data_dir, now

# Sentence sent to predict() for each damage class, and the class weight in the priority score.
CLASSES = {
    "pothole": ("lubang", "Lubang", 1.0),
    "alligator crack": ("retak buaya", "Retak kulit buaya", 0.7),
    "transverse crack": ("retak melintang", "Retak melintang", 0.4),
    "longitudinal crack": ("retak memanjang", "Retak memanjang", 0.4),
}
WEIGHTS = {"jenis": 0.40, "luas": 0.35, "skor": 0.25}
FULL_AREA = 0.05  # A box covering 5 % of the photo or more counts as the largest size.
HIGH, MEDIUM = 70, 45
# Tertiles of pothole box area / photo area over the 525 annotated potholes in the train split.
SMALL_POTHOLE, LARGE_POTHOLE = 0.004, 0.014
SEVERITIES = ("Berat", "Sedang", "Ringan")
SOURCES = ("Survei", "Dokumentasi internal", "Laporan warga")
STATUSES = (
    "Belum ditinjau",
    "Diverifikasi",
    "Dijadwalkan",
    "Dikerjakan",
    "Selesai",
    "Ditolak",
)
CLOSED = ("Selesai", "Ditolak")


def priority(kind: str, score: float, area: float) -> float:
    """0-100 score from the damage class, relative box area (0-1), and detector confidence."""
    weight = CLASSES[kind][2]
    size = min(area / FULL_AREA, 1.0)
    total = WEIGHTS["jenis"] * weight + WEIGHTS["luas"] * size + WEIGHTS["skor"] * score
    return round(100 * total, 1)


def level(value: float) -> str:
    return "Tinggi" if value >= HIGH else "Sedang" if value >= MEDIUM else "Rendah"


def severity(kind: str, area: float) -> str | None:
    """Estimated pothole severity from its size in the photo; None for cracks."""
    if kind != "pothole":
        return None
    return "Berat" if area >= LARGE_POTHOLE else "Sedang" if area >= SMALL_POTHOLE else "Ringan"


def save_report(fields: dict, size: tuple[int, int], findings: list) -> int:
    """Store one photo and its findings, given as (class, score, (x1, y1, x2, y2)) tuples."""
    columns = (
        "proyek_id",
        "wilayah",
        "ruas",
        "sumber",
        "catatan",
        "foto",
        "sidik",
        "model",
        "latensi_ms",
        "ambang",
        "lintang",
        "bujur",
    )
    with closing(connect()) as db, db:
        report_id = db.execute(
            f"INSERT INTO laporan (dibuat, {', '.join(columns)}) VALUES (?{', ?' * len(columns)})",
            (now(), *(fields[name] for name in columns)),
        ).lastrowid
        _save_findings(db, report_id, size, findings)
    return report_id


def _save_findings(db, report_id: int, size: tuple[int, int], findings: list) -> None:
    width, height = size
    for kind, score, (x1, y1, x2, y2) in findings:
        area = max(x2 - x1, 0) * max(y2 - y1, 0) / (width * height)
        db.execute(
            "INSERT INTO temuan (laporan_id, jenis, skor, x1, y1, x2, y2, luas, prioritas) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (report_id, kind, score, x1, y1, x2, y2, area, priority(kind, score, area)),
        )


def replace_findings(
    report_id: int, size: tuple[int, int], findings: list, analysis: tuple[str, float, float]
) -> None:
    """Store a new analysis (model, latency, threshold) of a stored photo.

    A reviewed photo goes back to waiting, because the review was of the old boxes. The note stays.
    """
    with closing(connect()) as db, db:
        db.execute(
            "UPDATE laporan SET model = ?, latensi_ms = ?, ambang = ? WHERE id = ?",
            (*analysis, report_id),
        )
        db.execute("DELETE FROM temuan WHERE laporan_id = ?", (report_id,))
        _save_findings(db, report_id, size, findings)
        last = db.execute(
            "SELECT status, keterangan FROM riwayat WHERE laporan_id = ? ORDER BY id DESC",
            (report_id,),
        ).fetchone()
        if last and last["status"] != STATUSES[0]:
            db.execute(
                "INSERT INTO riwayat (laporan_id, status, keterangan, waktu) VALUES (?, ?, ?, ?)",
                (report_id, STATUSES[0], last["keterangan"], now()),
            )


def save_project(name: str, area: str, owner: int, project_id: int | None = None) -> int | None:
    """Create a project of ``owner``, or rename one. Returns its id, or None when not theirs."""
    try:
        with closing(connect()) as db, db:
            if project_id is None:
                return db.execute(
                    "INSERT INTO proyek (nama, daerah, dibuat, pemilik_id) VALUES (?, ?, ?, ?)",
                    (name, area, now(), owner),
                ).lastrowid
            changed = db.execute(
                "UPDATE proyek SET nama = ?, daerah = ? WHERE id = ? AND pemilik_id = ?",
                (name, area, project_id, owner),
            )
            return project_id if changed.rowcount else None
    except sqlite3.IntegrityError as error:
        raise ValueError("Nama proyek sudah dipakai.") from error


def delete_project(project_id: int) -> bool:
    """Delete a project without photos. One with photos is refused, so no data goes by accident."""
    try:
        with closing(connect()) as db, db:
            return db.execute("DELETE FROM proyek WHERE id = ?", (project_id,)).rowcount == 1
    except sqlite3.IntegrityError as error:
        raise ValueError("Proyek masih berisi foto, jadi tidak bisa dihapus.") from error


def list_projects(owner: int | None = None) -> list[dict]:
    """The projects of one account (or all) with its open damage and progress, worst mean photo score first."""
    with closing(connect()) as db:
        projects = [
            dict(row)
            for row in db.execute(
                "SELECT * FROM proyek WHERE ?1 IS NULL OR pemilik_id = ?1", (owner,)
            )
        ]
    groups = defaultdict(list)
    for report in list_reports(owner=owner):
        groups[report["proyek_id"]].append(report)
    for project in projects:
        reports = groups[project["id"]]
        project |= _totals([r for r in reports if r["status"] not in CLOSED])
        project["total_foto"] = len(reports)
        project["ditutup"] = sum(r["status"] in CLOSED for r in reports)
        project["terlambat"] = sum(r["terlambat"] for r in reports)
        waiting = [r for r in reports if r["status"] == STATUSES[0]]
        project["belum_ditinjau"] = len(waiting)
        project["sebaran"] = {
            name: sum(r["tingkat"] == name for r in reports)
            for name in ("Tinggi", "Sedang", "Rendah", "Tanpa temuan")
        }
        # Cover photos for the dashboard: waiting ones first, highest priority first.
        project["sampul"] = [r["id"] for r in (waiting or reports)[:4]]
        project["terakhir"] = max((r["dibuat"] for r in reports), default=None)
    return sorted(projects, key=lambda p: (-p["rata_skor"], p["nama"]))


def owns_project(owner: int, project_id: int) -> bool:
    with closing(connect()) as db:
        row = db.execute(
            "SELECT 1 FROM proyek WHERE id = ? AND pemilik_id = ?", (project_id, owner)
        ).fetchone()
    return row is not None


def owns_report(owner: int, report_id: int) -> bool:
    with closing(connect()) as db:
        row = db.execute(
            "SELECT 1 FROM laporan l JOIN proyek p ON p.id = l.proyek_id "
            "WHERE l.id = ? AND p.pemilik_id = ?",
            (report_id, owner),
        ).fetchone()
    return row is not None


def update_report(report_id: int, region: str, road: str, location: tuple) -> bool:
    with closing(connect()) as db, db:
        changed = db.execute(
            "UPDATE laporan SET wilayah = ?, ruas = ?, lintang = ?, bujur = ? WHERE id = ?",
            (region, road, *location, report_id),
        )
    return changed.rowcount == 1


def _exists(db, report_id: int) -> bool:
    row = db.execute("SELECT 1 FROM laporan WHERE id = ?", (report_id,)).fetchone()
    return row is not None


def set_status(report_id: int, status: str, note: str) -> bool:
    if status not in STATUSES:
        raise ValueError(f"Status harus salah satu dari: {', '.join(STATUSES)}.")
    with closing(connect()) as db, db:
        if not _exists(db, report_id):
            return False
        db.execute(
            "INSERT INTO riwayat (laporan_id, status, keterangan, waktu) VALUES (?, ?, ?, ?)",
            (report_id, status, note, now()),
        )
    return True


def assign(report_id: int, officer: str, due: str) -> bool:
    """Give a report to a named person with a target date (YYYY-MM-DD)."""
    officer = " ".join(officer.split())
    if not 1 <= len(officer) <= 60:
        raise ValueError("Nama penanggung jawab harus 1 sampai 60 karakter.")
    try:
        due_date = date.fromisoformat(due)
    except ValueError as error:
        raise ValueError("Tenggat harus berupa tanggal.") from error
    if due_date < date.today():
        raise ValueError("Tenggat tidak boleh sebelum hari ini.")
    with closing(connect()) as db, db:
        if not _exists(db, report_id):
            return False
        db.execute(
            "INSERT OR REPLACE INTO penugasan (laporan_id, petugas, tenggat) VALUES (?, ?, ?)",
            (report_id, officer, due_date.isoformat()),
        )
    return True


def list_reports(project_id: int | None = None, owner: int | None = None) -> list[dict]:
    """Reports of one account, one project, or all, highest priority first.

    Each has its findings, history, and assignment.
    """
    with closing(connect()) as db:
        reports = [
            dict(row)
            for row in db.execute(
                "SELECT * FROM laporan WHERE (?1 IS NULL OR proyek_id = ?1) AND (?2 IS NULL OR "
                "proyek_id IN (SELECT id FROM proyek WHERE pemilik_id = ?2))",
                (project_id, owner),
            )
        ]
        findings, history = defaultdict(list), defaultdict(list)
        for row in db.execute("SELECT * FROM temuan ORDER BY prioritas DESC"):
            extra = {
                "nama": CLASSES[row["jenis"]][1],
                "keparahan": severity(row["jenis"], row["luas"]),
            }
            findings[row["laporan_id"]].append(dict(row) | extra)
        for row in db.execute("SELECT * FROM riwayat ORDER BY id"):
            history[row["laporan_id"]].append(
                {key: row[key] for key in ("status", "keterangan", "waktu")}
            )
        tasks = {
            row["laporan_id"]: dict(row)
            for row in db.execute("SELECT laporan_id, petugas, tenggat FROM penugasan")
        }
    today = date.today().isoformat()
    for report in reports:
        found = report["temuan"] = findings[report["id"]]
        report["riwayat"] = history[report["id"]]
        report["status"] = report["riwayat"][-1]["status"] if report["riwayat"] else STATUSES[0]
        report["prioritas"] = max((f["prioritas"] for f in found), default=0.0)
        report["tingkat"] = level(report["prioritas"]) if found else "Tanpa temuan"
        worst = [s for s in SEVERITIES if any(f["keparahan"] == s for f in found)]
        report["keparahan"] = worst[0] if worst else None
        task = tasks.get(report["id"], {})
        for key in ("petugas", "tenggat"):
            report[key] = task.get(key)
        report["terlambat"] = bool(
            task and task["tenggat"] < today and report["status"] not in CLOSED
        )
    return sorted(reports, key=lambda r: (-r["prioritas"], r["id"]))


def _totals(reports: list[dict]) -> dict:
    potholes = Counter(f["keparahan"] for r in reports for f in r["temuan"] if f["keparahan"])
    return {
        "foto": len(reports),
        "temuan": sum(len(r["temuan"]) for r in reports),
        "lubang": potholes.total(),
        **{name.lower(): potholes[name] for name in SEVERITIES},
        "tinggi": sum(r["tingkat"] == "Tinggi" for r in reports),
        "prioritas": max((r["prioritas"] for r in reports), default=0.0),
        "rata_skor": round(sum(r["prioritas"] for r in reports) / max(len(reports), 1), 1),
    }


def by_region(reports: list[dict]) -> list[dict]:
    """Open damage per region, worst mean photo score first.

    The mean, not the sum, so a region is not ranked worse only for sending more photos.
    """
    groups = defaultdict(list)
    for report in reports:
        if report["status"] not in CLOSED:
            groups[report["wilayah"]].append(report)
    rows = [{"wilayah": name} | _totals(group) for name, group in groups.items()]
    return sorted(rows, key=lambda r: (-r["rata_skor"], r["wilayah"]))


def by_road(reports: list[dict]) -> list[dict]:
    """Roads with open damage, in the suggested order of inspection."""
    groups = defaultdict(list)
    for report in reports:
        if report["status"] not in CLOSED and report["temuan"]:
            groups[report["wilayah"], report["ruas"]].append(report)
    rows = [
        {"wilayah": region, "ruas": road} | _totals(group)
        for (region, road), group in groups.items()
    ]
    rows.sort(key=lambda r: (-r["prioritas"], -r["berat"], -r["lubang"]))
    for rank, row in enumerate(rows, 1):
        row["urutan"] = rank
        row["tingkat"] = level(row["prioritas"])
    return rows


def statistics(reports: list[dict]) -> dict:
    """Totals for the overview. Handling time runs from the upload to the last "Selesai"."""
    days = [
        (
            datetime.fromisoformat(r["riwayat"][-1]["waktu"]) - datetime.fromisoformat(r["dibuat"])
        ).total_seconds()
        / 86400
        for r in reports
        if r["status"] == "Selesai"
    ]
    statuses = Counter(r["status"] for r in reports)
    sources = Counter(r["sumber"] for r in reports)
    kinds = Counter(f["nama"] for r in reports for f in r["temuan"])
    return {
        "per_status": {s: statuses[s] for s in STATUSES},
        "per_sumber": {s: sources[s] for s in SOURCES},
        "per_jenis": {name: kinds[name] for _, name, _ in CLASSES.values()},
        "terlambat": sum(r["terlambat"] for r in reports),
        "tanpa_lokasi": sum(r["lintang"] is None for r in reports),
        "rata_hari_selesai": round(sum(days) / len(days), 1) if days else None,
    }


def record(actor: str, action: str) -> None:
    """Add one line to the audit trail."""
    with closing(connect()) as db, db:
        db.execute(
            "INSERT INTO audit (waktu, pelaku, aksi) VALUES (?, ?, ?)", (now(), actor, action)
        )


def audit_trail(actor: str) -> list[dict]:
    """The last 100 actions of one account."""
    with closing(connect()) as db:
        rows = db.execute(
            "SELECT waktu, pelaku, aksi FROM audit WHERE pelaku = ? ORDER BY id DESC LIMIT 100",
            (actor,),
        )
        return [dict(row) for row in rows]


def photo_of(report_id: int) -> str | None:
    with closing(connect()) as db:
        row = db.execute("SELECT foto FROM laporan WHERE id = ?", (report_id,)).fetchone()
    return row["foto"] if row else None


def delete_report(report_id: int) -> bool:
    name = photo_of(report_id)
    if name is None:
        return False
    with closing(connect()) as db, db:
        db.execute("DELETE FROM laporan WHERE id = ?", (report_id,))
    (data_dir() / "foto" / name).unlink(missing_ok=True)
    return True
