"""SQLite connection, numbered schema migrations, and backups for the damage register."""

from __future__ import annotations

import os
import sqlite3
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR_ENV = "JALANTAU_DATA_DIR"

# One entry per schema version. Never edit an entry that has been used: add a new one at the end.
MIGRATIONS = (
    """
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
    CREATE TABLE IF NOT EXISTS riwayat (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        laporan_id INTEGER NOT NULL REFERENCES laporan(id) ON DELETE CASCADE,
        status TEXT NOT NULL,
        keterangan TEXT NOT NULL,
        waktu TEXT NOT NULL
    );
    CREATE TABLE IF NOT EXISTS pengguna (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL UNIQUE,
        peran TEXT NOT NULL,
        sandi TEXT NOT NULL,
        aktif INTEGER NOT NULL DEFAULT 1
    );
    CREATE TABLE IF NOT EXISTS sesi (
        token TEXT PRIMARY KEY,
        pengguna_id INTEGER NOT NULL REFERENCES pengguna(id) ON DELETE CASCADE,
        berakhir REAL NOT NULL
    );
    """,
    """
    CREATE TABLE proyek (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL UNIQUE,
        daerah TEXT NOT NULL,
        dibuat TEXT NOT NULL
    );
    ALTER TABLE laporan ADD COLUMN proyek_id INTEGER REFERENCES proyek(id);
    INSERT INTO proyek (nama, daerah, dibuat)
        SELECT 'Data lama', 'Belum diisi', MIN(dibuat) FROM laporan HAVING COUNT(*) > 0;
    UPDATE laporan SET proyek_id = (SELECT id FROM proyek);
    ALTER TABLE laporan ADD COLUMN wilayah TEXT NOT NULL DEFAULT 'Belum diisi';
    ALTER TABLE laporan ADD COLUMN sumber TEXT NOT NULL DEFAULT 'Survei';
    ALTER TABLE laporan ADD COLUMN sidik TEXT;
    ALTER TABLE laporan ADD COLUMN lintang REAL;
    ALTER TABLE laporan ADD COLUMN bujur REAL;
    CREATE TABLE penugasan (
        laporan_id INTEGER PRIMARY KEY REFERENCES laporan(id) ON DELETE CASCADE,
        petugas_id INTEGER NOT NULL REFERENCES pengguna(id),
        tenggat TEXT NOT NULL
    );
    CREATE TABLE audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        waktu TEXT NOT NULL,
        pelaku TEXT NOT NULL,
        aksi TEXT NOT NULL
    );
    CREATE INDEX temuan_laporan ON temuan(laporan_id);
    CREATE INDEX riwayat_laporan ON riwayat(laporan_id);
    CREATE INDEX laporan_proyek ON laporan(proyek_id, wilayah);
    CREATE UNIQUE INDEX laporan_sidik ON laporan(sidik);
    CREATE INDEX sesi_pengguna ON sesi(pengguna_id);
    """,
    # The same photo may be uploaded again, so its fingerprint is no longer unique.
    "DROP INDEX laporan_sidik",
    # The detector threshold of the last analysis; NULL for photos stored before this.
    "ALTER TABLE laporan ADD COLUMN ambang REAL",
    # The person in charge is typed as a name, so a field crew without an account can be assigned.
    """
    CREATE TABLE penugasan_baru (
        laporan_id INTEGER PRIMARY KEY REFERENCES laporan(id) ON DELETE CASCADE,
        petugas TEXT NOT NULL,
        tenggat TEXT NOT NULL
    );
    INSERT INTO penugasan_baru (laporan_id, petugas, tenggat)
        SELECT t.laporan_id, p.nama, t.tenggat
        FROM penugasan t JOIN pengguna p ON p.id = t.petugas_id;
    DROP TABLE penugasan;
    ALTER TABLE penugasan_baru RENAME TO penugasan
    """,
    # Every account has its own projects, so a name only has to be unique per account. Projects
    # made before this belong to the first account.
    """
    CREATE TABLE proyek_baru (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nama TEXT NOT NULL,
        daerah TEXT NOT NULL,
        dibuat TEXT NOT NULL,
        pemilik_id INTEGER REFERENCES pengguna(id),
        UNIQUE (pemilik_id, nama)
    );
    INSERT INTO proyek_baru (id, nama, daerah, dibuat, pemilik_id)
        SELECT id, nama, daerah, dibuat, (SELECT MIN(id) FROM pengguna) FROM proyek;
    DROP TABLE proyek;
    ALTER TABLE proyek_baru RENAME TO proyek
    """,
)


def now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def data_dir() -> Path:
    path = Path(os.environ.get(DATA_DIR_ENV) or ROOT / "outputs" / "rekap")
    (path / "foto").mkdir(parents=True, exist_ok=True)
    return path


def _version(db: sqlite3.Connection) -> int:
    return db.execute("PRAGMA user_version").fetchone()[0]


def _migrate(db: sqlite3.Connection) -> None:
    db.execute("PRAGMA journal_mode = WAL")
    # The write lock makes a second process wait, then see the new version and skip the work.
    db.execute("BEGIN IMMEDIATE")
    try:
        for number in range(_version(db), len(MIGRATIONS)):
            for statement in MIGRATIONS[number].split(";"):
                db.execute(statement)
            db.execute(f"PRAGMA user_version = {number + 1}")
        db.commit()
    except sqlite3.Error:
        db.rollback()
        raise


def connect() -> sqlite3.Connection:
    db = sqlite3.connect(data_dir() / "jalantau.db", timeout=10)
    db.row_factory = sqlite3.Row
    if _version(db) < len(MIGRATIONS):
        # Off while migrating: a rebuilt table is dropped while other tables still point to it.
        db.execute("PRAGMA foreign_keys = OFF")
        _migrate(db)
    db.execute("PRAGMA foreign_keys = ON")
    return db


def backup(target: Path) -> Path:
    """Zip a consistent copy of the database, without login sessions, and all photos."""
    target.parent.mkdir(parents=True, exist_ok=True)
    copy_path = target.with_suffix(".db")
    with closing(connect()) as db, closing(sqlite3.connect(copy_path)) as copy:
        db.backup(copy)
        copy.execute("DELETE FROM sesi")
        copy.commit()
        copy.execute("VACUUM")
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as archive:
        archive.write(copy_path, "jalantau.db")
        for photo in sorted((data_dir() / "foto").glob("*.jpg")):
            archive.write(photo, f"foto/{photo.name}")
    copy_path.unlink()
    target.chmod(0o600)
    return target
