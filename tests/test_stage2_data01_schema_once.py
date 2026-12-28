"""DATA-01 — اسکیما فقط در مهاجرت اجرا می‌شود؛ بکاپ pre_v7 کپی واقعی دیتابیس قدیمی است."""
from __future__ import annotations

import sqlite3

import pytest

from src.xgpedia import db as db_mod

V2 = """
CREATE TABLE fixtures (fixture_id TEXT PRIMARY KEY, provider TEXT NOT NULL, competition TEXT NOT NULL,
  season TEXT NOT NULL, kickoff_utc TEXT NOT NULL, home_team TEXT NOT NULL, away_team TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'scheduled', raw_payload_hash TEXT, collected_at TEXT NOT NULL);
INSERT INTO fixtures VALUES ('t:1','t','PL','2024-25','2024-09-01T12:00:00Z','Arsenal','Chelsea','finished',NULL,'x');
PRAGMA user_version = 2;
"""


def _tables(path):
    con = sqlite3.connect(path)
    try:
        return (
            {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%'")},
            con.execute("PRAGMA user_version").fetchone()[0],
            con.execute("SELECT fixture_id FROM fixtures").fetchall(),
        )
    finally:
        con.close()


@pytest.fixture
def path(tmp_path, monkeypatch):
    p = tmp_path / "old.sqlite"
    monkeypatch.setattr(db_mod, "DATABASE_PATH", p)
    return p


def test_upgrade_backup_holds_the_old_schema(path):
    con = sqlite3.connect(path)
    con.executescript(V2)
    con.close()
    db_mod.init_db()
    (backup,) = (path.parent / "backups").glob("old_pre_v7_from_v2_*.sqlite")
    assert _tables(backup) == ({"fixtures"}, 2, [("t:1",)])
    tables, version, rows = _tables(path)
    assert version == db_mod.SCHEMA_VERSION and rows == [("t:1",)]
    assert {"posts", "fixture_statistics", "reel_outbox"} <= tables


def test_fresh_and_current_databases_need_no_backup(path):
    db_mod.init_db()
    db_mod.init_db()
    with db_mod.db() as conn:
        assert db_mod.get_schema_version(conn) == db_mod.SCHEMA_VERSION
        assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert not (path.parent / "backups").exists()


def test_schema_script_runs_once(path, monkeypatch):
    runs = []

    class Counting(sqlite3.Connection):
        def executescript(self, script):
            runs.append(script)
            return super().executescript(script)

    real = sqlite3.connect
    monkeypatch.setattr(db_mod.sqlite3, "connect", lambda *a, **k: real(*a, factory=Counting, **k))
    db_mod.init_db()
    assert runs.count(db_mod.SCHEMA) == 1
