"""One command to install JalanTau and (optionally) start it.

    python scripts/pasang.py              # install: virtual environment, packages, YOLO weights
    python scripts/pasang.py --jalankan   # install if needed, then start the app

Safe to run again: what is already there is kept. Only the standard library is used, so any
Python 3.10 or newer can run it (on Windows `py scripts/pasang.py` works too).
"""

from __future__ import annotations

import argparse
import contextlib
import hashlib
import subprocess
import sys
import urllib.request
import venv
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VENV = ROOT / ".venv"
PYTHON = VENV / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
WEIGHTS = ROOT / "models" / "roadspot-yolo.pt"
# The weights evaluated in the report (yolo-v3); the same checksum is written in README.md.
WEIGHTS_URL = "https://github.com/Baswara06/JalanTau-VisualGrounding/releases/download/yolo-v3/roadspot-yolo.pt"
WEIGHTS_SHA256 = "3a4e75e681106d4049df6c092dd42b6838514f026232cc6e420b5ca4a8546112"


def say(text: str) -> None:
    print(f"\n==> {text}", flush=True)


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for block in iter(lambda: file.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def make_environment() -> None:
    if PYTHON.exists():
        say("Lingkungan Python (.venv) sudah ada.")
        return
    say("Membuat lingkungan Python (.venv) ...")
    venv.create(VENV, with_pip=True)


def install_packages() -> None:
    for name in ("requirements.txt", "requirements-yolo.txt"):
        say(f"Memasang paket dari {name} (pertama kali bisa beberapa menit) ...")
        subprocess.run([str(PYTHON), "-m", "pip", "install", "-r", str(ROOT / name)], check=True)


def download_weights() -> bool:
    """Fetch the YOLO weights and check them. Without them the app still runs on Grounding DINO."""
    if WEIGHTS.exists() and sha256(WEIGHTS) == WEIGHTS_SHA256:
        say("Bobot YOLO sudah ada dan benar.")
        return True
    say("Mengunduh bobot YOLO (sekitar 40 MB) ...")
    WEIGHTS.parent.mkdir(exist_ok=True)
    part = WEIGHTS.with_suffix(".part")
    try:
        with urllib.request.urlopen(WEIGHTS_URL, timeout=60) as reply, part.open("wb") as out:
            total = int(reply.headers.get("Content-Length") or 0)
            done = 0
            while block := reply.read(1 << 20):
                out.write(block)
                done += len(block)
                if total:
                    print(f"\r    {done / 1e6:5.1f} dari {total / 1e6:.1f} MB", end="", flush=True)
        print()
        if sha256(part) != WEIGHTS_SHA256:
            raise ValueError("checksum tidak cocok, berkas rusak atau berubah")
        part.replace(WEIGHTS)
        return True
    except (OSError, ValueError) as error:
        part.unlink(missing_ok=True)
        print(f"\n    Gagal mengunduh bobot: {error}")
        print("    Aplikasi tetap bisa jalan dengan Grounding DINO (akurasi lebih rendah).")
        print(f"    Unduh manual dari {WEIGHTS_URL}")
        print(f"    lalu simpan sebagai {WEIGHTS.relative_to(ROOT)}")
        return False


def start() -> None:
    say("Menjalankan aplikasi. Buka http://127.0.0.1:7860 di browser. Ctrl+C untuk berhenti.")
    with contextlib.suppress(KeyboardInterrupt):
        subprocess.run([str(PYTHON), "app.py"], cwd=ROOT, check=False)


def main() -> int:
    parser = argparse.ArgumentParser(description="Pasang JalanTau dengan satu perintah.")
    parser.add_argument(
        "--jalankan", action="store_true", help="jalankan aplikasi setelah dipasang"
    )
    parser.add_argument("--tanpa-paket", action="store_true", help="lewati pemasangan paket")
    parser.add_argument("--tanpa-model", action="store_true", help="lewati unduhan bobot YOLO")
    args = parser.parse_args()

    # kept although the project targets 3.10: an older Python still gets a clear message
    if sys.version_info < (3, 10):  # noqa: UP036
        print(f"Butuh Python 3.10 atau lebih baru, yang dipakai {sys.version.split()[0]}.")
        return 1
    try:
        make_environment()
        if not args.tanpa_paket:
            install_packages()
        weights = args.tanpa_model or download_weights()
    except subprocess.CalledProcessError as error:
        print(f"\nPerintah gagal ({error.returncode}). Cek koneksi internet lalu jalankan lagi.")
        return 1

    say("Selesai." if weights else "Selesai, tanpa bobot YOLO.")
    run = ".venv\\Scripts\\python.exe" if sys.platform == "win32" else ".venv/bin/python"
    print(f"    Untuk menjalankan lain kali: {run} app.py")
    if args.jalankan:
        start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
