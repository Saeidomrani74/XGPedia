"""ARCH-07 — `routine_state` و `sqlite_util` جدا شدند و مسیرهای قدیمی import سالم‌اند."""
from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]

MOVED = (
    "_LOCK", "_INITIALIZED_DBS", "_SCHEMA_SQL", "_TEHRAN_TZ", "_build_tehran_tz", "now_tehran",
    "_active_db_path", "_connect", "is_engine_enabled", "set_engine_enabled", "claim_routine_run",
    "release_routine_claim", "renew_routine_lease", "reclaim_stale_running_runs", "has_run_fired",
    "_date_from_run_key", "record_routine_run", "prune_old_routine_runs", "list_today_runs",
    "_load_recent_used_hashes", "is_content_used", "record_content_used", "prune_old_content_used",
)


def test_moved_names_are_the_same_objects_in_routine_runner() -> None:
    from src.xgpedia.core import routine_runner, routine_state

    for name in MOVED:
        if name == "_active_db_path":
            continue  # conftest هر دو ماژول را جداگانه با گارد DB آزمایشی می‌پوشاند
        assert getattr(routine_runner, name) is getattr(routine_state, name), name


def test_state_functions_never_fall_back_to_the_project_database() -> None:
    """A20: با محیط پاک‌شده، گارد conftest باید ماژول تازه را هم بپوشاند."""
    from src.xgpedia.core import routine_state

    project_db = ROOT / "data" / "dev.sqlite"
    with patch.dict(os.environ, {}, clear=True):
        assert routine_state._active_db_path() != project_db


def test_sqlite_util_resolves_and_opens(tmp_path: Path) -> None:
    from src.xgpedia.core import sqlite_util

    target = tmp_path / "sub" / "x.sqlite"
    initialized: set = set()
    conn = sqlite_util.connect(target, "CREATE TABLE IF NOT EXISTS t (a INTEGER);", initialized)
    try:
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
        assert conn.execute("SELECT COUNT(*) FROM t").fetchone()[0] == 0
    finally:
        conn.close()
    assert len(initialized) == 1
    with patch.dict(os.environ, {"DATABASE_PATH": str(target)}):
        assert sqlite_util.active_db_path() == target
    assert sqlite_util.active_db_path(target) == target
