"""وضعیت ماندگار موتور روتین‌ها: قفل اسلات، دفتر اجرا و محتوای استفاده‌شده (ARCH-07).

از `routine_runner` جدا شده است؛ همهٔ نام‌ها از همان‌جا هم قابل import‌اند.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
import threading
from typing import Any

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import sqlite_util
from src.xgpedia.core.redact import redact_secrets

_LOCK = threading.Lock()
_INITIALIZED_DBS: set[tuple[str, int, int, int]] = set()
_active_db_path = sqlite_util.active_db_path


def _build_tehran_tz():
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Asia/Tehran")
    except Exception:
        return timezone(timedelta(hours=3, minutes=30))


_TEHRAN_TZ = _build_tehran_tz()


_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS routine_runs (
    run_key TEXT PRIMARY KEY,
    routine_id TEXT NOT NULL,
    tehran_date TEXT NOT NULL,
    target_ref TEXT NOT NULL DEFAULT 'daily',
    status TEXT NOT NULL DEFAULT 'ok',
    summary_fa TEXT NOT NULL DEFAULT '',
    fired_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS routine_content_used (
    content_hash TEXT PRIMARY KEY,
    card_type TEXT NOT NULL,
    label_fa TEXT NOT NULL DEFAULT '',
    used_at TEXT NOT NULL
);
"""


def now_tehran() -> datetime:
    return datetime.now(_TEHRAN_TZ)


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    return sqlite_util.connect(_active_db_path(db_path), _SCHEMA_SQL, _INITIALIZED_DBS)


def is_engine_enabled(db_path: Path | None = None) -> bool:
    rm.seed_default_routines(db_path=db_path, force=False)
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute(
                "SELECT value FROM routine_settings WHERE key = 'engine_enabled'"
            ).fetchone()
        finally:
            conn.close()
    if row is None:
        return True
    return str(row["value"]).strip().lower() in {"1", "true", "on", "yes"}


def set_engine_enabled(enabled: bool, db_path: Path | None = None) -> bool:
    rm.seed_default_routines(db_path=db_path, force=False)
    val = "1" if enabled else "0"
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO routine_settings(key, value, updated_at) VALUES ('engine_enabled', ?, ?)",
                (val, now),
            )
            conn.commit()
        finally:
            conn.close()
    return bool(enabled)


def claim_routine_run(
    run_key: str,
    routine_id: str,
    tehran_date: str,
    *,
    target_ref: str = "daily",
    lease_minutes: int = 15,
    db_path: Path | None = None,
) -> bool:
    """قفل اتمی اسلات پیش از ساخت کارت (`INSERT OR IGNORE` با وضعیت `running` و بازیابی lease منقضی‌شده)."""
    now = now_tehran()
    now_iso = now.isoformat(timespec="seconds")
    cutoff_iso = (now - timedelta(minutes=max(1, int(lease_minutes)))).isoformat(timespec="seconds")
    rk_date = _date_from_run_key(run_key, tehran_date)
    with _LOCK:
        conn = _connect(db_path)
        try:
            # بازیابی خودکار claim منقضی‌شده (در صورت کرش قبلی هنگام ساخت)
            conn.execute(
                "DELETE FROM routine_runs WHERE run_key = ? AND status = 'running' AND fired_at < ?",
                (run_key, cutoff_iso),
            )
            cur = conn.execute(
                """
                INSERT OR IGNORE INTO routine_runs
                    (run_key, routine_id, tehran_date, target_ref, status, summary_fa, fired_at)
                VALUES (?, ?, ?, ?, 'running', 'در حال ساخت کارت...', ?)
                """,
                (run_key, routine_id, rk_date, target_ref, now_iso),
            )
            conn.commit()
            return int(cur.rowcount or 0) == 1
        finally:
            conn.close()


def release_routine_claim(run_key: str, *, db_path: Path | None = None) -> None:
    """آزادسازی claim موقت `running` (مثلاً هنگام RoutineDeferred)."""
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute("DELETE FROM routine_runs WHERE run_key = ? AND status = 'running'", (run_key,))
            conn.commit()
        finally:
            conn.close()


def renew_routine_lease(run_key: str, *, db_path: Path | None = None) -> bool:
    """تمدید heartbeat/lease برای روتین در حال اجرا (مثلاً رندر طولانی ویدیو)."""
    now_iso = now_tehran().isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            cur = conn.execute(
                "UPDATE routine_runs SET fired_at = ? WHERE run_key = ? AND status = 'running'",
                (now_iso, run_key),
            )
            conn.commit()
            return (cur.rowcount or 0) > 0
        finally:
            conn.close()


