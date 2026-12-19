"""Agency and citizen accounts, with sessions. Passwords and session tokens are stored hashed."""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
import time
from contextlib import closing

from src import rekap

ROLES = ("admin", "petugas", "warga")
MIN_PASSWORD = 10
SESSION_SECONDS = 8 * 3600

SCHEMA = """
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
"""


def _connect() -> sqlite3.Connection:
    db = rekap.connect()
    db.executescript(SCHEMA)
    return db


def _hash(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def _matches(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[0])
    return secrets.compare_digest(_hash(password, salt), stored)


def _token_key(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def create_user(name: str, password: str, role: str) -> None:
    name = name.strip().lower()
    if not name or len(name) > 40:
        raise ValueError("Nama pengguna wajib diisi, maksimal 40 karakter.")
    if role not in ROLES:
        raise ValueError(f"Peran harus salah satu dari: {', '.join(ROLES)}.")
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Kata sandi minimal {MIN_PASSWORD} karakter.")
    try:
        with closing(_connect()) as db, db:
            db.execute(
                "INSERT INTO pengguna (nama, peran, sandi) VALUES (?, ?, ?)",
                (name, role, _hash(password, secrets.token_bytes(16))),
            )
    except sqlite3.IntegrityError as error:
        raise ValueError("Nama pengguna sudah dipakai.") from error


def login(name: str, password: str) -> str | None:
    """A new session token, or None when the name or password is wrong or the account is off."""
    with closing(_connect()) as db, db:
        user = db.execute(
            "SELECT * FROM pengguna WHERE nama = ? AND aktif = 1", (name.strip().lower(),)
        ).fetchone()
        if user is None or not _matches(password, user["sandi"]):
            return None
        token = secrets.token_urlsafe(32)
        db.execute("DELETE FROM sesi WHERE berakhir < ?", (time.time(),))
        db.execute(
            "INSERT INTO sesi (token, pengguna_id, berakhir) VALUES (?, ?, ?)",
            (_token_key(token), user["id"], time.time() + SESSION_SECONDS),
        )
    return token


def user_of(token: str | None) -> dict | None:
    if not token:
        return None
    with closing(_connect()) as db:
        row = db.execute(
            "SELECT p.id, p.nama, p.peran FROM sesi s JOIN pengguna p ON p.id = s.pengguna_id "
            "WHERE s.token = ? AND s.berakhir > ? AND p.aktif = 1",
            (_token_key(token), time.time()),
        ).fetchone()
    return dict(row) if row else None


def logout(token: str) -> None:
    with closing(_connect()) as db, db:
        db.execute("DELETE FROM sesi WHERE token = ?", (_token_key(token),))


def list_users() -> list[dict]:
    with closing(_connect()) as db:
        rows = db.execute("SELECT id, nama, peran, aktif FROM pengguna ORDER BY id")
        return [dict(row) for row in rows]


def set_active(user_id: int, active: bool) -> bool:
    with closing(_connect()) as db, db:
        changed = db.execute("UPDATE pengguna SET aktif = ? WHERE id = ?", (active, user_id))
        if not active:
            db.execute("DELETE FROM sesi WHERE pengguna_id = ?", (user_id,))
    return changed.rowcount == 1
