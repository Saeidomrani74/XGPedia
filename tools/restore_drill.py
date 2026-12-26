"""تمرین بازیابی بکاپ پایگاه داده در مسیر ایزوله (Stage Two / DATA-06).

Usage:
    python tools/restore_drill.py --work-dir <empty-dir> [--db <clone.sqlite>] [--json <report.json>]

بدون ``--db`` یک پایگاه دادهٔ مصنوعی از SCHEMA خود پروژه ساخته و در همهٔ جدول‌ها ردیف
نشانده می‌شود؛ با ``--db`` یک کپی سازگار (backup API) از فایل داده‌شده در پوشهٔ کاری ساخته
می‌شود و خود آن فایل فقط خوانده می‌شود. سپس دو سناریو اجرا می‌شود:

  A) هم‌نسخه: بکاپ از پایگاه v7 با ``backup_database``، بازیابی در مسیر جدا،
     ``PRAGMA integrity_check``، نسخهٔ اسکیما و هویت ردیف‌های همهٔ جدول‌ها.
  B) پس از مهاجرت: شبیه‌سازی پایگاه v6 (اسکیمای فعلی منهای ستون‌هایی که ``_migrate``
     اضافه می‌کند)، اجرای واقعی ``init_db``، بازیابی بکاپ ``pre_v7``، بررسی سالم بودن
     نقطهٔ بازگشت، و تمرین بازگشت و مهاجرت دوباره.

پایگاه v6 این تمرین شبیه‌سازی‌شده است، نه DDL تاریخی نسخهٔ ۶؛ گام‌های بازگشت در
``docs/RESTORE_DRILL_RUNBOOK_FA.md`` آمده است. خروجی خط فرمان ASCII است؛ کد خروج ۰ یعنی
همهٔ بررسی‌ها گذشتند.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import sqlite3
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

from src.xgpedia import db as xgpedia_db

SIMULATED_LEGACY_VERSION = 6
# ستون‌هایی که _migrate با ALTER TABLE ADD COLUMN به پایگاه‌های قدیمی اضافه می‌کند
MIGRATION_COLUMNS: tuple[tuple[str, str], ...] = (
    ("fixtures", "matchday"),
    ("posts", "draft_json"),
    ("publishing_logs", "platform"),
    ("publishing_logs", "error_detail"),
    ("team_enrichments", "wave_json"),
)
SEED_ROWS_PER_TABLE = 3
TIME_LIKE = ("_at", "_utc", "tehran_date", "match_date", "_time_tehran")


def _connect(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(str(path), timeout=30.0)


def _tables(conn: sqlite3.Connection) -> list[str]:
    rows = conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name"
    ).fetchall()
    return [str(r[0]) for r in rows]


def _columns(conn: sqlite3.Connection, table: str) -> list[str]:
    return [str(r[1]) for r in conn.execute(f'PRAGMA table_info("{table}")').fetchall()]


def fingerprint(conn: sqlite3.Connection, table: str, columns: list[str] | None = None) -> dict:
    """تعداد ردیف‌ها و SHA-256 محتوای جدول به‌ترتیبِ ستون‌ها؛ برای مقایسهٔ هویت ردیف‌ها."""
    cols = columns or _columns(conn, table)
    select = ", ".join(f'"{c}"' for c in cols)
    order = ", ".join(str(i + 1) for i in range(len(cols)))
    digest = hashlib.sha256()
    rows = 0
    for row in conn.execute(f'SELECT {select} FROM "{table}" ORDER BY {order}'):
        digest.update(repr(tuple(row)).encode("utf-8"))
        rows += 1
    return {"rows": rows, "sha256": digest.hexdigest()}


def database_fingerprint(
    conn: sqlite3.Connection, columns_by_table: dict[str, list[str]] | None = None
) -> dict[str, dict]:
    out = {}
    for table in _tables(conn):
        out[table] = fingerprint(conn, table, (columns_by_table or {}).get(table))
    return out


def integrity_check(conn: sqlite3.Connection) -> str:
    return str(conn.execute("PRAGMA integrity_check").fetchone()[0])


def restore_copy(src: Path, dst: Path) -> None:
    """کپی سازگار با backup API خود SQLite (WAL-safe)؛ هم برای بکاپ‌گیری و هم برای بازیابی."""
    src_conn = _connect(src)
    dst_conn = _connect(dst)
    try:
        src_conn.backup(dst_conn)
    finally:
        dst_conn.close()
        src_conn.close()


def _with_project_db_path(path: Path, fn):
    """اجرای تابعی از لایهٔ DB پروژه روی مسیر داده‌شده؛ متغیر ماژول بعد از کار برگردانده می‌شود."""
    previous = xgpedia_db.DATABASE_PATH
    xgpedia_db.DATABASE_PATH = path
    try:
        return fn()
    finally:
        xgpedia_db.DATABASE_PATH = previous


def _seed_value(table: str, column: str, ctype: str, index: int):
    """مقدار نمونه با نوع ستون؛ متن‌ها فارسی+انگلیسی‌اند تا مشکل انکدینگ هم دیده شود."""
    upper = ctype.upper()
    if "INT" in upper:
        return 1000 + index
    if "REAL" in upper or "FLOA" in upper or "DOUB" in upper:
        return index + 0.5
    if column.endswith("_json") or column.endswith("_jsons"):
        return json.dumps({"drill": index, "name": "دریل"}, ensure_ascii=False)
    if column.endswith(("tehran_date", "match_date")):
        return f"2026-12-{10 + index:02d}"
    if column.endswith(TIME_LIKE):
        return f"2026-12-{10 + index:02d}T18:30:00Z"
    return f"دریل {table}.{column} {index}"


def seed_rows(conn: sqlite3.Connection) -> dict[str, int]:
    """نشاندن ردیف‌های نمونه در همهٔ جدول‌ها بر اساس خود اسکیما (بدون دانستن نام جدول‌ها)."""
    counts: dict[str, int] = {}
    for table in _tables(conn):
        info = conn.execute(f'PRAGMA table_info("{table}")').fetchall()
        for index in range(SEED_ROWS_PER_TABLE):
            values = {}
            for _cid, name, ctype, notnull, default, pk in info:
                required = bool(pk) or (notnull and default is None)
                # ستون‌های nullable در ردیف‌های زوج مقدار دارند و در ردیف‌های فرد NULL می‌مانند
                if not required and index % 2 == 1:
                    continue
                values[str(name)] = _seed_value(table, str(name), str(ctype or ""), index)
            columns = ", ".join(f'"{c}"' for c in values)
            marks = ", ".join("?" for _ in values)
            conn.execute(f'INSERT INTO "{table}" ({columns}) VALUES ({marks})', tuple(values.values()))
        counts[table] = int(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
    return counts


def create_synthetic_database(path: Path) -> dict[str, int]:
    """پایگاه v7 مصنوعی: اسکیما با init_db خود پروژه ساخته می‌شود و سپس ردیف‌ها نشسته می‌شوند."""
    path.parent.mkdir(parents=True, exist_ok=True)
    _with_project_db_path(path, xgpedia_db.init_db)
    conn = _connect(path)
    try:
        counts = seed_rows(conn)
        conn.commit()
    finally:
        conn.close()
    return counts


def strip_migration_columns(path: Path) -> list[str]:
    """شبیه‌سازی پایگاه قدیمی: حذف ستون‌های مهاجرت از روی DDL همان جدول و ثبت user_version=6."""
    removed: list[str] = []
    conn = _connect(path)
    try:
        for table, column in MIGRATION_COLUMNS:
            row = conn.execute(
                "SELECT sql FROM sqlite_master WHERE type='table' AND name=?", (table,)
            ).fetchone()
            if row is None:
                raise RuntimeError(f"table missing while simulating the legacy schema: {table}")
            if column not in _columns(conn, table):
                continue
            lines = str(row[0]).splitlines()
            pattern = re.compile(rf'\s*"?{re.escape(column)}"?\s')
            kept = [line for line in lines if not pattern.match(line)]
            if len(kept) == len(lines):
                raise RuntimeError(f"column definition line not found: {table}.{column}")
            ddl = re.sub(r",(\s*)\)", r"\1)", "\n".join(kept), count=1)
            # جدول بدون آن ستون با همان DDL ساخته می‌شود و ردیف‌های موجود در آن کپی می‌شوند
            temp_table = f"{table}__drill_old"
            temp_ddl = re.sub(
                r"CREATE\s+TABLE\s+(IF\s+NOT\s+EXISTS\s+)?[\"'`]?(\w+)[\"'`]?",
                f'CREATE TABLE "{temp_table}"',
                ddl,
                count=1,
            )
            if temp_table not in temp_ddl:
                raise RuntimeError(f"could not rename table in its DDL: {table}")
            kept_columns = [c for c in _columns(conn, table) if c != column]
            rows_before = int(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
            conn.execute(temp_ddl)
            columns_sql = ", ".join(f'"{c}"' for c in kept_columns)
            conn.execute(f'INSERT INTO "{temp_table}" ({columns_sql}) SELECT {columns_sql} FROM "{table}"')
            conn.execute(f'DROP TABLE "{table}"')
            conn.execute(f'ALTER TABLE "{temp_table}" RENAME TO "{table}"')
            rows_after = int(conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0])
            if rows_after != rows_before:
                raise RuntimeError(
                    f"row count changed while removing {table}.{column}: {rows_before} -> {rows_after}"
                )
            removed.append(f"{table}.{column}")
        conn.execute(f"PRAGMA user_version = {SIMULATED_LEGACY_VERSION}")
        conn.commit()
    finally:
        conn.close()
    return removed


def _check(checks: list[dict], name: str, ok: bool, **detail) -> bool:
    checks.append({"name": name, "ok": bool(ok), "detail": detail})
    return bool(ok)


def _remove_wal_files(path: Path) -> None:
    """حذف فایل‌های -wal/-shm متعلق به فایل قبلی؛ در بازگشت، WAL کهنه نباید به فایل بازیابی‌شده بچسبد."""
    for suffix in ("-wal", "-shm"):
        stale = path.with_name(path.name + suffix)
        if stale.exists():
            stale.unlink()


def run_drill(work_dir: Path, db_path: Path | None = None) -> dict:
    """اجرای کامل تمرین در ``work_dir`` (باید خالی یا ناموجود باشد) و بازگرداندن گزارش."""
    work = Path(work_dir)
    if work.exists() and any(work.iterdir()):
        raise FileExistsError(f"work dir is not empty: {work}")
    work.mkdir(parents=True, exist_ok=True)
    checks: list[dict] = []

    # ۱) منبع: پایگاه مصنوعی، یا کپی سازگار از کلون داده‌شده
    source = work / "source.sqlite"
    if db_path is None:
        seeded = create_synthetic_database(source)
        kind = "synthetic"
    else:
        given = Path(db_path)
        if not given.is_file() or given.stat().st_size == 0:
            raise FileNotFoundError(f"database clone not found or empty: {given}")
        restore_copy(given, source)
        kind = "clone"
        conn = sqlite3.connect(f"file:{given.as_posix()}?mode=ro", uri=True)
        try:
            external_before = database_fingerprint(conn)
        finally:
            conn.close()

    conn = _connect(source)
    try:
        journal = str(conn.execute("PRAGMA journal_mode").fetchone()[0])
        source_version = xgpedia_db.get_schema_version(conn)
        source_columns = {t: _columns(conn, t) for t in _tables(conn)}
        source_fp = database_fingerprint(conn)
    finally:
        conn.close()
    conn = _connect(source)
    try:
        _check(checks, "source.integrity", integrity_check(conn) == "ok")
    finally:
        conn.close()
    _check(checks, "source.schema_version", source_version == xgpedia_db.SCHEMA_VERSION,
           version=source_version, expected=xgpedia_db.SCHEMA_VERSION)
    if kind == "synthetic":
        _check(checks, "source.seeded_rows", bool(seeded) and all(n > 0 for n in seeded.values()),
               tables=len(seeded))

    # ۲) سناریوی A — هم‌نسخه: بکاپ و بازیابی
    backup = xgpedia_db.backup_database(source, reason="drill_same_version")
    _check(checks, "A.backup_created", backup is not None and Path(backup).is_file(),
           path=str(backup) if backup else None)
    restored_a = work / "restored_same_version.sqlite"
    restore_copy(Path(backup), restored_a)
    conn = _connect(restored_a)
    try:
        _check(checks, "A.restored_integrity", integrity_check(conn) == "ok")
        _check(checks, "A.restored_schema_version", xgpedia_db.get_schema_version(conn) == xgpedia_db.SCHEMA_VERSION,
               version=xgpedia_db.get_schema_version(conn))
        _check(checks, "A.table_set", _tables(conn) == sorted(source_columns))
        _check(checks, "A.row_identity", database_fingerprint(conn) == source_fp)
    finally:
        conn.close()

    # ۳) سناریوی B — پس از مهاجرت: پایگاه v6 شبیه‌سازی‌شده، مهاجرت واقعی، بکاپ pre_v7
    legacy = work / "legacy_v6.sqlite"
    restore_copy(source, legacy)
    removed = strip_migration_columns(legacy)
    _check(checks, "B.legacy_simulated", len(removed) == len(MIGRATION_COLUMNS), removed=removed)
    conn = _connect(legacy)
    try:
        legacy_columns = {t: _columns(conn, t) for t in _tables(conn)}
        legacy_fp = database_fingerprint(conn, legacy_columns)
        _check(checks, "B.legacy_schema_version",
               xgpedia_db.get_schema_version(conn) == SIMULATED_LEGACY_VERSION,
               version=xgpedia_db.get_schema_version(conn))
        missing_absent = all(
            column not in legacy_columns[table] for table, column in MIGRATION_COLUMNS
        )
        _check(checks, "B.legacy_lacks_migration_columns", missing_absent)
    finally:
        conn.close()
    # پایگاه شبیه‌سازی‌شده باید همان ردیف‌های منبع را (منهای ستون‌های حذف‌شده) داشته باشد؛
    # بدون این بررسی، مقایسه‌های بعدی روی جدول خالی به‌طور بی‌صدا گذر می‌کنند
    conn = _connect(source)
    try:
        source_fp_on_legacy_columns = database_fingerprint(conn, legacy_columns)
    finally:
        conn.close()
    _check(checks, "B.legacy_rows_preserved", legacy_fp == source_fp_on_legacy_columns)

    _with_project_db_path(legacy, xgpedia_db.init_db)
    conn = _connect(legacy)
    try:
        _check(checks, "B.migrated_schema_version",
               xgpedia_db.get_schema_version(conn) == xgpedia_db.SCHEMA_VERSION,
               version=xgpedia_db.get_schema_version(conn))
        added = all(column in _columns(conn, table) for table, column in MIGRATION_COLUMNS)
        _check(checks, "B.migration_columns_added", added)
        # هویت ردیف‌ها روی ستون‌های v6: مهاجرت هیچ ردیف قدیمی را عوض یا حذف نکرده است
        _check(checks, "B.rows_preserved_by_migration",
               database_fingerprint(conn, legacy_columns) == legacy_fp)
    finally:
        conn.close()
    pre_backups = sorted((legacy.parent / "backups").glob("legacy_v6_pre_v7_from_v6_*.sqlite"))
    _check(checks, "B.pre_migration_backup_created", len(pre_backups) == 1,
           paths=[p.name for p in pre_backups])

    restored_b = work / "restored_pre_migration.sqlite"
    restore_copy(pre_backups[0], restored_b)
    conn = _connect(restored_b)
    try:
        _check(checks, "B.restored_integrity", integrity_check(conn) == "ok")
        _check(checks, "B.restored_schema_version",
               xgpedia_db.get_schema_version(conn) == SIMULATED_LEGACY_VERSION,
               version=xgpedia_db.get_schema_version(conn))
        _check(checks, "B.restored_column_set",
               {t: _columns(conn, t) for t in _tables(conn)} == legacy_columns)
        _check(checks, "B.restored_row_identity", database_fingerprint(conn) == legacy_fp)
    finally:
        conn.close()

    # ۴) تمرین بازگشت: جایگزینی پایگاه با بکاپ pre_v7 و مهاجرت دوباره
    failed_copy = work / "legacy_v6.failed_v7.sqlite"
    shutil.copyfile(legacy, failed_copy)
    restore_copy(restored_b, legacy)
    _remove_wal_files(legacy)
    conn = _connect(legacy)
    try:
        rolled_back = (
            xgpedia_db.get_schema_version(conn) == SIMULATED_LEGACY_VERSION
            and database_fingerprint(conn) == legacy_fp
        )
        _check(checks, "rollback.restored_legacy_state", rolled_back)
    finally:
        conn.close()
    _with_project_db_path(legacy, xgpedia_db.init_db)
    conn = _connect(legacy)
    try:
        reupgraded = (
            xgpedia_db.get_schema_version(conn) == xgpedia_db.SCHEMA_VERSION
            and database_fingerprint(conn, legacy_columns) == legacy_fp
        )
        _check(checks, "rollback.reupgrade_after_rollback", reupgraded)
    finally:
        conn.close()

    # ۵) تمرین نباید منبع خودش را تغییر داده باشد
    conn = _connect(source)
    try:
        _check(checks, "source.untouched", database_fingerprint(conn) == source_fp)
    finally:
        conn.close()
    if db_path is not None:
        conn = sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True)
        try:
            _check(checks, "clone.untouched", database_fingerprint(conn) == external_before)
        finally:
            conn.close()

    ok = all(c["ok"] for c in checks)
    report = {
        "ok": ok,
        "work_dir": str(work),
        "source": {"kind": kind, "path": str(source), "journal_mode": journal,
                   "schema_version": source_version,
                   "given_clone": str(db_path) if db_path else None},
        "checks": checks,
        "tables": source_fp,
        "seeded_rows": seeded if kind == "synthetic" else None,
        "removed_columns": removed,
        "artifacts": {
            "same_version_backup": str(backup) if backup else None,
            "restored_same_version": str(restored_a),
            "legacy_v6": str(legacy),
            "pre_migration_backup": str(pre_backups[0]) if pre_backups else None,
            "restored_pre_migration": str(restored_b),
            "failed_copy_kept": str(failed_copy),
        },
        "summary": _summary(checks),
    }
    return report


def _summary(checks: list[dict]) -> str:
    by_name = {c["name"]: c["ok"] for c in checks}

    def flag(name: str) -> str:
        return "OK" if by_name.get(name) else "FAIL"

    failed = [c["name"] for c in checks if not c["ok"]]
    result = "OK" if not failed else "FAIL"
    return (
        f"checks={len(checks)} failed={len(failed)}"
        f" A.integrity={flag('A.restored_integrity')}"
        f" A.schema=7:{flag('A.restored_schema_version')}"
        f" A.rows={flag('A.row_identity')}"
        f" B.pre_backup={flag('B.pre_migration_backup_created')}"
        f" B.restored_v6_integrity={flag('B.restored_integrity')}"
        f" B.restored_v6_schema=6:{flag('B.restored_schema_version')}"
        f" B.rows={flag('B.restored_row_identity')}"
        f" rollback={flag('rollback.restored_legacy_state')}"
        f" reupgrade={flag('rollback.reupgrade_after_rollback')}"
        f" result={result}"
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Isolated backup/restore drill for the XGPedia SQLite database (DATA-06)."
    )
    parser.add_argument(
        "--work-dir", type=Path, required=True,
        help="empty (or not yet existing) directory for all drill files",
    )
    parser.add_argument(
        "--db", type=Path, default=None,
        help="database clone to drill on (opened read-only; never the live database file)",
    )
    parser.add_argument("--json", type=Path, default=None, help="write the full report here")
    args = parser.parse_args(argv)
    try:
        report = run_drill(args.work_dir, db_path=args.db)
    except (FileExistsError, FileNotFoundError) as exc:
        print(f"error: {exc}")
        return 2
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for check in report["checks"]:
        print(f"  [{'OK' if check['ok'] else 'FAIL'}] {check['name']}")
    print(report["summary"])
    return 0 if report["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
