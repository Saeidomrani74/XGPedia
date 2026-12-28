"""کمک‌تابع‌های SQLite موتور روتین (ARCH-07) — ماژول برگ."""
from __future__ import annotations

import os
import sqlite3
from pathlib import Path

from src.xgpedia.config import ROOT


def active_db_path(db_path: Path | None = None) -> Path:
    """ترتیب: آرگومان صریح، سپس `DATABASE_PATH`، سپس `data/dev.sqlite`."""
    if db_path is not None:
        return Path(db_path)
    env_p = str(os.environ.get("DATABASE_PATH") or "").strip()
    if env_p:
        return Path(env_p)
    return ROOT / "data" / "dev.sqlite"


def connect(path: Path, schema_sql: str, initialized: set[tuple[str, int, int, int]]) -> sqlite3.Connection:
    """اتصال با `Row` و `busy_timeout`؛ schema و WAL برای هر فایل یک بار اعمال می‌شود."""
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(path), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000")
    st = path.stat() if path.exists() else None
    key = (str(path.resolve()), st.st_dev, st.st_ino, st.st_ctime_ns) if st else (str(path.resolve()), 0, 0, 0)
    if key not in initialized:
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
        except sqlite3.DatabaseError:
            pass
        conn.executescript(schema_sql)
        st2 = path.stat() if path.exists() else None
        if st2:
            resolved = str(path.resolve())
            # یک ورودی برای هر فایل: در لینوکس ctime با هر نوشتن عوض می‌شود
            initialized.difference_update({k for k in initialized if k[0] == resolved})
            initialized.add((resolved, st2.st_dev, st2.st_ino, st2.st_ctime_ns))
    return conn