def reclaim_stale_running_runs(*, lease_minutes: int = 15, db_path: Path | None = None) -> int:
    """پاک‌سازی اسلات‌های `running` منقضی‌شده از پردازش‌های کرش‌کرده تا کل روز قفل نمانند (G1-05)."""
    cutoff_iso = (now_tehran() - timedelta(minutes=max(1, int(lease_minutes)))).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            cur = conn.execute(
                "DELETE FROM routine_runs WHERE status = 'running' AND fired_at < ?",
                (cutoff_iso,),
            )
            conn.commit()
            return int(cur.rowcount or 0)
        finally:
            conn.close()


def has_run_fired(run_key: str, db_path: Path | None = None) -> bool:
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute("SELECT 1 FROM routine_runs WHERE run_key = ?", (run_key,)).fetchone()
        finally:
            conn.close()
    return row is not None


def _date_from_run_key(run_key: str, fallback: str) -> str:
    head = (run_key or "").split(":", 1)[0].strip()
    if len(head) == 10 and head[4] == "-" and head[7] == "-":
        return head
    return fallback


def record_routine_run(
    run_key: str,
    routine_id: str,
    tehran_date: str,
    *,
    target_ref: str = "daily",
    status: str = "ok",
    summary_fa: str = "",
    db_path: Path | None = None,
) -> None:
    fired_at = now_tehran().isoformat(timespec="seconds")
    clean_summary = redact_secrets(str(summary_fa or ""))[:400]
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO routine_runs
                    (run_key, routine_id, tehran_date, target_ref, status, summary_fa, fired_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (run_key, routine_id, tehran_date, target_ref, status, clean_summary, fired_at),
            )
            conn.commit()
        finally:
            conn.close()


def prune_old_routine_runs(*, keep_days: int = 90, db_path: Path | None = None) -> int:
    """پاک‌سازی رکوردهای قدیمی‌تر از `keep_days` روز در `routine_runs` برای جلوگیری از رشد بی‌رویهٔ دیتابیس."""
    cutoff = (now_tehran() - timedelta(days=max(1, int(keep_days)))).strftime("%Y-%m-%d")
    with _LOCK:
        conn = _connect(db_path)
        try:
            cur = conn.execute("DELETE FROM routine_runs WHERE tehran_date < ?", (cutoff,))
            conn.commit()
            return int(cur.rowcount or 0)
        finally:
            conn.close()


def list_today_runs(tehran_date: str | None = None, db_path: Path | None = None) -> dict[str, dict[str, Any]]:
    d = tehran_date or now_tehran().strftime("%Y-%m-%d")
    with _LOCK:
        conn = _connect(db_path)
        try:
            rows = conn.execute(
                "SELECT * FROM routine_runs WHERE tehran_date = ? ORDER BY fired_at DESC",
                (d,),
            ).fetchall()
        finally:
            conn.close()
    return {str(r["run_key"]): dict(r) for r in rows}


def _load_recent_used_hashes(*, within_days: int = 30, db_path: Path | None = None) -> set[str]:
    """بارگذاری یک‌جای هش‌های استفاده‌شده در یک کوئری واحد SQLite (رفع الگوی N+1)."""
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max(1, int(within_days)))).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            rows = conn.execute(
                "SELECT content_hash FROM routine_content_used WHERE used_at >= ?",
                (cutoff,),
            ).fetchall()
            return {str(r["content_hash"]) for r in rows}
        finally:
            conn.close()


def is_content_used(content_hash: str, *, within_days: int = 30, db_path: Path | None = None) -> bool:
    if not content_hash:
        return False
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max(1, int(within_days)))).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute(
                "SELECT 1 FROM routine_content_used WHERE content_hash = ? AND used_at >= ?",
                (content_hash, cutoff),
            ).fetchone()
        finally:
            conn.close()
    return row is not None


def record_content_used(
    content_hash: str,
    card_type: str,
    *,
    label_fa: str = "",
    db_path: Path | None = None,
) -> None:
    if not content_hash:
        return
    now_iso = datetime.now(timezone.utc).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO routine_content_used(content_hash, card_type, label_fa, used_at) VALUES (?, ?, ?, ?)",
                (content_hash, str(card_type), str(label_fa)[:200], now_iso),
            )
            conn.commit()
        finally:
            conn.close()


def prune_old_content_used(*, keep_days: int = 60, db_path: Path | None = None) -> int:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=max(1, int(keep_days)))).isoformat(timespec="seconds")
    with _LOCK:
        conn = _connect(db_path)
        try:
            cur = conn.execute("DELETE FROM routine_content_used WHERE used_at < ?", (cutoff,))
            conn.commit()
            return int(cur.rowcount or 0)
        finally:
            conn.close()
