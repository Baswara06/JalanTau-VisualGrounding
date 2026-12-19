"""Back up the register (database and photos) to a zip file: python scripts/cadangkan.py"""

import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src import db  # noqa: E402

db.load_env(ROOT / ".env")

name = f"jalantau-{datetime.now():%Y%m%d-%H%M%S}.zip"
print("Cadangan dibuat:", db.backup(ROOT / "outputs" / "cadangan" / name))
