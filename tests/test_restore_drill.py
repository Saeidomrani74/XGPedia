"""Stage Two - Phase 1 / DATA-06: backup and restore drill on a cloned database.

``tools/restore_drill.py`` باید در مسیر ایزوله دو سناریو را بگذراند: بازیابی بکاپِ
پایگاه هم‌نسخه (v7) و بازیابی بکاپ pre_v7 پس از مهاجرت یک پایگاه قدیمی. پایگاه تمرین
مصنوعی است (هیچ پایگاه واقعی در تحویل نبود)؛ همین تمرین باید روی کلون واقعی مالک هم
تکرار شود.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from pathlib import Path

import pytest

from src.xgpedia import db as xgpedia_db
from tools.restore_drill import (
    MIGRATION_COLUMNS,
    SEED_ROWS_PER_TABLE,
    database_fingerprint,
    run_drill,
    seed_rows,
)

ROOT = Path(__file__).resolve().parents[1]
DRILL = ROOT / "tools" / "restore_drill.py"
EXPECTED_CHECKS = (
    "source.integrity",
    "source.schema_version",
    "source.seeded_rows",
    "A.backup_created",
    "A.restored_integrity",
    "A.restored_schema_version",
    "A.table_set",
    "A.row_identity",
    "B.legacy_simulated",
    "B.legacy_schema_version",
    "B.legacy_lacks_migration_columns",
    "B.legacy_rows_preserved",
    "B.migrated_schema_version",
    "B.migration_columns_added",
    "B.rows_preserved_by_migration",
    "B.pre_migration_backup_created",
    "B.restored_integrity",
    "B.restored_schema_version",
    "B.restored_column_set",
    "B.restored_row_identity",
    "rollback.restored_legacy_state",
    "rollback.reupgrade_after_rollback",
    "source.untouched",
)


def test_drill_passes_on_synthetic_database(tmp_path: Path) -> None:
    """هر دو سناریو روی پایگاه مصنوعی v7 بگذرند و بررسی‌ها کامل باشند."""
    previous = xgpedia_db.DATABASE_PATH
    report = run_drill(tmp_path / "drill")
    failed = [check for check in report["checks"] if not check["ok"]]
    assert report["ok"], failed
    assert [check["name"] for check in report["checks"]] == list(EXPECTED_CHECKS)
    assert report["source"]["kind"] == "synthetic"
    # SCHEMA پروژه journal_mode=WAL را تنظیم می‌کند؛ بکاپ باید WAL-safe باشد
    assert report["source"]["journal_mode"] == "wal"
    assert report["source"]["schema_version"] == xgpedia_db.SCHEMA_VERSION == 7
    assert len(report["tables"]) == 18
    assert all(table["rows"] == SEED_ROWS_PER_TABLE for table in report["tables"].values())
    assert report["removed_columns"] == [f"{table}.{column}" for table, column in MIGRATION_COLUMNS]
    for artifact in report["artifacts"].values():
        assert Path(artifact).exists()
    # نقطهٔ بازگشت (بکاپ pre_v7) ردیف‌های واقعی دارد و هنوز ستون‌های v7 در آن نیست
    conn = sqlite3.connect(report["artifacts"]["restored_pre_migration"])
    try:
        assert conn.execute("SELECT COUNT(*) FROM posts").fetchone()[0] == SEED_ROWS_PER_TABLE
        assert conn.execute("SELECT COUNT(*) FROM fixtures").fetchone()[0] == SEED_ROWS_PER_TABLE
        assert "draft_json" not in [row[1] for row in conn.execute("PRAGMA table_info(posts)")]
    finally:
        conn.close()
    # مسیر پیش‌فرض لایهٔ DB پروژه بعد از تمرین دست‌نخورده مانده است
    assert xgpedia_db.DATABASE_PATH == previous


def test_drill_uses_an_external_clone_without_touching_it(tmp_path: Path) -> None:
    """با ``db_path``، فقط یک کپی از کلون بررسی می‌شود و خود کلون بایت‌به‌بایت ردیف‌هایش می‌ماند."""
    clone = tmp_path / "owner_clone.sqlite"
    clone.parent.mkdir(parents=True, exist_ok=True)
    previous = xgpedia_db.DATABASE_PATH
    xgpedia_db.DATABASE_PATH = clone
    try:
        xgpedia_db.init_db()
    finally:
        xgpedia_db.DATABASE_PATH = previous
    conn = sqlite3.connect(clone)
    try:
        seed_rows(conn)
        conn.execute(
            "INSERT INTO posts (fixture_id, post_type, target_platform, title, caption, created_at)"
            " VALUES (?, ?, ?, ?, ?, ?)",
            ("provider:1", "preview", "telegram", "پیش‌نمایش دریل", "کپشن", "2026-12-25T00:00:00Z"),
        )
        conn.commit()
        before = database_fingerprint(conn)
    finally:
        conn.close()

    report = run_drill(tmp_path / "drill", db_path=clone)
    failed = [check for check in report["checks"] if not check["ok"]]
    assert report["ok"], failed
    assert report["source"]["kind"] == "clone"
    assert report["checks"][-1]["name"] == "clone.untouched" and report["checks"][-1]["ok"]
    assert report["tables"]["posts"]["rows"] == before["posts"]["rows"] == SEED_ROWS_PER_TABLE + 1

    conn = sqlite3.connect(clone)
    try:
        assert database_fingerprint(conn) == before
    finally:
        conn.close()


def test_drill_detects_a_restore_with_changed_rows(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """آزمون منفی: اگر ردیف‌های فایل بازیابی‌شده با منبع یکی نباشند، تمرین FAIL می‌دهد نه OK."""
    real_backup = xgpedia_db.backup_database

    def tampered_backup(db_path, *, reason: str = "manual"):
        path = real_backup(db_path, reason=reason)
        conn = sqlite3.connect(path)
        try:
            conn.execute("UPDATE posts SET title = 'changed after backup' WHERE post_id = 1000")
            conn.commit()
        finally:
            conn.close()
        return path

    monkeypatch.setattr(xgpedia_db, "backup_database", tampered_backup)
    report = run_drill(tmp_path / "drill")
    assert report["ok"] is False
    failed = {check["name"] for check in report["checks"] if not check["ok"]}
    assert {"A.row_identity", "B.restored_row_identity"} <= failed
    assert report["summary"].endswith("result=FAIL")


def test_drill_refuses_a_non_empty_work_dir(tmp_path: Path) -> None:
    """پوشهٔ کاری پر نشانهٔ خطر بازنویسی است و تمرین شروع نمی‌شود."""
    (tmp_path / "busy").mkdir()
    (tmp_path / "busy" / "keep.txt").write_text("x", encoding="utf-8")
    with pytest.raises(FileExistsError):
        run_drill(tmp_path / "busy")


def test_drill_cli_writes_ascii_summary_and_json_report(tmp_path: Path) -> None:
    """خط فرمان: کد خروج ۰، خلاصهٔ ASCII و گزارش JSON کامل."""
    work = tmp_path / "drill"
    report_path = tmp_path / "report.json"
    proc = subprocess.run(
        [sys.executable, str(DRILL), "--work-dir", str(work), "--json", str(report_path)],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert proc.stdout.isascii()
    assert proc.stdout.strip().splitlines()[-1].startswith("checks=23 failed=0")
    assert proc.stdout.strip().splitlines()[-1].endswith("result=OK")
    saved = json.loads(report_path.read_text(encoding="utf-8"))
    assert saved["ok"] is True
    assert [check["name"] for check in saved["checks"]] == list(EXPECTED_CHECKS)
