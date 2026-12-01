"""موتور اجرای زندهٔ روتین‌های خودکارسازی XGPedia (`v0.95.0`).

این ماژول روتین‌های ذخیره‌شده در `routine_manager` را در زمان واقعی (به وقت تهران) ارزیابی،
زمان‌بندی، یکتاسازی (بدون تکرار در همان روز/مسابقه) و اجرا می‌کند و نتیجه را با دکمه‌های
تأیید و اجرای سریع به ادمین در تلگرام ارسال می‌کند.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import os
from pathlib import Path
import re
import sqlite3
import threading
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.core import routine_manager as rm

_LOCK = threading.Lock()
_TEHRAN_TZ = timezone(timedelta(hours=3, minutes=30))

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
"""

_HHMM_RX = re.compile(r"^(\d{1,2}):(\d{2})$")
_WEEKLY_RX = re.compile(r"^(MON|TUE|WED|THU|FRI|SAT|SUN)\s+(\d{1,2}):(\d{2})$", re.I)
_REL_BEFORE_RX = re.compile(r"^T-(\d+)m$", re.I)
_REL_AFTER_FT_RX = re.compile(r"^FT\+(\d+)m$", re.I)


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
    conn = sqlite3.connect(str(p), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.executescript(_SCHEMA_SQL)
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


def has_run_fired(run_key: str, db_path: Path | None = None) -> bool:
    with _LOCK:
        conn = _connect(db_path)
        try:
            row = conn.execute("SELECT 1 FROM routine_runs WHERE run_key = ?", (run_key,)).fetchone()
        finally:
            conn.close()
    return row is not None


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
    with _LOCK:
        conn = _connect(db_path)
        try:
            conn.execute(
                """
                INSERT OR REPLACE INTO routine_runs
                    (run_key, routine_id, tehran_date, target_ref, status, summary_fa, fired_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (run_key, routine_id, tehran_date, target_ref, status, summary_fa[:400], fired_at),
            )
            conn.commit()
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
    if rule == "matchday":
        return has_matches
    if rule == "every_2_days":
        return (dt.toordinal() % 2) == 0
    if rule == "every_3_days":
        return (dt.toordinal() % 3) == 0
    if rule.startswith("weekly:"):
        days = {d.strip().upper() for d in rule.split(":", 1)[1].split(",") if d.strip()}
        wd = dt.weekday()
        return any(_WEEKDAY_MAP.get(d) == wd for d in days)
    return True


def _resolve_target_times_for_routine(
    routine: dict[str, Any],
    now_dt: datetime,
    matches: list[dict[str, Any]],
) -> list[tuple[datetime, str, str]]:
    """خروجی: لیست (زمان اجرای تهران، target_ref، برچسب هدف)."""
    spec = (routine.get("schedule_spec") or "").strip()
    if not spec or spec.upper().startswith("EVENT:"):
        return []

    has_matches = len(matches) > 0
    m_hhmm = _HHMM_RX.match(spec)
    if m_hhmm:
        if not _repeat_matches_day(routine.get("repeat_rule", "daily"), now_dt, has_matches=has_matches):
            return []
        hh, mm = int(m_hhmm.group(1)), int(m_hhmm.group(2))
        if 0 <= hh <= 23 and 0 <= mm <= 59:
            t = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            return [(t, "daily", "برنامه ثابت روز")]
        return []

    m_wk = _WEEKLY_RX.match(spec)
    if m_wk:
        wd = _WEEKDAY_MAP[m_wk.group(1).upper()]
        hh, mm = int(m_wk.group(2)), int(m_wk.group(3))
        if now_dt.weekday() == wd and 0 <= hh <= 23 and 0 <= mm <= 59:
            t = now_dt.replace(hour=hh, minute=mm, second=0, microsecond=0)
            return [(t, "weekly", "برنامه هفتگی")]
        return []

    # تریگرهای نسبی نسبت به ساعت شروع بازی‌های امروز
    out: list[tuple[datetime, str, str]] = []
    m_before = _REL_BEFORE_RX.match(spec)
    m_after = _REL_AFTER_FT_RX.match(spec)
    is_ht = spec.upper() == "HT"
    is_ko = spec.upper() == "KO"

    if not (m_before or m_after or is_ht or is_ko):
        return []

    max_matches = 2 if "featured" in (routine.get("repeat_rule") or "") else 4
    for match in matches[:max_matches]:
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
            t = ko + timedelta(minutes=48)
        else:
            assert m_after is not None
            t = ko + timedelta(minutes=110 + int(m_after.group(1)))
        out.append((t, mid, lbl))
    return out


def _safe_load_today_matches() -> list[dict[str, Any]]:
    try:
        from src.xgpedia import today_workflow as tw
        matches = tw.list_today_matches() or []
        return list(matches)
    except Exception:
        return []


def build_today_execution_plan(
    *,
    now_dt: datetime | None = None,
    matches: list[dict[str, Any]] | None = None,
    grace_minutes: int = 15,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """ساخت جدول زمانی زندهٔ امروز به ترتیب ساعت تهران با وضعیت دقیق هر روتین."""
    now_dt = now_dt or now_tehran()
    t_date = now_dt.strftime("%Y-%m-%d")
    match_list = _safe_load_today_matches() if matches is None else matches
    fired_map = list_today_runs(t_date, db_path=db_path)
    active_routines = rm.resolve_active_routines(include_events=False, db_path=db_path)

    plan: list[dict[str, Any]] = []
    for r in active_routines:
        slots = _resolve_target_times_for_routine(r, now_dt, match_list)
        for target_dt, target_ref, target_lbl in slots:
            run_key = f"{t_date}:{r['id']}:{target_ref}"
            delta_min = (now_dt - target_dt).total_seconds() / 60.0
            if run_key in fired_map:
                state = "done"
            elif 0.0 <= delta_min <= float(grace_minutes):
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
    matches: list[dict[str, Any]] | None = None,
    grace_minutes: int = 15,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """برگرداندن فقط روتین‌هایی که دقیقاً الان نوبت اجرایشان است و هنوز اجرا نشده‌اند."""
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
    db_path: Path | None = None,
) -> dict[str, Any]:
    """اجرای واقعی یک اسلات روتین (آماده‌سازی دیتا + ثبت در `routine_runs` + ساخت پیام عملیاتی برای تلگرام)."""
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

    record_routine_run(
        rk,
        routine_id,
        t_date,
        target_ref=target_ref,
        status=status,
        summary_fa=detail,
        db_path=db_path,
    )

    ap_badge = "🤖 انتشار خودکار" if r["auto_publish"] else "👤 منتظر تأیید شما"
    msg_html = (
        f"🔔 <b>اجرای روتین خودکار: {r['title_fa']}</b>\n"
        f"• <b>کارت:</b> <code>{card_type}</code> | <b>فرمت:</b> <code>{r['fmt']}</code> | <b>لحن:</b> <code>{r['tone']}</code>\n"
        f"• <b>زمان/هدف:</b> <code>{r['schedule_spec']}</code> ({target_label})\n"
        f"• <b>وضعیت:</b> {ap_badge}\n"
        f"• <b>گزارش:</b> {detail}\n"
        f"• <b>ورود سریع به استودیو:</b> {cmd_hint}"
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
    matches: list[dict[str, Any]] | None = None,
    dry_run: bool = False,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """یک تیک کامل موتور زمان‌بند: اگر موتور روشن است، همهٔ روتین‌های در نوبت الان را اجرا و ثبت می‌کند."""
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
            db_path=db_path,
        )
        results.append(res)
    return results


def format_today_plan_text(
    *,
    now_dt: datetime | None = None,
    matches: list[dict[str, Any]] | None = None,
    db_path: Path | None = None,
) -> str:
    now_dt = now_dt or now_tehran()
    eng = "🟢 روشن" if is_engine_enabled(db_path=db_path) else "🔴 خاموش"
    plan = build_today_execution_plan(now_dt=now_dt, matches=matches, db_path=db_path)
    icons = {"done": "✅", "due": "🔥", "upcoming": "⏳", "passed": "⏭"}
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
                f"{ic} <code>{it['target_time']}</code> — <b>{it['title_fa']}</b> "
                f"(<code>{it['card_type']}</code> · {it['target_label']})"
            )
    return "\n".join(lines)


def _pick_first_item(data: Any) -> dict[str, Any] | None:
    if isinstance(data, list):
        return data[0] if data else None
    if isinstance(data, dict):
        for key in ("today", "live", "events", "items", "archive", "presets"):
            arr = data.get(key)
            if isinstance(arr, list) and arr:
                return arr[0]
    return None


async def generate_routine_post_async(
    routine_id: str,
    *,
    target_ref: str = "manual",
    target_label: str = "اجرای خودکار",
    run_key: str | None = None,
    progress_cb: Any = None,
    db_path: Path | None = None,
) -> tuple[dict[str, Any], Any]:
    """تولید واقعی کارت PNG + کپشن + ثبت پست در دیتابیس برای هر روتین (آمادهٔ تأیید یا انتشار خودکار)."""
    import asyncio
    from src.xgpedia import today_workflow as tw

    r = rm.get_routine(routine_id, db_path=db_path)
    if not r:
        raise KeyError(f"روتین پیدا نشد: {routine_id}")

    card_type = str(r["card_type"])
    fmt = str(r.get("fmt") or "4:5")
    now_dt = now_tehran()
    t_date = now_dt.strftime("%Y-%m-%d")
    rk = run_key or f"{t_date}:{routine_id}:{target_ref}"

    if progress_cb:
        await progress_cb(f"⏳ در حال دریافت دیتای زنده و ساخت کارت «{r['title_fa']}» ({card_type})...")

    # ۱) کارت‌های مسابقه‌ای پیش‌ازبازی و پس‌ازبازی
    if card_type in ("pre_match", "post_match"):
        is_post = card_type == "post_match"
        fid = target_ref if target_ref not in ("", "manual", "daily", "weekly", "monthly", "cli_manual", "smoke_test", "smoke_dry_run", "event") else ""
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
        res = await tw.generate_match_post_async(
            fid,
            post_type="post_match" if is_post else "preview",
            fmt=fmt,
            progress_cb=progress_cb,
        )
    # ۲) پنج کارت استودیویی هسته
    elif card_type == "on_this_day":
        from src.xgpedia.providers.on_this_day_free import list_on_this_day_events
        item = _pick_first_item(await asyncio.to_thread(list_on_this_day_events, include_live=True))
        if not item:
            raise RuntimeError("رویداد تاریخی برای امروز یافت نشد.")
        res = await tw.generate_on_this_day_post_async(item, fmt=fmt, progress_cb=progress_cb)
    elif card_type == "news":
        from src.xgpedia.providers.breaking_news_free import list_breaking_news_items
        item = _pick_first_item(await asyncio.to_thread(list_breaking_news_items, include_live=True))
        if not item:
            raise RuntimeError("خبر تازه‌ای در فید یافت نشد.")
        res = await tw.generate_news_post_async(item, fmt=fmt, progress_cb=progress_cb)
    elif card_type == "birthday":
        from src.xgpedia.providers.birthday_free import list_birthday_items
        item = _pick_first_item(await asyncio.to_thread(list_birthday_items, include_live=True))
        if not item:
            raise RuntimeError("تولد شاخصی برای امروز یافت نشد.")
        res = await tw.generate_birthday_post_async(item, fmt=fmt, progress_cb=progress_cb)
    elif card_type == "transfer_radar":
        from src.xgpedia.providers.transfer_radar_free import list_transfer_items
        item = _pick_first_item(await asyncio.to_thread(list_transfer_items, include_live=True))
        if not item:
            raise RuntimeError("آیتم نقل‌وانتقالاتی یافت نشد.")
        res = await tw.generate_transfer_post_async(item, fmt=fmt, progress_cb=progress_cb)
    elif card_type == "this_or_that":
        from src.xgpedia.providers.this_or_that_free import list_this_or_that_suggestions
        item = _pick_first_item(await asyncio.to_thread(list_this_or_that_suggestions))
        if not item:
            raise RuntimeError("سوژهٔ این یا آن یافت نشد.")
        res = await tw.generate_this_or_that_post_async(item, fmt=fmt, progress_cb=progress_cb)
    else:
        # ۳) ۱۸ کارت ماژولار (+ special_poster که روی matchday_results/quote هدایت می‌شود)
        from src.xgpedia.publishers.modular_cards_bot import _fetch_provider_data

        mod_kind = "player_profile" if card_type == "player_card" else (
            "matchday_results" if card_type == "special_poster" else card_type
        )
        data = await asyncio.to_thread(_fetch_provider_data, mod_kind, include_live=True)
        item = _pick_first_item(data)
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
        res = await gen_fn(item, fmt=fmt, progress_cb=progress_cb)

    record_routine_run(
        rk,
        routine_id,
        t_date,
        target_ref=target_ref,
        status="ok" if getattr(res, "ok", False) else "fail",
        summary_fa=f"ساخت پست #{getattr(res, 'post_id', '-')} ({target_label})",
        db_path=db_path,
    )
    return r, res
