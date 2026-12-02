"""موتور اجرای زندهٔ روتین‌های خودکارسازی XGPedia (`v0.95.8`).

این ماژول روتین‌های ذخیره‌شده در `routine_manager` را در زمان واقعی (به وقت تهران) ارزیابی،
زمان‌بندی، یکتاسازی (بدون تکرار در همان روز/مسابقه) و اجرا می‌کند و نتیجه را با دکمه‌های
تأیید و اجرای سریع به ادمین در تلگرام ارسال می‌کند.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import hashlib
import html
import inspect
import logging
import os
from pathlib import Path
import re
import sqlite3
import threading
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core.redact import redact_secrets

log = logging.getLogger(__name__)

_LOCK = threading.Lock()
_INITIALIZED_DBS: set[tuple[str, int, int, int]] = set()
def _build_tehran_tz():
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Asia/Tehran")
    except Exception:
        return timezone(timedelta(hours=3, minutes=30))


_TEHRAN_TZ = _build_tehran_tz()

_COMPETITION_PRIORITY: dict[str, int] = {
    "CL": 0,
    "EL": 1,
    "PL": 2,
    "PD": 3,
    "SA": 4,
    "BL1": 5,
    "FL1": 6,
    "PGPL": 7,
}

_WEEKDAY_MAP: dict[str, int] = {
    "MON": 0,
    "TUE": 1,
    "WED": 2,
    "THU": 3,
    "FRI": 4,
    "SAT": 5,
    "SUN": 6,
}

_CARD_TO_COMMAND: dict[str, str] = {
    "pre_match": "/cards",
    "post_match": "/postmatch",
    "standings": "/standings",
    "form_power": "/wrapup",
    "top_scorers": "/scorers",
    "matchday_results": "/results",
    "live_ticker": "/cards",
    "shotmap_xg": "/shotmap",
    "lineup_injuries": "/lineup",
    "matchweek_wrapup": "/wrapup",
    "player_card": "/player",
    "player_fc27": "/fc27",
    "h2h_players": "/h2hplayers",
    "h2h_teams": "/h2hteams",
    "players_rating": "/ratings",
    "value_radar": "/value",
    "transfer_radar": "/transfers",
    "injury_lab": "/injury",
    "news": "/news",
    "quote": "/cards",
    "debate": "/cards",
    "number_of_day": "/cards",
    "on_this_day": "/onthisday",
    "birthday": "/birthday",
    "this_or_that": "/thisorthat",
    "special_poster": "/cards",
}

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

_HHMM_RX = re.compile(r"^(\d{1,2}):(\d{2})$")
_WEEKLY_RX = re.compile(r"^(MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2}):(\d{2})$", re.I)
_REL_BEFORE_RX = re.compile(r"^T-(\d+)m$", re.I)
_REL_AFTER_FT_RX = re.compile(r"^FT\+(\d+)m$", re.I)

_NON_FIXTURE_REFS = frozenset(
    {"", "manual", "daily", "weekly", "monthly", "cli_manual", "smoke_test", "smoke_dry_run", "event"}
)


class RoutineDeferred(RuntimeError):
    """وقتی اسلات پس‌ازبازی به دلیل تمام‌نشدن رسمی بازی به تیک بعدی موکول می‌شود (بدون ثبت شکست)."""


def now_tehran() -> datetime:
    return datetime.now(_TEHRAN_TZ)


def _active_db_path(db_path: Path | None = None) -> Path:
    if db_path is not None:
        return Path(db_path)
    env_p = str(os.environ.get("DATABASE_PATH") or "").strip()
    if env_p:
        return Path(env_p)
    return ROOT / "data" / "dev.sqlite"


def _connect(db_path: Path | None = None) -> sqlite3.Connection:
    p = _active_db_path(db_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(p), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout = 10000")
    st = p.stat() if p.exists() else None
    key = (str(p.resolve()), st.st_dev, st.st_ino, st.st_ctime_ns) if st else (str(p.resolve()), 0, 0, 0)
    if key not in _INITIALIZED_DBS:
        try:
            conn.execute("PRAGMA journal_mode = WAL")
            conn.execute("PRAGMA synchronous = NORMAL")
        except sqlite3.DatabaseError:
            pass
        conn.executescript(_SCHEMA_SQL)
        st2 = p.stat() if p.exists() else None
        if st2:
            _INITIALIZED_DBS.add((str(p.resolve()), st2.st_dev, st2.st_ino, st2.st_ctime_ns))
    return conn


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


def _mget(match: Any, key: str, default: Any = None) -> Any:
    if isinstance(match, dict):
        return match.get(key, default)
    return getattr(match, key, default)


def _parse_kickoff_tehran(match: Any, *, ref_dt: datetime | None = None) -> datetime | None:
    for key in ("kickoff_utc", "utc_date", "start_time", "kickoff_tehran"):
        val = _mget(match, key)
        if not val:
            continue
        if isinstance(val, datetime):
            dt = val
        else:
            s = str(val).strip().replace("Z", "+00:00")
            m_hm = _HHMM_RX.match(s)
            if m_hm and key == "kickoff_tehran":
                base = ref_dt or now_tehran()
                return base.replace(hour=int(m_hm.group(1)), minute=int(m_hm.group(2)), second=0, microsecond=0)
            try:
                dt = datetime.fromisoformat(s)
            except ValueError:
                continue
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(_TEHRAN_TZ)
    return None


def _repeat_matches_day(repeat_rule: str, dt: datetime, *, has_matches: bool) -> bool:
    rule = (repeat_rule or "daily").strip().lower()
    if rule == "daily":
        return True
    if rule in ("matchday", "matchday_featured"):
        return has_matches
    if rule == "every_2_days":
        return (dt.toordinal() % 2) == 0
    if rule == "every_3_days":
        return (dt.toordinal() % 3) == 0
    if rule.startswith("weekly:"):
        days = {d.strip().upper() for d in rule.split(":", 1)[1].split(",") if d.strip()}
        wd = dt.weekday()
        return any(_WEEKDAY_MAP.get(d) == wd for d in days)
    if rule == "monthly":
        return True
    log.warning("unknown repeat_rule=%r ignored (fail-closed)", repeat_rule)
    return False


def _sort_matches_by_priority(matches: list[Any], ref_dt: datetime) -> list[Any]:
    def _key(m: Any) -> tuple[int, datetime, str]:
        comp = str(_mget(m, "competition") or "").strip().upper()
        prio = _COMPETITION_PRIORITY.get(comp, 50)
        ko = _parse_kickoff_tehran(m, ref_dt=ref_dt) or ref_dt
        mid = str(_mget(m, "fixture_id") or _mget(m, "id") or "")
        return (prio, ko, mid)

    return sorted(matches, key=_key)


def _resolve_target_times_for_routine(
    routine: dict[str, Any],
    now_dt: datetime,
    matches: list[Any],
) -> list[tuple[datetime, str, str]]:
    """خروجی: لیست (زمان اجرای تهران، target_ref، برچسب هدف)."""
    spec = (routine.get("schedule_spec") or "").strip()
    if not spec or spec.upper().startswith("EVENT:"):
        return []

    has_matches = len(matches) > 0
    repeat_rule = str(routine.get("repeat_rule") or "daily").strip()

    m_hhmm = _HHMM_RX.match(spec)
    if m_hhmm:
        if not _repeat_matches_day(repeat_rule, now_dt, has_matches=has_matches):
            return []
        hh, mm = int(m_hhmm.group(1)), int(m_hhmm.group(2))
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            t = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            return [(t, "daily", "برنامه ثابت روز")]
        return []

    m_wk = _WEEKLY_RX.match(spec)
    if m_wk:
        hh, mm = int(m_wk.group(2)), int(m_wk.group(3))
        if not (0 <= hh <= 23 and 0 <= mm <= 59):
            return []
        # پشتیبانی کامل از روتین‌های هفتگی چندروزه مانند `TUE 16:00` + `weekly:tue,wed,thu`
        if repeat_rule.lower().startswith("weekly:"):
            day_ok = _repeat_matches_day(repeat_rule, now_dt, has_matches=has_matches)
        else:
            day_ok = now_dt.weekday() == _WEEKDAY_MAP[m_wk.group(1).upper()]
        if day_ok:
            t = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            return [(t, "weekly", "برنامه هفتگی")]
        return []

    # تریگرهای نسبی نسبت به ساعت شروع بازی‌های امروز (و بازی‌های دیشب که FT آن‌ها بعد از نیمه‌شب است)
    out: list[tuple[datetime, str, str]] = []
    m_before = _REL_BEFORE_RX.match(spec)
    m_after = _REL_AFTER_FT_RX.match(spec)
    is_ht = spec.upper() == "HT"
    is_ko = spec.upper() == "KO"

    if not (m_before or m_after or is_ht or is_ko):
        return []

    from src.xgpedia.core.match_tier import select_matches_by_tier

    max_matches = 2 if "featured" in repeat_rule.lower() else 4
    ordered = select_matches_by_tier(
        matches,
        max_matches=max_matches,
        drop_tier3_when_busy=True,
        kickoff_key_fn=lambda m: (_parse_kickoff_tehran(m, ref_dt=now_dt) or now_dt).isoformat(),
    )
    from src.xgpedia.core.event_triggers import normalize_match_status

    for match in ordered:
        norm_st = normalize_match_status(_mget(match, "status"))
        if norm_st in ("POSTPONED", "CANCELLED"):
            continue
        ko = _parse_kickoff_tehran(match, ref_dt=now_dt)
        if ko is None:
            continue
        mid = str(_mget(match, "fixture_id") or _mget(match, "id") or f"m_{ko.strftime('%H%M')}")
        home = str(_mget(match, "home_fa") or _mget(match, "home_team") or _mget(match, "home_en") or _mget(match, "home") or "میزبان")
        away = str(_mget(match, "away_fa") or _mget(match, "away_team") or _mget(match, "away_en") or _mget(match, "away") or "میهمان")
        lbl = f"{home} - {away}"
        if m_before:
            t = ko - timedelta(minutes=int(m_before.group(1)))
        elif is_ko:
            t = ko
        elif is_ht:
            # اگر وضعیت زنده API صریحاً HT باشد همان لحظه تریگر می‌شود؛ در غیر این صورت fallback زمانی KO+48m
            t = now_dt if norm_st == "HT" else (ko + timedelta(minutes=48))
        else:
            assert m_after is not None
            t = ko + timedelta(minutes=110 + int(m_after.group(1)))
        out.append((t, mid, lbl))
    return out


def _load_plan_matches(now_dt: datetime, *, db_path: Path | None = None) -> list[dict[str, Any]]:
    """کوئری سبک بازی‌های امروز و بازی‌های دیشب (شامل شروع‌شده و پایان‌یافته برای اسلات‌های HT/FT)."""
    p = _active_db_path(db_path)
    if p.exists():
        try:
            now_utc = now_dt.astimezone(timezone.utc)
            win_start = (now_utc - timedelta(hours=8)).strftime("%Y-%m-%dT%H:%M:%S")
            win_end = (now_utc + timedelta(hours=30)).strftime("%Y-%m-%dT%H:%M:%S")
            conn = sqlite3.connect(str(p), timeout=10.0)
            conn.row_factory = sqlite3.Row
            try:
                has_tbl = conn.execute(
                    "SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixtures'"
                ).fetchone()
                if has_tbl:
                    rows = conn.execute(
                        """
                        SELECT fixture_id, competition, kickoff_utc, home_team, away_team, status
                        FROM fixtures
                        WHERE kickoff_utc >= ? AND kickoff_utc <= ?
                        ORDER BY kickoff_utc ASC, fixture_id ASC
                        """,
                        (win_start, win_end),
                    ).fetchall()
                    if rows:
                        from src.xgpedia.config import team_name_fa

                        today_d = now_dt.date()
                        yest_d = today_d - timedelta(days=1)
                        out: list[dict[str, Any]] = []
                        for r in rows:
                            ko = _parse_kickoff_tehran({"kickoff_utc": r["kickoff_utc"]}, ref_dt=now_dt)
                            if ko is None:
                                continue
                            # بازی‌های امروز + بازی‌های دیشب که نیمه/پایان‌شان می‌تواند وارد امروز شود
                            if ko.date() == today_d or (ko.date() == yest_d and ko.hour >= 20):
                                out.append(
                                    {
                                        "fixture_id": str(r["fixture_id"]),
                                        "competition": str(r["competition"] or ""),
                                        "kickoff_utc": str(r["kickoff_utc"]),
                                        "kickoff_tehran": ko.strftime("%H:%M"),
                                        "home_team": str(r["home_team"]),
                                        "away_team": str(r["away_team"]),
                                        "home_fa": team_name_fa(str(r["home_team"])),
                                        "away_fa": team_name_fa(str(r["away_team"])),
                                        "status": str(r["status"] or ""),
                                    }
                                )
                        return out
            finally:
                conn.close()
        except Exception as exc:
            log.warning("lightweight fixture load failed, falling back to today_workflow: %s", redact_secrets(str(exc)))

    try:
        from src.xgpedia import today_workflow as tw

        matches = tw.list_today_matches(now_utc=now_dt.astimezone(timezone.utc), include_started=True) or []
        return list(matches)
    except Exception as exc:
        log.warning("failed to load today matches for routine plan: %s", redact_secrets(str(exc)))
        return []


def _safe_load_today_matches() -> list[dict[str, Any]]:
    return _load_plan_matches(now_tehran())


def _default_grace_minutes() -> int:
    raw = (os.getenv("XGPEDIA_MAX_SCHEDULE_LATENESS_MIN") or "").strip()
    if raw:
        try:
            return max(5, int(raw))
        except ValueError:
            pass
    return 30


def build_today_execution_plan(
    *,
    now_dt: datetime | None = None,
    matches: list[Any] | None = None,
    grace_minutes: int | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """ساخت جدول زمانی زندهٔ امروز به ترتیب ساعت تهران با وضعیت دقیق هر روتین."""
    now_dt = now_dt or now_tehran()
    base_grace = _default_grace_minutes() if grace_minutes is None else int(grace_minutes)
    t_date = now_dt.strftime("%Y-%m-%d")
    y_date = (now_dt - timedelta(days=1)).strftime("%Y-%m-%d")
    match_list = _load_plan_matches(now_dt, db_path=db_path) if matches is None else matches
    fired_map = {**list_today_runs(y_date, db_path=db_path), **list_today_runs(t_date, db_path=db_path)}
    active_routines = rm.resolve_active_routines(include_events=False, db_path=db_path)

    plan: list[dict[str, Any]] = []
    for r in active_routines:
        spec = str(r.get("schedule_spec") or "").strip()
        is_ft_slot = bool(_REL_AFTER_FT_RX.match(spec))
        slot_grace = max(base_grace, 45) if is_ft_slot else base_grace
        slots = _resolve_target_times_for_routine(r, now_dt, match_list)
        for target_dt, target_ref, target_lbl in slots:
            delta_min = (now_dt - target_dt).total_seconds() / 60.0
            # اسلات‌های متعلق به روز قبل که دیگر در پنجرهٔ اجرا نیستند وارد برنامه امروز نشوند
            if target_dt.date() != now_dt.date() and not (0.0 <= delta_min <= float(slot_grace)):
                continue
            slot_date = target_dt.strftime("%Y-%m-%d")
            run_key = f"{slot_date}:{r['id']}:{target_ref}"
            run_row = fired_map.get(run_key)
            if run_row is not None:
                st_raw = str(run_row.get("status") or "").lower()
                if st_raw == "fail":
                    state = "failed"
                elif st_raw == "running":
                    state = "running"
                else:
                    state = "done"
            elif 0.0 <= delta_min <= float(slot_grace):
                state = "due"
            elif delta_min < 0.0:
                state = "upcoming"
            else:
                state = "passed"
            plan.append(
                {
                    "run_key": run_key,
                    "routine_id": r["id"],
                    "title_fa": r["title_fa"],
                    "card_type": r["card_type"],
                    "fmt": r["fmt"],
                    "tone": r["tone"],
                    "auto_publish": r["auto_publish"],
                    "schedule_spec": r["schedule_spec"],
                    "target_time": target_dt.strftime("%H:%M"),
                    "target_dt": target_dt,
                    "target_ref": target_ref,
                    "target_label": target_lbl,
                    "state": state,
                }
            )
    plan.sort(key=lambda x: (x["target_dt"], x["routine_id"]))
    return plan


def evaluate_due_routines(
    *,
    now_dt: datetime | None = None,
    matches: list[Any] | None = None,
    grace_minutes: int | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """برگرداندن فقط روتین‌هایی که دقیقاً الان نوبت اجرایشان است و هنوز اجرا یا شکست نخورده‌اند."""
    plan = build_today_execution_plan(
        now_dt=now_dt,
        matches=matches,
        grace_minutes=grace_minutes,
        db_path=db_path,
    )
    return [item for item in plan if item["state"] == "due"]


def execute_routine_slot(
    routine_id: str,
    *,
    target_ref: str = "manual",
    target_label: str = "اجرای دستی",
    run_key: str | None = None,
    dry_run: bool = False,
    record_run: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """آماده‌سازی متادیتای اسلات و پیام راهنما (تولید PNG/انتشار واقعی در `generate_routine_post_async` انجام می‌شود)."""
    r = rm.get_routine(routine_id, db_path=db_path)
    if not r:
        raise KeyError(f"روتین پیدا نشد: {routine_id}")

    now_dt = now_tehran()
    t_date = now_dt.strftime("%Y-%m-%d")
    rk = run_key or f"{t_date}:{routine_id}:{target_ref}"
    card_type = r["card_type"]
    cmd_hint = _CARD_TO_COMMAND.get(card_type, "/cards")

    detail = f"آمادهٔ ساخت کارت {card_type} ({r['fmt']} · {r['tone']})"
    status = "ok"

    if not dry_run:
        try:
            if routine_id == "d_morning_sync":
                from src.xgpedia import today_workflow as tw

                rep = tw.sync_today_matches(force=False)
                detail = f"سینک صبحگاهی انجام شد ({len(rep.matches)} بازی برای {rep.tehran_date})."
            elif card_type == "on_this_day":
                from src.xgpedia.providers.on_this_day_free import list_on_this_day_events

                ev = list_on_this_day_events(include_live=False)
                items = (ev or {}).get("today") or (ev or {}).get("archive") or (ev or {}).get("events") or []
                detail = f"{len(items)} رویداد تاریخی آماده است — با {cmd_hint} کارت را بسازید."
            else:
                detail = f"نوبت {r['title_fa']} ({target_label}) رسید — دستور سریع: {cmd_hint}"
        except Exception as exc:
            status = "warn"
            detail = f"پیش‌آماده‌سازی با هشدار مواجه شد ({type(exc).__name__}): برای اجرا {cmd_hint} را بزنید."

    if record_run:
        rk_date = _date_from_run_key(rk, t_date)
        record_routine_run(
            rk,
            routine_id,
            rk_date,
            target_ref=target_ref,
            status=status,
            summary_fa=detail,
            db_path=db_path,
        )

    ap_badge = "🤖 انتشار خودکار" if r["auto_publish"] else "👤 منتظر تأیید شما"
    msg_html = (
        f"🔔 <b>اجرای روتین خودکار: {html.escape(str(r['title_fa']))}</b>\n"
        f"• <b>کارت:</b> <code>{html.escape(str(card_type))}</code> | "
        f"<b>فرمت:</b> <code>{html.escape(str(r['fmt']))}</code> | "
        f"<b>لحن:</b> <code>{html.escape(str(r['tone']))}</code>\n"
        f"• <b>زمان/هدف:</b> <code>{html.escape(str(r['schedule_spec']))}</code> ({html.escape(str(target_label))})\n"
        f"• <b>وضعیت:</b> {ap_badge}\n"
        f"• <b>گزارش:</b> {html.escape(str(detail))}\n"
        f"• <b>ورود سریع به استودیو:</b> {html.escape(str(cmd_hint))}"
    )
    return {
        "run_key": rk,
        "routine_id": routine_id,
        "card_type": card_type,
        "status": status,
        "summary_fa": detail,
        "command_hint": cmd_hint,
        "message_html": msg_html,
    }


def run_due_routine_tick(
    *,
    now_dt: datetime | None = None,
    matches: list[Any] | None = None,
    dry_run: bool = False,
    record_run: bool = True,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """یک تیک متادیتایی موتور زمان‌بند (برای ساخت و انتشار واقعی PNG از `generate_routine_post_async` در ربات استفاده می‌شود)."""
    if not is_engine_enabled(db_path=db_path):
        return []
    due = evaluate_due_routines(now_dt=now_dt, matches=matches, db_path=db_path)
    results: list[dict[str, Any]] = []
    for item in due:
        res = execute_routine_slot(
            item["routine_id"],
            target_ref=item["target_ref"],
            target_label=item["target_label"],
            run_key=item["run_key"],
            dry_run=dry_run,
            record_run=record_run,
            db_path=db_path,
        )
        results.append(res)
    return results


def format_today_plan_text(
    *,
    now_dt: datetime | None = None,
    matches: list[Any] | None = None,
    db_path: Path | None = None,
) -> str:
    now_dt = now_dt or now_tehran()
    eng = "🟢 روشن" if is_engine_enabled(db_path=db_path) else "🔴 خاموش"
    plan = build_today_execution_plan(now_dt=now_dt, matches=matches, db_path=db_path)
    icons = {"done": "✅", "failed": "❌", "running": "⚙️", "due": "🔥", "upcoming": "⏳", "passed": "⏭"}
    lines = [
        f"📋 <b>برنامه اجرای امروز ({now_dt.strftime('%Y-%m-%d')} · ساعت {now_dt.strftime('%H:%M')} تهران)</b>",
        f"⚙️ موتور خودکار: <b>{eng}</b> | تعداد اسلات امروز: <b>{len(plan)}</b>",
        "",
    ]
    if not plan:
        lines.append("امروز هیچ اسلات زمان‌بندی‌شده‌ای منطبق با حالت فعلی تقویم وجود ندارد.")
    else:
        for it in plan:
            ic = icons.get(it["state"], "•")
            lines.append(
                f"{ic} <code>{html.escape(str(it['target_time']))}</code> — "
                f"<b>{html.escape(str(it['title_fa']))}</b> "
                f"(<code>{html.escape(str(it['card_type']))}</code> · {html.escape(str(it['target_label']))})"
            )
    return "\n".join(lines)


_LEAGUE_ALIAS_MAP: dict[str, str] = {
    "EPL": "PL",
    "ENG.1": "PL",
    "PREMIER LEAGUE": "PL",
    "LL": "PD",
    "LALIGA": "PD",
    "ESP.1": "PD",
    "SERIE A": "SA",
    "ITA.1": "SA",
    "BL": "BL1",
    "BUNDESLIGA": "BL1",
    "GER.1": "BL1",
    "L1": "FL1",
    "LIGUE 1": "FL1",
    "FRA.1": "FL1",
    "UCL": "CL",
    "UEFA.CHAMPIONS": "CL",
    "UEL": "EL",
    "UEFA.EUROPA": "EL",
    "IRN.1": "PGPL",
    "IRAN": "PGPL",
    "PERSIAN GULF PRO LEAGUE": "PGPL",
}


def _normalize_league_code(code: Any) -> str:
    raw = str(code or "").strip().upper()
    if not raw:
        return ""
    return _LEAGUE_ALIAS_MAP.get(raw, raw)


def _item_league_codes(item: dict[str, Any]) -> set[str]:
    found: set[str] = set()
    for k in ("fd_code", "competition", "league_code", "league", "leagueEn", "league_en", "espn_slug"):
        v = item.get(k)
        if v:
            found.add(_normalize_league_code(v))
    iid = str(item.get("id") or "").lower()
    for tok, code in (("epl", "PL"), ("laliga", "PD"), ("seriea", "SA"), ("bundesliga", "BL1"), ("ligue1", "FL1"), ("ucl", "CL"), ("uel", "EL"), ("pgpl", "PGPL")):
        if tok in iid:
            found.add(code)
    return {c for c in found if c}


def _filter_items_by_leagues(items: list[dict[str, Any]], leagues: list[str] | None) -> list[dict[str, Any]]:
    """محدود کردن آیتم‌ها به لیگ‌های مجاز روتین (در صورت نبود تطابق، fallback امن به لیست کامل)."""
    if not items or not leagues:
        return items
    allowed = {_normalize_league_code(lg) for lg in leagues if str(lg).strip()}
    if not allowed or "ALL" in allowed:
        return items
    matched = [it for it in items if (_item_league_codes(it) & allowed)]
    return matched if matched else items


def _call_gen_with_optional_tone(gen_fn: Any, item: dict[str, Any], *, fmt: str, tone: str, progress_cb: Any) -> Any:
    """فراخوانی سازندهٔ پست با پاس‌دادن خودکار `tone` در صورت پشتیبانی امضای تابع + ثبت در `item['tone']`."""
    item_copy = dict(item)
    if tone:
        item_copy.setdefault("tone", tone)
        item_copy["_routine_tone"] = tone
    kwargs: dict[str, Any] = {"fmt": fmt, "progress_cb": progress_cb}
    try:
        params = inspect.signature(gen_fn).parameters
        if "tone" in params:
            kwargs["tone"] = tone
    except (TypeError, ValueError):
        pass
    return gen_fn(item_copy, **kwargs)


_MATCH_BOUND_CARDS: frozenset[str] = frozenset(
    {"live_ticker", "shotmap_xg", "lineup_injuries", "players_rating", "h2h_teams", "h2h_players"}
)
_FEED_DEDUP_CARDS: frozenset[str] = frozenset(
    {"news", "quote", "debate", "number_of_day", "on_this_day", "birthday", "transfer_radar", "this_or_that", "value_radar", "injury_lab", "h2h_teams", "h2h_players"}
)


def _extract_candidate_items(data: Any) -> list[dict[str, Any]]:
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict)]
    if isinstance(data, dict):
        out: list[dict[str, Any]] = []
        for key in ("today", "live", "events", "items", "archive", "presets"):
            arr = data.get(key)
            if isinstance(arr, list):
                out.extend(x for x in arr if isinstance(x, dict))
        return out
    return []


def _pick_first_item(data: Any) -> dict[str, Any] | None:
    items = _extract_candidate_items(data)
    return items[0] if items else None


def _item_content_fingerprint(card_type: str, item: dict[str, Any]) -> str:
    """اثر انگشت پایدار محتوا برای جلوگیری از تکرار خبر/نقل‌قول/تولد/عدد روز در روتین‌ها."""
    parts = [str(card_type or "").lower()]
    for key in ("id", "slug", "url", "link", "fixture_id", "headline", "title", "quote", "speaker", "player", "name", "number", "question", "year"):
        val = item.get(key)
        if val not in (None, "", [], {}):
            parts.append(f"{key}={str(val).strip().lower()[:160]}")
    if len(parts) == 1:
        parts.append(str(sorted(item.items()))[:300])
    raw = "|".join(parts).encode("utf-8", errors="ignore")
    return hashlib.sha256(raw).hexdigest()[:32]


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


def _lookup_fixture_teams(fixture_id: str, db_path: Path | None = None) -> tuple[str, str] | None:
    p = _active_db_path(db_path)
    if not p.exists():
        return None
    try:
        conn = sqlite3.connect(str(p), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            has_tbl = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixtures'").fetchone()
            if not has_tbl:
                return None
            row = conn.execute("SELECT home_team, away_team FROM fixtures WHERE fixture_id = ?", (fixture_id,)).fetchone()
            if row is None:
                return None
            return (str(row["home_team"] or ""), str(row["away_team"] or ""))
        finally:
            conn.close()
    except Exception:
        return None


def _item_matches_fixture(item: dict[str, Any], target_ref: str, teams: tuple[str, str] | None) -> bool:
    # ۱) تطبیق مستقیم با fixture_id یا match_id
    for k in ("fixture_id", "match_id", "id"):
        v = str(item.get(k) or "").strip()
        if v and v == target_ref:
            return True
    # ۲) تطبیق canonical نام دو تیم در آیتم با بازی هدف در دیتابیس
    if teams:
        from src.xgpedia.config import canonical_team_name

        th, ta = canonical_team_name(teams[0]).lower(), canonical_team_name(teams[1]).lower()
        h_obj = item.get("home") if isinstance(item.get("home"), dict) else {}
        a_obj = item.get("away") if isinstance(item.get("away"), dict) else {}
        ih_raw = str(item.get("home_team") or item.get("home_en") or h_obj.get("name_en") or h_obj.get("name") or "")
        ia_raw = str(item.get("away_team") or item.get("away_en") or a_obj.get("name_en") or a_obj.get("name") or "")
        if ih_raw and ia_raw:
            ih, ia = canonical_team_name(ih_raw).lower(), canonical_team_name(ia_raw).lower()
            if {ih, ia} == {th, ta}:
                return True
    return False


def _pick_best_item(
    data: Any,
    *,
    card_type: str,
    target_ref: str = "",
    leagues: list[str] | None = None,
    item_index: int = 0,
    db_path: Path | None = None,
    skip_used: bool = True,
) -> tuple[dict[str, Any] | None, str]:
    """انتخاب هوشمند آیتم: فیلتر `leagues`، پشتیبانی از `item_index` (آیتم بعدی)، قفل `target_ref` و ضدتکرار `content_used`."""
    items = _filter_items_by_leagues(_extract_candidate_items(data), leagues)
    if not items:
        return None, ""

    # ۱) کارت‌های مسابقه‌محور با target_ref واقعی: ابتدا دامنه را به همان مسابقه محدود کن.
    # هرگز در نبود تطبیق به اولین آیتم فید سقوط نکن؛ این کار می‌تواند کارت بازی دیگری را
    # زیر اسلات مسابقهٔ هدف منتشر کند. انتخاب «آیتم بعدی» نیز نباید این قفل را دور بزند.
    strict_fixture_target = (
        card_type in _MATCH_BOUND_CARDS
        and bool(target_ref)
        and target_ref not in _NON_FIXTURE_REFS
    )
    if strict_fixture_target:
        teams = _lookup_fixture_teams(target_ref, db_path=db_path)
        matched_items = [it for it in items if _item_matches_fixture(it, target_ref, teams)]
        if not matched_items:
            return None, ""
        items = matched_items

    # ۲) در صورت درخواست صریح ادمین برای «آیتم بعدی» (پس از اعمال قفل مسابقه، اگر وجود دارد)
    if item_index > 0:
        chosen = items[item_index % len(items)]
        return chosen, _item_content_fingerprint(card_type, chosen)

    # ۳) کارت‌های فیدمحور -> رد کردن آیتم‌هایی که اخیراً منتشر/تولید شده‌اند (با یک کوئری واحد SQLite)
    if skip_used and card_type in _FEED_DEDUP_CARDS:
        used_hashes = _load_recent_used_hashes(within_days=30, db_path=db_path)
        for it in items:
            fp = _item_content_fingerprint(card_type, it)
            if fp not in used_hashes:
                return it, fp

    chosen = items[0]
    return chosen, _item_content_fingerprint(card_type, chosen)


def _check_fixture_finished_if_present(fixture_id: str, db_path: Path | None = None) -> bool | None:
    """اگر مسابقه در جدول `fixtures` موجود باشد، تمام‌شدن (`finished`) آن را چک می‌کند؛ در نبود رکورد `None` می‌دهد."""
    p = _active_db_path(db_path)
    if not p.exists():
        return None
    try:
        conn = sqlite3.connect(str(p), timeout=5.0)
        conn.row_factory = sqlite3.Row
        try:
            has_tbl = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixtures'"
            ).fetchone()
            if not has_tbl:
                return None
            row = conn.execute("SELECT status FROM fixtures WHERE fixture_id = ?", (fixture_id,)).fetchone()
            if row is None:
                return None
            return str(row["status"] or "").strip().lower() == "finished"
        finally:
            conn.close()
    except Exception:
        return None


async def _build_routine_post_inner(
    r: dict[str, Any],
    *,
    target_ref: str,
    item_index: int = 0,
    progress_cb: Any = None,
    db_path: Path | None = None,
) -> Any:
    import asyncio
    from src.xgpedia import today_workflow as tw

    card_type = str(r["card_type"])
    fmt = str(r.get("fmt") or "4:5")
    tone = str(r.get("tone") or "analytical").strip()
    leagues = [str(lg).strip() for lg in (r.get("leagues") or []) if str(lg).strip()]

    # ۰) نگهداری صبحگاهی در روتین d_morning_sync: سینک امروز + تشخیص خودکار تقویم + پاک‌سازی لاگ‌های قدیمی
    if str(r.get("id") or "") == "d_morning_sync" and target_ref not in ("smoke_test", "smoke_dry_run"):
        try:
            await asyncio.to_thread(tw.sync_today_matches, force=False)
        except Exception as sync_exc:
            log.warning("d_morning_sync sync_today_matches warning: %s", redact_secrets(str(sync_exc)))
        try:
            await asyncio.to_thread(rm.apply_auto_calendar_mode, respect_manual_override=True, db_path=db_path)
        except Exception as cal_exc:
            log.warning("d_morning_sync apply_auto_calendar_mode warning: %s", redact_secrets(str(cal_exc)))
        try:
            await asyncio.to_thread(prune_old_routine_runs, keep_days=90, db_path=db_path)
            await asyncio.to_thread(prune_old_content_used, keep_days=60, db_path=db_path)
        except Exception as pr_exc:
            log.warning("d_morning_sync prune warning: %s", redact_secrets(str(pr_exc)))

    # ۱) کارت‌های مسابقه‌ای پیش‌ازبازی و پس‌ازبازی
    if card_type in ("pre_match", "post_match"):
        is_post = card_type == "post_match"
        fid = target_ref if target_ref not in _NON_FIXTURE_REFS else ""
        if is_post and fid:
            fin = _check_fixture_finished_if_present(fid, db_path=db_path)
            if fin is False:
                raise RoutineDeferred(f"مسابقه {fid} هنوز در دیتابیس به وضعیت finished نرسیده است.")
        if not fid:
            if is_post:
                matches = []
                for hrs in (24.0, 168.0, 720.0):
                    matches = await asyncio.to_thread(tw.list_recent_finished_fixtures, hours=hrs)
                    if matches:
                        break
            else:
                matches = await asyncio.to_thread(tw.list_today_matches)
            if not matches:
                raise RuntimeError("مسابقهٔ آماده‌ای در دیتابیس یافت نشد؛ ابتدا «🔄 سینک سریع امروز» را بزنید.")
            fid = str(_mget(matches[0], "fixture_id") or _mget(matches[0], "id") or "")
        return await tw.generate_match_post_async(
            fid,
            post_type="post_match" if is_post else "preview",
            fmt=fmt,
            tone=tone,
            progress_cb=progress_cb,
        )
    is_smoke = target_ref in ("smoke_test", "smoke_dry_run")

    # ۲) پنج کارت استودیویی هسته (با ضدتکرار content_used)
    if card_type == "on_this_day":
        from src.xgpedia.providers.on_this_day_free import list_on_this_day_events

        item, fp = _pick_best_item(
            await asyncio.to_thread(list_on_this_day_events, include_live=True),
            card_type=card_type, target_ref=target_ref, item_index=item_index, db_path=db_path, skip_used=not is_smoke,
        )
        if not item:
            raise RuntimeError("رویداد تاریخی برای امروز یافت نشد.")
        res_it = await tw.generate_on_this_day_post_async(item, fmt=fmt, progress_cb=progress_cb)
        if not is_smoke and getattr(res_it, "ok", False):
            record_content_used(fp, card_type, label_fa=str(item.get("title") or ""), db_path=db_path)
        return res_it
    if card_type == "news":
        from src.xgpedia.providers.breaking_news_free import list_breaking_news_items

        item, fp = _pick_best_item(
            await asyncio.to_thread(list_breaking_news_items, include_live=True),
            card_type=card_type, target_ref=target_ref, item_index=item_index, db_path=db_path, skip_used=not is_smoke,
        )
        if not item:
            raise RuntimeError("خبر تازه‌ای در فید یافت نشد.")
        res_it = await tw.generate_news_post_async(item, fmt=fmt, progress_cb=progress_cb)
        if not is_smoke and getattr(res_it, "ok", False):
            record_content_used(fp, card_type, label_fa=str(item.get("title") or item.get("headline") or ""), db_path=db_path)
        return res_it
    if card_type == "birthday":
        from src.xgpedia.providers.birthday_free import list_birthday_items

        item, fp = _pick_best_item(
            await asyncio.to_thread(list_birthday_items, include_live=True),
            card_type=card_type, target_ref=target_ref, item_index=item_index, db_path=db_path, skip_used=not is_smoke,
        )
        if not item:
            raise RuntimeError("تولد شاخصی برای امروز یافت نشد.")
        res_it = await tw.generate_birthday_post_async(item, fmt=fmt, progress_cb=progress_cb)
        if not is_smoke and getattr(res_it, "ok", False):
            record_content_used(fp, card_type, label_fa=str(item.get("name") or item.get("player") or ""), db_path=db_path)
        return res_it
    if card_type == "transfer_radar":
        from src.xgpedia.providers.transfer_radar_free import list_transfer_items

        item, fp = _pick_best_item(
            await asyncio.to_thread(list_transfer_items, include_live=True),
            card_type=card_type, target_ref=target_ref, item_index=item_index, db_path=db_path, skip_used=not is_smoke,
        )
        if not item:
            raise RuntimeError("آیتم نقل‌وانتقالاتی یافت نشد.")
        res_it = await tw.generate_transfer_post_async(item, fmt=fmt, progress_cb=progress_cb)
        if not is_smoke and getattr(res_it, "ok", False):
            record_content_used(fp, card_type, label_fa=str(item.get("player") or item.get("title") or ""), db_path=db_path)
        return res_it
    if card_type == "this_or_that":
        from src.xgpedia.providers.this_or_that_free import list_this_or_that_suggestions

        item, fp = _pick_best_item(
            await asyncio.to_thread(list_this_or_that_suggestions),
            card_type=card_type, target_ref=target_ref, item_index=item_index, db_path=db_path, skip_used=not is_smoke,
        )
        if not item:
            raise RuntimeError("سوژهٔ این یا آن یافت نشد.")
        res_it = await tw.generate_this_or_that_post_async(item, fmt=fmt, progress_cb=progress_cb)
        if not is_smoke and getattr(res_it, "ok", False):
            record_content_used(fp, card_type, label_fa=str(item.get("question") or item.get("title") or ""), db_path=db_path)
        return res_it

    # ۲.۵) پوستر ویژهٔ اختصاصی: برای d_matchday_poster و w_euro_midweek_pack ابتدا از مهم‌ترین بازی Tier 1 امروز + پخش صداوسیما ساخته می‌شود
    if card_type == "special_poster":
        from src.xgpedia.core.match_tier import select_matches_by_tier
        from src.xgpedia.providers.special_poster_live import build_live_special_poster_item
        from src.xgpedia.render.card_kit.special_poster_card import load_special_poster_presets

        rid_l = str(r.get("id") or "").lower()
        want_mode = (
            "big_win" if "big_win" in rid_l or "record" in rid_l
            else ("matchday" if "euro" in rid_l or "matchday" in rid_l else "derby")
        )
        chosen: dict[str, Any] | None = None
        if rid_l in ("d_matchday_poster", "w_euro_midweek_pack") or want_mode == "matchday":
            live_matches = await asyncio.to_thread(_load_plan_matches, now_tehran(), db_path=db_path)
            if leagues and "ALL" not in {x.upper() for x in leagues}:
                allowed_lg = {_normalize_league_code(x) for x in leagues}
                filtered_m = [m for m in live_matches if _normalize_league_code(_mget(m, "competition")) in allowed_lg]
                if filtered_m:
                    live_matches = filtered_m
            top_m = select_matches_by_tier(live_matches, max_matches=1, drop_tier3_when_busy=False)
            if top_m:
                chosen = await asyncio.to_thread(
                    build_live_special_poster_item,
                    top_m[0],
                    mode=want_mode,
                    fetch_irib=not is_smoke,
                )
        if chosen is None:
            presets = load_special_poster_presets()
            if not presets:
                raise RuntimeError("پریست پوستر ویژه در config/special_poster_presets.json یافت نشد.")
            chosen = next((p for p in presets if str(p.get("mode") or "").lower() == want_mode), presets[0])
        return await _call_gen_with_optional_tone(
            tw.generate_special_poster_post_async, chosen, fmt=fmt, tone=tone, progress_cb=progress_cb
        )

    # ۳) ۱۸ کارت ماژولار
    from src.xgpedia.publishers.modular_cards_bot import _fetch_provider_data

    mod_kind = "player_profile" if card_type == "player_card" else card_type
    data = await asyncio.to_thread(_fetch_provider_data, mod_kind, include_live=True)
    item, fp = _pick_best_item(
        data,
        card_type=card_type,
        target_ref=target_ref,
        leagues=leagues,
        item_index=item_index,
        db_path=db_path,
        skip_used=not is_smoke,
    )
    if not item:
        raise RuntimeError(f"آیتم زنده یا پریست برای کارت {card_type} یافت نشد.")

    gen_map = {
        "players_rating": tw.generate_players_rating_post_async,
        "standings": tw.generate_standings_post_async,
        "injury_lab": tw.generate_injury_post_async,
        "player_profile": tw.generate_player_profile_post_async,
        "h2h_teams": tw.generate_h2h_teams_post_async,
        "player_fc27": tw.generate_player_fc27_post_async,
        "h2h_players": tw.generate_h2h_players_post_async,
        "top_scorers": tw.generate_top_scorers_post_async,
        "matchday_results": tw.generate_matchday_results_post_async,
        "quote": tw.generate_quote_post_async,
        "debate": tw.generate_debate_post_async,
        "number_of_day": tw.generate_number_of_day_post_async,
        "matchweek_wrapup": tw.generate_matchweek_wrapup_post_async,
        "shotmap_xg": tw.generate_shotmap_xg_post_async,
        "value_radar": tw.generate_value_radar_post_async,
        "lineup_injuries": tw.generate_lineup_injuries_post_async,
        "form_power": tw.generate_form_power_post_async,
        "live_ticker": tw.generate_live_ticker_post_async,
    }
    gen_fn = gen_map.get(mod_kind)
    if not gen_fn:
        raise RuntimeError(f"سازندهٔ خودکار برای کارت {card_type} ثبت نشده است.")
    res_mod = await _call_gen_with_optional_tone(gen_fn, item, fmt=fmt, tone=tone, progress_cb=progress_cb)
    if not is_smoke and card_type in _FEED_DEDUP_CARDS and getattr(res_mod, "ok", False):
        record_content_used(fp, card_type, label_fa=str(item.get("title") or item.get("quote") or ""), db_path=db_path)
    return res_mod


async def generate_routine_post_async(
    routine_id: str,
    *,
    target_ref: str = "manual",
    target_label: str = "اجرای خودکار",
    run_key: str | None = None,
    item_index: int = 0,
    progress_cb: Any = None,
    db_path: Path | None = None,
) -> tuple[dict[str, Any], Any]:
    """تولید واقعی کارت PNG + کپشن + ثبت پست در دیتابیس برای هر روتین (با جلوگیری از طوفان خطا)."""
    r = rm.get_routine(routine_id, db_path=db_path)
    if not r:
        raise KeyError(f"روتین پیدا نشد: {routine_id}")

    card_type = str(r["card_type"])
    now_dt = now_tehran()
    t_date = now_dt.strftime("%Y-%m-%d")
    rk = run_key or f"{t_date}:{routine_id}:{target_ref}"

    if progress_cb:
        await progress_cb(
            f"⏳ در حال دریافت دیتای زنده و ساخت کارت «{html.escape(str(r['title_fa']))}» ({html.escape(card_type)})..."
        )

    is_scheduled_claim = bool(run_key) and target_ref not in ("manual", "cli_manual", "smoke_test", "smoke_dry_run")
    if is_scheduled_claim:
        claimed = claim_routine_run(rk, routine_id, t_date, target_ref=target_ref, db_path=db_path)
        if not claimed:
            raise RoutineDeferred(f"اسلات {rk} قبلاً توسط چرخهٔ دیگری رزرو یا اجرا شده است.")

    try:
        res = await _build_routine_post_inner(
            r,
            target_ref=target_ref,
            item_index=item_index,
            progress_cb=progress_cb,
            db_path=db_path,
        )
    except RoutineDeferred:
        # به تعویق افتادن به دلیل تمام‌نشدن بازی: claim آزاد می‌شود تا در تیک بعدی دوباره چک شود
        if is_scheduled_claim:
            release_routine_claim(rk, db_path=db_path)
        raise
    except Exception as exc:
        # ثبت قطعی شکست برای جلوگیری از طوفان تلاش مجدد هر ۶۰ ثانیه
        rk_date = _date_from_run_key(rk, t_date)
        record_routine_run(
            rk,
            routine_id,
            rk_date,
            target_ref=target_ref,
            status="fail",
            summary_fa=f"خطا ({type(exc).__name__}): {redact_secrets(str(exc))}",
            db_path=db_path,
        )
        raise

    rk_date = _date_from_run_key(rk, t_date)
    record_routine_run(
        rk,
        routine_id,
        rk_date,
        target_ref=target_ref,
        status="ok" if getattr(res, "ok", False) else "fail",
        summary_fa=f"ساخت پست #{getattr(res, 'post_id', '-')} ({target_label})",
        db_path=db_path,
    )
    return r, res
