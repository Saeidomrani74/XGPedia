"""DATA-05 — سخت‌سازی بکاپ و مهاجرت SQLite (پورت D173..D178 آرشیو)؛ هر تصمیم یک تست."""
from __future__ import annotations

import os
import sqlite3
import time
from pathlib import Path

import pytest

from src.xgpedia import db as db_mod


@pytest.fixture
def path(tmp_path, monkeypatch):
    p = tmp_path / "xgpedia.sqlite"
    monkeypatch.setattr(db_mod, "DATABASE_PATH", p)
    return p


def _legacy(path: Path, version: int) -> None:
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE marker (v TEXT)")
    con.execute("INSERT INTO marker VALUES ('old')")
    con.execute(f"PRAGMA user_version = {version}")
    con.commit()
    con.close()


def _tables(path: Path) -> set[str]:
    con = sqlite3.connect(path)
    try:
        return {r[0] for r in con.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    finally:
        con.close()


def test_d173_backups_in_the_same_second_do_not_collide(path):
    _legacy(path, 7)
    made = [db_mod.backup_database(path) for _ in range(3)]
    assert len(set(made)) == 3 and all(p.is_file() for p in made)


@pytest.mark.parametrize("version", [2, 0])
def test_d174_failed_pre_migration_backup_stops_the_migration(path, monkeypatch, version):
    _legacy(path, version)

    def broken(*a, **k):
        raise OSError("disk full")

    monkeypatch.setattr(db_mod, "backup_database", broken)
    with pytest.raises(RuntimeError, match="backup"):
        db_mod.init_db()
    assert _tables(path) == {"marker"}


def test_d175_newer_schema_is_refused(path):
    _legacy(path, db_mod.SCHEMA_VERSION + 1)
    with pytest.raises(RuntimeError, match="newer"):
        db_mod.init_db()
    assert _tables(path) == {"marker"}


def test_d176_interrupted_backup_is_never_published(path, monkeypatch):
    _legacy(path, 7)

    class Dying(sqlite3.Connection):
        def backup(self, target, **kw):
            super().backup(target, **kw)
            raise sqlite3.OperationalError("interrupted")

    real = sqlite3.connect
    monkeypatch.setattr(db_mod.sqlite3, "connect", lambda *a, **k: real(*a, factory=Dying, **k))
    with pytest.raises(sqlite3.OperationalError):
        db_mod.backup_database(path)
    assert [p for p in (path.parent / "backups").iterdir() if p.suffix != ".lock"] == []


def test_d177_rotation_never_removes_the_backup_just_made(path):
    _legacy(path, 7)
    backups = path.parent / "backups"
    backups.mkdir()
    future = time.time() + 3600
    for i in range(14):
        old = backups / f"xgpedia_manual_20260101T0000{i:02d}Z.sqlite"
        old.write_bytes(b"x")
        os.utime(old, (future, future))
    made = db_mod.backup_database(path)
    assert made.is_file() and len(list(backups.glob("*.sqlite"))) == 14


def test_d178_pruning_leaves_sibling_database_backups(path):
    _legacy(path, 7)
    sibling = path.with_name("xgpedia_manual.sqlite")
    _legacy(sibling, 7)
    theirs = db_mod.backup_database(sibling)
    old_theirs = theirs.parent / "xgpedia_archive_manual_20260101T000000Z.sqlite"
    old_theirs.write_bytes(b"x")
    mine = [db_mod.backup_database(path) for _ in range(2)]
    db_mod.prune_backups(path, keep_last=1)
    assert theirs.is_file() and old_theirs.is_file()
    assert sum(p.is_file() for p in mine) == 1
