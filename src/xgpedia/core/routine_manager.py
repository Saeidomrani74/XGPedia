"""موتور مدیریت روتین‌های خودکارسازی XGPedia (`v0.94.0`).

این ماژول روتین‌های روزانه، هفتگی (۴ الگوی تقویمی)، ماهانه (عادی، وقفه ملی، نیم‌فصل) و
رویدادمحور را در SQLite (`automation_routines` و `routine_settings`) ذخیره و مدیریت می‌کند
تا ادمین هم از طریق خط فرمان (`run.py routines`) و هم مستقیم از داخل ربات تلگرام (`/routines`)
بتواند هر روتین را اضافه، حذف، فعال/غیرفعال یا ویرایش کند (ساعت، تکرار، فرمت، لحن، لیگ و انتشار خودکار).
"""
from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
import re
import sqlite3
import threading
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.core.sqlite_util import active_db_path as _active_db_path

_LOCK = threading.Lock()
_INITIALIZED_DBS: set[tuple[str, int, int, int]] = set()
_DEFAULT_CONFIG_PATH = ROOT / "config" / "automation_routines.json"
_TURBO_CONFIG_PATH = ROOT / "config" / "automation_routines_turbo.json"
VALID_PROFILES = ("standard", "turbo_busy")
PROFILE_LABELS_FA: dict[str, str] = {
    "standard": "استاندارد (عادی — ۳۲ روتین)",
    "turbo_busy": "فوق‌فشرده (ماراتن تست و بتا — ۵۰ روتین)",
}
_PROFILE_CONFIG_PATHS: dict[str, Path] = {
    "standard": _DEFAULT_CONFIG_PATH,
    "turbo_busy": _TURBO_CONFIG_PATH,
}

VALID_HORIZONS = ("daily", "weekly", "monthly", "event")
VALID_FORMATS = ("4:5", "9:16", "16:9")
VALID_TONES = ("analytical", "fan_light", "x_thread", "reels_script")
VALID_WEEK_PATTERNS = (
    "standard_1m",
    "congested_2m",
    "league_plus_cup",
    "league_plus_euro",
)
VALID_MONTH_MODES = ("normal", "fifa_break", "off_season")

HORIZON_LABELS_FA: dict[str, str] = {
    "daily": "☀️ روزانه (صبح تا آخر شب)",
    "weekly": "📆 هفتگی (۴ الگوی بازی‌ها)",
    "monthly": "🗓 ماهانه / وقفه ملی / نیم‌فصل",
    "event": "⚡ رویدادمحور (خبر، برد پرگل، مصدومیت)",
}

WEEK_PATTERN_LABELS_FA: dict[str, str] = {
    "standard_1m": "۱ بازی لیگ در هفته (عادی)",
    "congested_2m": "۲ بازی لیگ در هفته (فشرده)",
    "league_plus_cup": "لیگ + جام حذفی",
    "league_plus_euro": "لیگ + رقابت‌های اروپایی (UCL/UEL)",
}

MONTH_MODE_LABELS_FA: dict[str, str] = {
    "normal": "فصل عادی باشگاهی",
    "fifa_break": "وقفه بازی‌های ملی (FIFA Break)",
    "off_season": "تعطیلات نیم‌فصل / تابستان",
}

TONE_LABELS_FA: dict[str, str] = {
    "analytical": "تحلیلی-دیتامحور",
    "fan_light": "هواداری-تعاملی",
    "x_thread": "رشته‌توییت X",
    "reels_script": "اسکریپت ریلز/استوری",
}

_SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS automation_routines (
    id TEXT PRIMARY KEY,
    horizon TEXT NOT NULL,
    phase TEXT NOT NULL DEFAULT 'general',
    title_fa TEXT NOT NULL,
    card_type TEXT NOT NULL,
    sub_modules_json TEXT NOT NULL DEFAULT '[]',
    schedule_spec TEXT NOT NULL,
    repeat_rule TEXT NOT NULL DEFAULT 'daily',
    fmt TEXT NOT NULL DEFAULT '4:5',
    tone TEXT NOT NULL DEFAULT 'analytical',
    leagues_json TEXT NOT NULL DEFAULT '["ALL"]',
    calendar_modes_json TEXT NOT NULL DEFAULT '["normal"]',
    week_patterns_json TEXT NOT NULL DEFAULT '["ALL"]',
    auto_publish INTEGER NOT NULL DEFAULT 0,
    enabled INTEGER NOT NULL DEFAULT 1,
    priority INTEGER NOT NULL DEFAULT 50,
    notes_fa TEXT NOT NULL DEFAULT '',
    updated_at TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS routine_settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT ''
);
"""


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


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
            resolved = str(p.resolve())
            # یک ورودی برای هر فایل: در لینوکس ctime با هر نوشتن عوض می‌شود
            _INITIALIZED_DBS.difference_update({k for k in _INITIALIZED_DBS if k[0] == resolved})
            _INITIALIZED_DBS.add((resolved, st2.st_dev, st2.st_ino, st2.st_ctime_ns))
    return conn


def _load_default_catalog(profile: str = "standard") -> dict[str, Any]:
    prof = str(profile or "standard").strip().lower()
    if prof not in VALID_PROFILES:
        raise ValueError(f"پروفایل روتین نامعتبر است: {profile} (مجاز: {', '.join(VALID_PROFILES)})")
    return json.loads(_PROFILE_CONFIG_PATHS[prof].read_text(encoding="utf-8"))


def _row_to_dict(row: sqlite3.Row) -> dict[str, Any]:
    return {
        "id": str(row["id"]),
        "horizon": str(row["horizon"]),
        "phase": str(row["phase"]),
        "title_fa": str(row["title_fa"]),
        "card_type": str(row["card_type"]),
        "sub_modules": json.loads(row["sub_modules_json"] or "[]"),
        "schedule_spec": str(row["schedule_spec"]),
        "repeat_rule": str(row["repeat_rule"]),
        "fmt": str(row["fmt"]),
        "tone": str(row["tone"]),
        "leagues": json.loads(row["leagues_json"] or '["ALL"]'),
        "calendar_modes": json.loads(row["calendar_modes_json"] or '["normal"]'),
        "week_patterns": json.loads(row["week_patterns_json"] or '["ALL"]'),
        "auto_publish": bool(row["auto_publish"]),
        "enabled": bool(row["enabled"]),
        "priority": int(row["priority"]),
        "notes_fa": str(row["notes_fa"] or ""),
        "updated_at": str(row["updated_at"] or ""),
    }


def _slugify_id(title: str, card_type: str, existing: set[str]) -> str:
    base = re.sub(r"[^a-z0-9]+", "_", f"u_{card_type}".lower()).strip("_")[:18]
    if not base:
        base = "u_routine"
    idx = 1
    cand = f"{base}_{idx}"
    while cand in existing:
        idx += 1
        cand = f"{base}_{idx}"
    return cand


def seed_default_routines(db_path: Path | None = None, *, force: bool = False, profile: str | None = None) -> int:
    """بارگذاری روتین‌های پیش‌فرض از پروفایل انتخابی (`standard` یا `turbo_busy`) در دیتابیس."""
    prof = str(profile or "standard").strip().lower()
    if prof not in VALID_PROFILES:
        raise ValueError(f"پروفایل روتین نامعتبر است: {profile}")
    cat = _load_default_catalog(prof)
    now = _now_iso()
    with _LOCK:
        conn = _connect(db_path)
        try:
            cnt = conn.execute("SELECT COUNT(*) FROM automation_routines").fetchone()[0]
            if cnt > 0 and not force:
                return int(cnt)
            if force:
                conn.execute("DELETE FROM automation_routines")
            routines = cat.get("routines") or []
            for r in routines:
                conn.execute(
                    """
                    INSERT OR REPLACE INTO automation_routines (
                        id, horizon, phase, title_fa, card_type, sub_modules_json,
                        schedule_spec, repeat_rule, fmt, tone, leagues_json,
                        calendar_modes_json, week_patterns_json, auto_publish,
                        enabled, priority, notes_fa, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        str(r["id"]),
                        str(r["horizon"]),
                        str(r.get("phase") or "general"),
                        str(r["title_fa"]),
                        str(r["card_type"]),
                        json.dumps(r.get("sub_modules") or [], ensure_ascii=False),
                        str(r["schedule_spec"]),
                        str(r.get("repeat_rule") or "daily"),
                        str(r.get("fmt") or "4:5"),
                        str(r.get("tone") or "analytical"),
                        json.dumps(r.get("leagues") or ["ALL"], ensure_ascii=False),
                        json.dumps(r.get("calendar_modes") or ["normal"], ensure_ascii=False),
                        json.dumps(r.get("week_patterns") or ["ALL"], ensure_ascii=False),
                        1 if r.get("auto_publish") else 0,
                        1 if r.get("enabled", True) else 0,
                        int(r.get("priority") or 50),
                        str(r.get("notes_fa") or ""),
                        now,
                    ),
                )
            conn.execute(
                "INSERT OR IGNORE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                ("week_pattern", str(cat.get("default_week_pattern") or "standard_1m"), now),
            )
            conn.execute(
                "INSERT OR IGNORE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                ("month_mode", str(cat.get("default_month_mode") or "normal"), now),
            )
            if force or profile is not None:
                conn.execute(
                    "INSERT OR REPLACE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                    ("routine_profile", prof, now),
                )
            else:
                conn.execute(
                    "INSERT OR IGNORE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                    ("routine_profile", prof, now),
                )
            conn.commit()
            return len(routines)
        finally:
            conn.close()


