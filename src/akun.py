"""Agency accounts and sessions. Passwords and session tokens are stored hashed."""

from __future__ import annotations

import hashlib
import os
import secrets
import sqlite3
import time
from contextlib import closing

from src.db import connect

ROLES = ("admin", "petugas")
MIN_PASSWORD = 10
SESSION_SECONDS = 8 * 3600


def _hash(password: str, salt: bytes) -> str:
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"{salt.hex()}${digest.hex()}"


def _matches(password: str, stored: str) -> bool:
    salt = bytes.fromhex(stored.split("$")[0])
    return secrets.compare_digest(_hash(password, salt), stored)


def _token_key(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def _check_length(password: str) -> None:
    if len(password) < MIN_PASSWORD:
        raise ValueError(f"Kata sandi minimal {MIN_PASSWORD} karakter.")


def create_user(name: str, password: str, role: str) -> None:
    name = name.strip().lower()
    if not name or len(name) > 40:
        raise ValueError("Nama pengguna wajib diisi, maksimal 40 karakter.")
    if role not in ROLES:
        raise ValueError(f"Peran harus salah satu dari: {', '.join(ROLES)}.")
    _check_length(password)
    try:
        with closing(connect()) as db, db:
            db.execute(
                "INSERT INTO pengguna (nama, peran, sandi) VALUES (?, ?, ?)",
                (name, role, _hash(password, secrets.token_bytes(16))),
            )
    except sqlite3.IntegrityError as error:
        raise ValueError("Nama pengguna sudah dipakai.") from error


def admin_from_env() -> str | None:
    """Create the admin named in .env if that name is new. Returns a message to print, if any."""
    name = os.environ.get("JALANTAU_ADMIN_NAMA", "").strip().lower()
    password = os.environ.get("JALANTAU_ADMIN_SANDI", "")
    if not name and not password:
        return None
    if any(user["nama"] == name for user in list_users()):
        return None
    try:
        create_user(name, password, "admin")
    except ValueError as error:
        return f"Akun admin dari .env tidak dibuat: {error}"
    return f"Akun admin '{name}' dibuat dari .env."


def login(name: str, password: str) -> str | None:
    """A new session token, or None when the name or password is wrong or the account is off."""
    with closing(connect()) as db, db:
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
    with closing(connect()) as db:
        row = db.execute(
            "SELECT p.id, p.nama, p.peran FROM sesi s JOIN pengguna p ON p.id = s.pengguna_id "
            "WHERE s.token = ? AND s.berakhir > ? AND p.aktif = 1",
            (_token_key(token), time.time()),
        ).fetchone()
    return dict(row) if row else None


def logout(token: str) -> None:
    with closing(connect()) as db, db:
        db.execute("DELETE FROM sesi WHERE token = ?", (_token_key(token),))


def list_users() -> list[dict]:
    with closing(connect()) as db:
        rows = db.execute("SELECT id, nama, peran, aktif FROM pengguna ORDER BY id")
        return [dict(row) for row in rows]


def set_active(user_id: int, active: bool) -> bool:
    with closing(connect()) as db, db:
        changed = db.execute("UPDATE pengguna SET aktif = ? WHERE id = ?", (active, user_id))
        if not active:
            db.execute("DELETE FROM sesi WHERE pengguna_id = ?", (user_id,))
    return changed.rowcount == 1


def set_password(user_id: int, new: str, old: str | None = None) -> bool:
    """Change a password and end every session. Pass `old` when users change their own."""
    _check_length(new)
    with closing(connect()) as db, db:
        row = db.execute("SELECT sandi FROM pengguna WHERE id = ?", (user_id,)).fetchone()
        if row is None or (old is not None and not _matches(old, row["sandi"])):
            return False
        hashed = _hash(new, secrets.token_bytes(16))
        db.execute("UPDATE pengguna SET sandi = ? WHERE id = ?", (hashed, user_id))
        db.execute("DELETE FROM sesi WHERE pengguna_id = ?", (user_id,))
    return True


def name_of(user_id: int) -> str:
    with closing(connect()) as db:
        row = db.execute("SELECT nama FROM pengguna WHERE id = ?", (user_id,)).fetchone()
    return row["nama"] if row else f"#{user_id}"
