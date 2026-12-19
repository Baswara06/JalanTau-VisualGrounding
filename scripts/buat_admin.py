"""Create the first agency admin account: python scripts/buat_admin.py"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import akun, db  # noqa: E402

db.load_env(db.ROOT / ".env")

name = input("Nama pengguna admin: ")
password = getpass.getpass(f"Kata sandi (minimal {akun.MIN_PASSWORD} karakter): ")
if password != getpass.getpass("Ulangi kata sandi: "):
    sys.exit("Kata sandi tidak sama.")
try:
    akun.create_user(name, password, "admin")
except ValueError as error:
    sys.exit(str(error))
print("Akun admin dibuat. Buka http://127.0.0.1:7860/dinas")
