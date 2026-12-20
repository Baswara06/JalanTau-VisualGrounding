"""Create an account from the terminal: python scripts/buat_akun.py"""

import getpass
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src import akun  # noqa: E402

name = input("Nama pengguna: ")
password = getpass.getpass(f"Kata sandi (minimal {akun.MIN_PASSWORD} karakter): ")
if password != getpass.getpass("Ulangi kata sandi: "):
    sys.exit("Kata sandi tidak sama.")
try:
    akun.create_user(name, password)
except ValueError as error:
    sys.exit(str(error))
print("Akun dibuat. Buka http://127.0.0.1:7860/masuk")