def _ensure_seeded(db_path: Path | None = None) -> None:
    seed_default_routines(db_path=db_path, force=False)


def get_calendar_mode(db_path: Path | None = None) -> dict[str, str]:
    _ensure_seeded(db_path)
    with _LOCK:
        conn = _connect(db_path)
        try:
            rows = dict(conn.execute("SELECT key, value FROM routine_settings").fetchall())
        finally:
            conn.close()
    return {
        "week_pattern": rows.get("week_pattern", "standard_1m"),
        "month_mode": rows.get("month_mode", "normal"),
    }


def set_calendar_mode(
    *,
    week_pattern: str | None = None,
    month_mode: str | None = None,
    db_path: Path | None = None,
) -> dict[str, str]:
    _ensure_seeded(db_path)
    if week_pattern is not None and week_pattern not in VALID_WEEK_PATTERNS:
        raise ValueError(f"الگوی هفتگی نامعتبر است: {week_pattern}")
    if month_mode is not None and month_mode not in VALID_MONTH_MODES:
        raise ValueError(f"حالت ماهانه نامعتبر است: {month_mode}")
    now = _now_iso()
    with _LOCK:
        conn = _connect(db_path)
        try:
            if week_pattern is not None:
                conn.execute(
                    "INSERT OR REPLACE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                    ("week_pattern", week_pattern, now),
                )
            if month_mode is not None:
                conn.execute(
                    "INSERT OR REPLACE INTO routine_settings(key, value, updated_at) VALUES (?, ?, ?)",
                    ("month_mode", month_mode, now),
                )
            conn.commit()
        finally:
            conn.close()
    return get_calendar_mode(db_path)


