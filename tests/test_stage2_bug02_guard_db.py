"""BUG-02 — نگهبان داده از دیتابیس تنظیم‌شده می‌خواند."""
import sqlite3

from src.xgpedia import config
from src.xgpedia.core import data_quality_guard


def test_guard_reads_the_configured_database(tmp_path, monkeypatch):
    configured = tmp_path / "other.sqlite"
    sqlite3.connect(configured).close()
    monkeypatch.setattr(config, "DATABASE_PATH", configured)
    opened = []
    real_connect = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda p, *a, **k: opened.append(str(p)) or real_connect(p, *a, **k))
    data_quality_guard.find_finished_matches_missing_xg()
    assert opened == [str(configured)]
