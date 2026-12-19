"""Damage register for road agencies: SQLite storage and a repair-priority heuristic.

The priority score is a hand-set rule for ordering photos to inspect. It is not a measure of
structural severity and has not been validated with a road agency. Box area is measured in the
photo, so it depends on how close the camera was.
"""

from __future__ import annotations

import os
import secrets
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR_ENV = "JALANTAU_DATA_DIR"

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
STATUSES = ("Diterima", "Diverifikasi", "Dijadwalkan", "Dikerjakan", "Selesai", "Ditolak")
TICKET_ALPHABET = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"  # no 0/O or 1/I, easy to read aloud

SCHEMA = """
CREATE TABLE IF NOT EXISTS laporan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    dibuat TEXT NOT NULL,
    ruas TEXT NOT NULL,
    catatan TEXT NOT NULL,
    foto TEXT NOT NULL,
    model TEXT NOT NULL,
    latensi_ms REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS temuan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL REFERENCES laporan(id) ON DELETE CASCADE,
    jenis TEXT NOT NULL,
    skor REAL NOT NULL,
    x1 REAL NOT NULL, y1 REAL NOT NULL, x2 REAL NOT NULL, y2 REAL NOT NULL,
    luas REAL NOT NULL,
    prioritas REAL NOT NULL
);
CREATE TABLE IF NOT EXISTS tiket (
    laporan_id INTEGER PRIMARY KEY REFERENCES laporan(id) ON DELETE CASCADE,
    kode TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS riwayat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL REFERENCES laporan(id) ON DELETE CASCADE,
    status TEXT NOT NULL,
    keterangan TEXT NOT NULL,
    waktu TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS pemilik (
    laporan_id INTEGER PRIMARY KEY REFERENCES laporan(id) ON DELETE CASCADE,
    pengguna_id INTEGER NOT NULL
);
CREATE TABLE IF NOT EXISTS pesan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    laporan_id INTEGER NOT NULL REFERENCES laporan(id) ON DELETE CASCADE,
    dari TEXT NOT NULL,
    isi TEXT NOT NULL,
    waktu TEXT NOT NULL
);
"""


def data_dir() -> Path:
    path = Path(os.environ.get(DATA_DIR_ENV) or ROOT / "outputs" / "rekap")
    (path / "foto").mkdir(parents=True, exist_ok=True)
    return path


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(data_dir() / "jalantau.db")
    db.row_factory = sqlite3.Row
    db.execute("PRAGMA foreign_keys = ON")
    db.executescript(SCHEMA)
    return db


def priority(kind: str, score: float, area: float) -> float:
    """0-100 score from the damage class, relative box area (0-1), and detector confidence."""
    weight = CLASSES[kind][2]
    size = min(area / FULL_AREA, 1.0)
    total = WEIGHTS["jenis"] * weight + WEIGHTS["luas"] * size + WEIGHTS["skor"] * score
    return round(100 * total, 1)


def level(value: float) -> str:
    return "Tinggi" if value >= HIGH else "Sedang" if value >= MEDIUM else "Rendah"


def save_report(ruas, catatan, photo_name, model, latency_ms, size, findings) -> int:
    """Store one photo and its findings, given as (class, score, (x1, y1, x2, y2)) tuples."""
    width, height = size
    with closing(connect()) as db, db:
        report_id = db.execute(
            "INSERT INTO laporan (dibuat, ruas, catatan, foto, model, latensi_ms) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                ruas,
                catatan,
                photo_name,
                model,
                latency_ms,
            ),
        ).lastrowid
        for kind, score, (x1, y1, x2, y2) in findings:
            area = max(x2 - x1, 0) * max(y2 - y1, 0) / (width * height)
            db.execute(
                "INSERT INTO temuan (laporan_id, jenis, skor, x1, y1, x2, y2, luas, prioritas) "
                "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (report_id, kind, score, x1, y1, x2, y2, area, priority(kind, score, area)),
            )
    return report_id


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def open_ticket(report_id: int, owner_id: int | None = None) -> str:
    """Give a citizen report a random ticket code, its first status, and optionally an owner."""
    code = "JT-" + "".join(secrets.choice(TICKET_ALPHABET) for _ in range(8))
    with closing(connect()) as db, db:
        db.execute("INSERT INTO tiket (laporan_id, kode) VALUES (?, ?)", (report_id, code))
        db.execute(
            "INSERT INTO riwayat (laporan_id, status, keterangan, waktu) VALUES (?, ?, ?, ?)",
            (report_id, STATUSES[0], "Laporan masuk.", _now()),
        )
        if owner_id is not None:
            db.execute(
                "INSERT INTO pemilik (laporan_id, pengguna_id) VALUES (?, ?)",
                (report_id, owner_id),
            )
    return code


def set_status(report_id: int, status: str, note: str) -> bool:
    if status not in STATUSES:
        raise ValueError(f"Status harus salah satu dari: {', '.join(STATUSES)}.")
    with closing(connect()) as db, db:
        if db.execute("SELECT 1 FROM laporan WHERE id = ?", (report_id,)).fetchone() is None:
            return False
        db.execute(
            "INSERT INTO riwayat (laporan_id, status, keterangan, waktu) VALUES (?, ?, ?, ?)",
            (report_id, status, note, _now()),
        )
    return True