def list_routines(
    *,
    horizon: str | None = None,
    enabled_only: bool = False,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    _ensure_seeded(db_path)
    sql = "SELECT * FROM automation_routines"
    clauses: list[str] = []
    params: list[Any] = []
    if horizon:
        clauses.append("horizon = ?")
        params.append(horizon)
    if enabled_only:
        clauses.append("enabled = 1")
    if clauses:
        sql += " WHERE " + " AND ".join(clauses)
    sql += " ORDER BY priority ASC, schedule_spec ASC, id ASC"
    with _LOCK:
        conn = _connect(db_path)
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()
    return [_row_to_dict(r) for r in rows]


def get_routine(routine_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    _ensure_seeded(db_path)
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute("SELECT * FROM automation_routines WHERE id = ?", (routine_id,)).fetchone()
        finally:
            conn.close()
    return _row_to_dict(row) if row else None


def add_routine(payload: dict[str, Any], db_path: Path | None = None) -> dict[str, Any]:
    _ensure_seeded(db_path)
    horizon = str(payload.get("horizon") or "daily").strip().lower()
    if horizon not in VALID_HORIZONS:
        raise ValueError(f"افق زمانی نامعتبر است: {horizon} (مجاز: {', '.join(VALID_HORIZONS)})")
    fmt = str(payload.get("fmt") or "4:5").strip()
    if fmt not in VALID_FORMATS:
        raise ValueError(f"فرمت تصویر نامعتبر است: {fmt} (مجاز: {', '.join(VALID_FORMATS)})")
    tone = str(payload.get("tone") or "analytical").strip()
    if tone not in VALID_TONES:
        raise ValueError(f"لحن نامعتبر است: {tone} (مجاز: {', '.join(VALID_TONES)})")
    title_fa = str(payload.get("title_fa") or "").strip()
    card_type = str(payload.get("card_type") or "").strip()
    schedule_spec = str(payload.get("schedule_spec") or "").strip()
    if not title_fa or not card_type or not schedule_spec:
        raise ValueError("عنوان، نوع کارت و زمان اجرا هر سه الزامی هستند.")
    now = _now_iso()
    with _LOCK:
        conn = _connect(db_path)
        try:
            existing = {r[0] for r in conn.execute("SELECT id FROM automation_routines").fetchall()}
            rid = str(payload.get("id") or "").strip()
            if not rid:
                rid = _slugify_id(title_fa, card_type, existing)
            elif rid in existing:
                raise ValueError(f"شناسه روتین تکراری است: {rid}")
            conn.execute(
                """
                INSERT INTO automation_routines (
                    id, horizon, phase, title_fa, card_type, sub_modules_json,
                    schedule_spec, repeat_rule, fmt, tone, leagues_json,
                    calendar_modes_json, week_patterns_json, auto_publish,
                    enabled, priority, notes_fa, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    rid,
                    horizon,
                    str(payload.get("phase") or "custom"),
                    title_fa,
                    card_type,
                    json.dumps(payload.get("sub_modules") or [], ensure_ascii=False),
                    schedule_spec,
                    str(payload.get("repeat_rule") or "daily").strip(),
                    fmt,
                    tone,
                    json.dumps(payload.get("leagues") or ["ALL"], ensure_ascii=False),
                    json.dumps(payload.get("calendar_modes") or ["normal", "fifa_break", "off_season"], ensure_ascii=False),
                    json.dumps(payload.get("week_patterns") or ["ALL"], ensure_ascii=False),
                    1 if payload.get("auto_publish") else 0,
                    1 if payload.get("enabled", True) else 0,
                    int(payload.get("priority") or 50),
                    str(payload.get("notes_fa") or ""),
                    now,
                ),
            )
            conn.commit()
        finally:
            conn.close()
    res = get_routine(rid, db_path=db_path)
    assert res is not None
    return res


def update_routine(routine_id: str, patch: dict[str, Any], db_path: Path | None = None) -> dict[str, Any]:
    cur = get_routine(routine_id, db_path=db_path)
    if not cur:
        raise KeyError(f"روتین پیدا نشد: {routine_id}")
    if "horizon" in patch and patch["horizon"] not in VALID_HORIZONS:
        raise ValueError(f"افق نامعتبر: {patch['horizon']}")
    if "fmt" in patch and patch["fmt"] not in VALID_FORMATS:
        raise ValueError(f"فرمت نامعتبر: {patch['fmt']}")
    if "tone" in patch and patch["tone"] not in VALID_TONES:
        raise ValueError(f"لحن نامعتبر: {patch['tone']}")

    col_map = {
        "horizon": "horizon",
        "phase": "phase",
        "title_fa": "title_fa",
        "card_type": "card_type",
        "schedule_spec": "schedule_spec",
        "repeat_rule": "repeat_rule",
        "fmt": "fmt",
        "tone": "tone",
        "priority": "priority",
        "notes_fa": "notes_fa",
    }
    json_map = {
        "sub_modules": "sub_modules_json",
        "leagues": "leagues_json",
        "calendar_modes": "calendar_modes_json",
        "week_patterns": "week_patterns_json",
    }
    sets: list[str] = []
    params: list[Any] = []
    for k, col in col_map.items():
        if k in patch and patch[k] is not None:
            sets.append(f"{col} = ?")
            params.append(patch[k])
    for k, col in json_map.items():
        if k in patch and patch[k] is not None:
            sets.append(f"{col} = ?")
            params.append(json.dumps(patch[k], ensure_ascii=False))
    if "auto_publish" in patch:
        sets.append("auto_publish = ?")
        params.append(1 if patch["auto_publish"] else 0)
    if "enabled" in patch:
        sets.append("enabled = ?")
        params.append(1 if patch["enabled"] else 0)
    if not sets:
        return cur
    sets.append("updated_at = ?")
    params.append(_now_iso())
    params.append(routine_id)
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(f"UPDATE automation_routines SET {', '.join(sets)} WHERE id = ?", params)
            conn.commit()
        finally:
            conn.close()
    res = get_routine(routine_id, db_path=db_path)
    assert res is not None
    return res


def toggle_routine(routine_id: str, *, enabled: bool | None = None, db_path: Path | None = None) -> dict[str, Any]:
    cur = get_routine(routine_id, db_path=db_path)
    if not cur:
        raise KeyError(f"روتین پیدا نشد: {routine_id}")
    new_state = (not cur["enabled"]) if enabled is None else bool(enabled)
    return update_routine(routine_id, {"enabled": new_state}, db_path=db_path)


def delete_routine(routine_id: str, db_path: Path | None = None) -> bool:
    _ensure_seeded(db_path)
    with _LOCK:
        conn = _connect(db_path)
        try:
            cur = conn.execute("DELETE FROM automation_routines WHERE id = ?", (routine_id,))
            conn.commit()
            return cur.rowcount > 0
        finally:
            conn.close()


def get_routine_profile(db_path: Path | None = None) -> str:
    """برگرداندن نام پروفایل فعال روتین‌ها (`standard` یا `turbo_busy`)."""
    _ensure_seeded(db_path)
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute("SELECT value FROM routine_settings WHERE key = 'routine_profile'").fetchone()
        finally:
            conn.close()
    prof = str(row["value"]).strip().lower() if row and row["value"] else "standard"
    return prof if prof in VALID_PROFILES else "standard"


def apply_routine_profile(profile: str, *, db_path: Path | None = None) -> dict[str, Any]:
    """تغییر پروفایل فعال روتین‌ها (`standard` ↔ `turbo_busy`) با حفظ تنظیمات تقویم، موتور و روتین‌های سفارشی کاربر."""
    prof = str(profile or "").strip().lower()
    if prof not in VALID_PROFILES:
        raise ValueError(f"پروفایل روتین نامعتبر است: {profile} (مجاز: {', '.join(VALID_PROFILES)})")
    custom_rows: list[dict[str, Any]] = []
    try:
        with _LOCK:
            conn = _connect(db_path)
            try:
                rows = conn.execute(
                    "SELECT * FROM automation_routines WHERE phase = 'custom' OR id LIKE 'u_%'"
                ).fetchall()
                custom_rows = [_row_to_dict(r) for r in rows]
            finally:
                conn.close()
    except Exception:
        custom_rows = []
    count = seed_default_routines(db_path=db_path, force=True, profile=prof)
    for cr in custom_rows:
        try:
            add_routine(cr, db_path=db_path)
        except ValueError:
            pass
    return {
        "profile": prof,
        "label_fa": PROFILE_LABELS_FA[prof],
        "count": count,
        "preserved_custom": len(custom_rows),
    }


def reset_routines(db_path: Path | None = None, *, profile: str | None = None) -> int:
    target_prof = profile if profile is not None else get_routine_profile(db_path=db_path)
    return seed_default_routines(db_path=db_path, force=True, profile=target_prof)


def resolve_active_routines(
    *,
    week_pattern: str | None = None,
    month_mode: str | None = None,
    include_events: bool = True,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """برگرداندن لیست دقیق روتین‌های فعال متناسب با الگوی هفته و حالت ماه فعلی."""
    mode = get_calendar_mode(db_path)
    wp = week_pattern or mode["week_pattern"]
    mm = month_mode or mode["month_mode"]
    active: list[dict[str, Any]] = []
    for r in list_routines(enabled_only=True, db_path=db_path):
        if not include_events and r["horizon"] == "event":
            continue
        c_modes = r["calendar_modes"]
        w_pats = r["week_patterns"]
        if mm not in c_modes and "ALL" not in c_modes:
            continue
        if "ALL" not in w_pats and wp not in w_pats:
            continue
        active.append(r)
    return active


def format_routines_summary(
    *,
    horizon: str | None = None,
    db_path: Path | None = None,
) -> str:
    mode = get_calendar_mode(db_path)
    all_r = list_routines(horizon=horizon, db_path=db_path)
    active_r = resolve_active_routines(db_path=db_path)
    enabled_cnt = sum(1 for r in all_r if r["enabled"])
    prof = get_routine_profile(db_path)
    lines = [
        "📅 برنامهٔ روتین‌های خودکارسازی XGPedia",
        f"- پروفایل فعال: {PROFILE_LABELS_FA.get(prof, prof)}",
        f"- الگوی هفته فعال: {WEEK_PATTERN_LABELS_FA.get(mode['week_pattern'], mode['week_pattern'])}",
        f"- حالت ماه فعال: {MONTH_MODE_LABELS_FA.get(mode['month_mode'], mode['month_mode'])}",
        f"- تعداد کل روتین‌ها: {len(all_r)} (فعال: {enabled_cnt} | منطبق با حالت فعلی تقویم: {len(active_r)})",
        "",
    ]
    for h in VALID_HORIZONS:
        if horizon and h != horizon:
            continue
        sub = [r for r in all_r if r["horizon"] == h]
        if not sub:
            continue
        lines.append(f"{HORIZON_LABELS_FA[h]} ({len(sub)} مورد):")
        for r in sub:
            st = "✅" if r["enabled"] else "⏸"
            ap = "🤖خودکار" if r["auto_publish"] else "👤تأیید"
            lines.append(
                f"  {st} [{r['schedule_spec']}] {r['title_fa']} "
                f"({r['card_type']} · {r['fmt']} · {r['repeat_rule']} · {ap})"
            )
        lines.append("")
    return "\n".join(lines).strip()


def set_calendar_mode_manual_override(enabled: bool, *, db_path: Path | None = None) -> bool:
    """ثبت یا لغو وضعیت override دستی تقویم توسط ادمین."""
    seed_default_routines(db_path=db_path, force=False)
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    val = "1" if enabled else "0"
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(
                "INSERT OR REPLACE INTO routine_settings(key, value, updated_at) VALUES ('calendar_mode_manual_override', ?, ?)",
                (val, now),
            )
            conn.commit()
        finally:
            conn.close()
    return bool(enabled)


def is_calendar_mode_manual_override(*, db_path: Path | None = None) -> bool:
    seed_default_routines(db_path=db_path, force=False)
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute(
                "SELECT value FROM routine_settings WHERE key = 'calendar_mode_manual_override'"
            ).fetchone()
        finally:
            conn.close()
    return bool(row and str(row["value"]).strip().lower() in {"1", "true", "on", "yes"})


def apply_auto_calendar_mode(
    *,
    now_dt: datetime | None = None,
    respect_manual_override: bool = True,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """تشخیص خودکار الگوی هفته/ماه از جدول `fixtures` و اعمال روی تنظیمات روتین‌ها (مگر در حالت override دستی)."""
    from src.xgpedia.core.match_tier import detect_calendar_mode_from_fixtures

    p = _active_db_path(db_path)
    detected = detect_calendar_mode_from_fixtures(now_dt=now_dt, db_path=p)
    if respect_manual_override and is_calendar_mode_manual_override(db_path=db_path):
        cur = get_calendar_mode(db_path=db_path)
        return {
            "applied": False,
            "skipped_manual_override": True,
            "current": cur,
            "detected": detected,
        }
    updated = set_calendar_mode(
        week_pattern=detected["week_pattern"],
        month_mode=detected["month_mode"],
        db_path=db_path,
    )
    return {
        "applied": True,
        "skipped_manual_override": False,
        "current": updated,
        "detected": detected,
    }
