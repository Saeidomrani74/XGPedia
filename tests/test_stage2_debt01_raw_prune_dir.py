"""DEBT-01 — پیش‌فرض پاک‌سازی خام همان جایی است که فایل‌های خام نوشته می‌شوند."""
from __future__ import annotations

import os

from src.xgpedia import db as db_mod


def test_default_directory_is_raw_payload_dir(monkeypatch, tmp_path):
    raw = tmp_path / "elsewhere"
    raw.mkdir()
    old = raw / "old.json"
    old.write_text("{}", encoding="utf-8")
    os.utime(old, (0, 0))
    monkeypatch.setattr(db_mod, "RAW_PAYLOAD_DIR", raw, raising=False)
    monkeypatch.setattr(db_mod, "DATABASE_PATH", tmp_path / "x.sqlite")
    assert db_mod.prune_raw_payloads(keep_min_files=0) == 1