def add_message(report_id: int, sender: str, text: str) -> bool:
    """A complaint or question from the reporter ("warga") or a reply from the agency ("dinas")."""
    with closing(connect()) as db, db:
        if db.execute("SELECT 1 FROM laporan WHERE id = ?", (report_id,)).fetchone() is None:
            return False
        db.execute(
            "INSERT INTO pesan (laporan_id, dari, isi, waktu) VALUES (?, ?, ?, ?)",
            (report_id, sender, text, _now()),
        )
    return True


def report_of(code: str) -> int | None:
    with closing(connect()) as db:
        row = db.execute(
            "SELECT laporan_id FROM tiket WHERE kode = ?", (code.strip().upper(),)
        ).fetchone()
    return row["laporan_id"] if row else None


def _messages(db: sqlite3.Connection, report_id: int) -> list[dict]:
    rows = db.execute(
        "SELECT dari, isi, waktu FROM pesan WHERE laporan_id = ? ORDER BY id", (report_id,)
    )
    return [dict(row) for row in rows]


def tickets_of(owner_id: int) -> list[dict]:
    """The reports filed by one citizen account, newest first."""
    with closing(connect()) as db:
        codes = db.execute(
            "SELECT t.kode FROM pemilik p JOIN tiket t ON t.laporan_id = p.laporan_id "
            "WHERE p.pengguna_id = ? ORDER BY p.laporan_id DESC",
            (owner_id,),
        ).fetchall()
    return [ticket_status(row["kode"]) for row in codes]


def ticket_status(code: str) -> dict | None:
    """What a citizen may see for a ticket: no photo, detections, or internal notes."""
    with closing(connect()) as db:
        row = db.execute(
            "SELECT t.kode, l.id, l.ruas, l.dibuat FROM tiket t "
            "JOIN laporan l ON l.id = t.laporan_id WHERE t.kode = ?",
            (code.strip().upper(),),
        ).fetchone()
        if row is None:
            return None
        history = [
            dict(h)
            for h in db.execute(
                "SELECT status, keterangan, waktu FROM riwayat WHERE laporan_id = ? ORDER BY id",
                (row["id"],),
            )
        ]
        messages = _messages(db, row["id"])
    return {
        "kode": row["kode"],
        "ruas": row["ruas"],
        "dibuat": row["dibuat"],
        "status": history[-1]["status"],
        "riwayat": history,
        "pesan": messages,
    }


def list_reports() -> list[dict]:
    """Every report with its findings, highest priority first."""
    with closing(connect()) as db:
        reports = [dict(row) for row in db.execute("SELECT * FROM laporan")]
        for report in reports:
            ticket = db.execute(
                "SELECT kode FROM tiket WHERE laporan_id = ?", (report["id"],)
            ).fetchone()
            latest = db.execute(
                "SELECT status FROM riwayat WHERE laporan_id = ? ORDER BY id DESC",
                (report["id"],),
            ).fetchone()
            report["kode"] = ticket["kode"] if ticket else None
            report["status"] = latest["status"] if latest else STATUSES[0]
            report["pesan"] = _messages(db, report["id"])
            report["temuan"] = [
                dict(row) | {"nama": CLASSES[row["jenis"]][1]}
                for row in db.execute(
                    "SELECT * FROM temuan WHERE laporan_id = ? ORDER BY prioritas DESC",
                    (report["id"],),
                )
            ]
            report["prioritas"] = max((f["prioritas"] for f in report["temuan"]), default=0.0)
            report["tingkat"] = level(report["prioritas"]) if report["temuan"] else "Tanpa temuan"
    return sorted(reports, key=lambda r: (-r["prioritas"], r["id"]))


def summarize(reports: list[dict]) -> list[dict]:
    """One row per road section, ordered by the recommendation: what to inspect first."""
    sections: dict[str, dict] = {}
    for report in reports:
        row = sections.setdefault(
            report["ruas"],
            {
                "ruas": report["ruas"],
                "foto": 0,
                "temuan": 0,
                "lubang": 0,
                "tinggi": 0,
                "prioritas": 0.0,
            },
        )
        row["foto"] += 1
        row["temuan"] += len(report["temuan"])
        row["lubang"] += sum(f["jenis"] == "pothole" for f in report["temuan"])
        row["tinggi"] += report["tingkat"] == "Tinggi"
        row["prioritas"] = max(row["prioritas"], report["prioritas"])
    ordered = sorted(sections.values(), key=lambda s: (-s["prioritas"], -s["tinggi"], -s["lubang"]))
    for rank, row in enumerate(ordered, 1):
        row["urutan"] = rank
        row["tingkat"] = level(row["prioritas"]) if row["temuan"] else "Tanpa temuan"
    return ordered


def delete_report(report_id: int) -> bool:
    with closing(connect()) as db, db:
        row = db.execute("SELECT foto FROM laporan WHERE id = ?", (report_id,)).fetchone()
        if row is None:
            return False
        db.execute("DELETE FROM laporan WHERE id = ?", (report_id,))
    (data_dir() / "foto" / row["foto"]).unlink(missing_ok=True)
    return True
