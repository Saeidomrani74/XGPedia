"""PERF-08: یک اتصال برای همهٔ رویدادهای یک رندر؛ ردیف‌ها همان قبلی؛ کش آماده‌سازی محدود."""
from __future__ import annotations

import sqlite3

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import routine_manager, sqlite_util

_BODY = "".join(f'<div class="xm" data-mod="m{i}"></div>' for i in range(8))
_STABLE = ("kind", "name", "status", "live_ok_count", "fallback_count", "fail_count", "last_source", "last_error")


def _rows(path):
    return [{k: r[k] for k in _STABLE} for r in ct.load_telemetry_rows(path)]


def test_one_connection_and_same_rows_as_event_by_event(tmp_path, monkeypatch) -> None:
    batched, single = tmp_path / "b.sqlite", tmp_path / "s.sqlite"
    for is_sample in (False, True):
        ct.record_capability("module", "card", "fallback" if is_sample else "live_ok", db_path=single)
        for i in range(8):
            ct.record_capability("card_module", f"card::m{i}", "fallback" if is_sample else "live_ok", db_path=single)
    opened: list[int] = []
    real = sqlite3.connect
    monkeypatch.setattr(sqlite3, "connect", lambda *a, **k: opened.append(1) or real(*a, **k))
    assert ct.record_card_render_modules("card", _BODY, db_path=batched) == [f"m{i}" for i in range(8)]
    assert len(opened) == 1
    ct.record_card_render_modules("card", _BODY, is_sample=True, db_path=batched)
    monkeypatch.setattr(sqlite3, "connect", real)
    assert _rows(batched) == _rows(single)


def test_init_cache_keeps_one_entry_per_file(tmp_path) -> None:
    path = tmp_path / "many.sqlite"
    for _ in range(30):
        ct.record_capability("endpoint", "x", db_path=path)
        routine_manager._connect(path).close()
    for cache in (ct._INITIALIZED_DBS, routine_manager._INITIALIZED_DBS):
        assert len([k for k in cache if k[0] == str(path.resolve())]) == 1
    seen: set = set()
    for i in range(30):
        conn = sqlite_util.connect(tmp_path / "u.sqlite", "CREATE TABLE IF NOT EXISTS t (a INTEGER);", seen)
        conn.execute("INSERT INTO t VALUES (?)", (i,))
        conn.commit()
        conn.close()
    assert len(seen) == 1
