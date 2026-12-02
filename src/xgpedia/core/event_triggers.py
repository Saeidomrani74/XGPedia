"""دیمن تریگرهای رویدادمحور (`EVENT:*`) و نرمال‌ساز وضعیت زندهٔ مسابقه (`v0.97.0` — فاز ۹ گام ۳).

این ماژول ۴ روتین رویدادمحور ثبت‌شده در `config/automation_routines.json` را به‌صورت زنده پایش می‌کند:
1. `EVENT:breaking_news` (`e_breaking_news` → کارت `news`)
2. `EVENT:big_win_or_record` (`e_big_win_record` → کارت `special_poster`)
3. `EVENT:major_injury` (`e_major_injury` → کارت `injury_lab`)
4. `EVENT:transfer_confirmed` (`e_transfer_here_we_go` → کارت `transfer_radar`)

با سقف ضداسپم روزانه، کول‌داون بین رویدادها و ضدتکرار `routine_content_used`.
همچنین وضعیت زندهٔ مسابقات (`1H`/`HT`/`2H`/`FT`/`ET`/`PEN`/`POSTPONED`/`CANCELLED`) را برای
دقیق‌سازی اسلات‌های `HT`/`FT` نرمال می‌کند.
"""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
import os
from pathlib import Path
from typing import Any

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr

log = logging.getLogger(__name__)

# نگاشت وضعیت خام APIهای مختلف (Football-Data / ESPN / FotMob) به وضعیت‌های استاندارد فوتبال
_STATUS_NORMALIZE_MAP: dict[str, str] = {
    "scheduled": "SCHEDULED",
    "timed": "SCHEDULED",
    "not_started": "SCHEDULED",
    "ns": "SCHEDULED",
    "in_play": "1H",
    "live": "1H",
    "1h": "1H",
    "first_half": "1H",
    "ht": "HT",
    "halftime": "HT",
    "half_time": "HT",
    "paused": "HT",
    "2h": "2H",
    "second_half": "2H",
    "ft": "FT",
    "finished": "FT",
    "full_time": "FT",
    "completed": "FT",
    "aet": "ET",
    "et": "ET",
    "extra_time": "ET",
    "pen": "PEN",
    "penalties": "PEN",
    "postponed": "POSTPONED",
    "pst": "POSTPONED",
    "suspended": "POSTPONED",
    "cancelled": "CANCELLED",
    "canceled": "CANCELLED",
    "abandoned": "CANCELLED",
    "awarded": "FT",
}

_BREAKING_KEYWORDS = (
    "official", "confirmed", "sacked", "fired", "appointed", "breaking", "acl", "ruled out",
    "رسمی", "فوری", "اخراج", "سرمربی", "پارگی", "رباط", "محروم", "قطعی",
)
_TRANSFER_CONFIRMED_KEYWORDS = (
    "here we go", "official", "confirmed", "signed", "done deal", "completed", "joins",
    "رسمی", "قطعی", "نهایی شد", "پیوست", "توافق نهایی", "امضا کرد",
)
_INJURY_SEVERE_KEYWORDS = (
    "out", "injured", "acl", "hamstring", "fracture", "surgery", "ruled out", "0%",
    "مصدوم", "غایب", "جراحی", "رباط", "دوری",
)


def normalize_match_status(raw_status: Any) -> str:
    """نرمال‌سازی وضعیت خام مسابقه به یکی از `SCHEDULED|1H|HT|2H|FT|ET|PEN|POSTPONED|CANCELLED|UNKNOWN`."""
    s = str(raw_status or "").strip().lower().replace("-", "_").replace(" ", "_")
    if not s:
        return "UNKNOWN"
    return _STATUS_NORMALIZE_MAP.get(s, "UNKNOWN")


def _env_int(name: str, default: int) -> int:
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return default
    try:
        return max(1, int(raw))
    except ValueError:
        return default


def _safe_float(val: Any) -> float | None:
    if val is None or isinstance(val, bool):
        return None
    if isinstance(val, (int, float)):
        return float(val)
    s = str(val).strip().rstrip("%").strip()
    if not s:
        return None
    try:
        return float(s)
    except ValueError:
        return None


def _is_preset_or_sample(item: dict[str, Any]) -> bool:
    """تشخیص آیتم‌های پریست/نمونه تا دیمن زندهٔ EVENT:* هرگز روی دادهٔ استاتیک تریگر نشود."""
    if item.get("is_sample") or item.get("is_preset") or item.get("preset"):
        return True
    iid = str(item.get("id") or "").strip().lower()
    if iid.startswith(("preset_", "sample_", "demo_", "mock_")):
        return True
    src = str(item.get("source") or item.get("origin") or "").strip().lower()
    if any(tok in src for tok in ("preset", "sample", "نمونه", "استودیو")):
        return True
    return False


def _extract_live_only_items(data: Any) -> list[dict[str, Any]]:
    """استخراج صرفاً آیتم‌های زنده از خروجی پرووایدرها (بدون presets و archive)."""
    if isinstance(data, list):
        return [x for x in data if isinstance(x, dict) and not _is_preset_or_sample(x)]
    if isinstance(data, dict):
        out: list[dict[str, Any]] = []
        for key in ("live", "today", "items", "events"):
            arr = data.get(key)
            if isinstance(arr, list):
                out.extend(x for x in arr if isinstance(x, dict) and not _is_preset_or_sample(x))
        return out
    return []


def _text_blob(item: dict[str, Any]) -> str:
    parts = [
        str(item.get(k) or "")
        for k in ("title", "headline", "summary", "subtitle", "status", "badge", "category", "note", "reason")
    ]
    return " ".join(parts).lower()


def detect_breaking_news_events(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """انتخاب خبرهای فوری واقعی از فید خبری."""
    out: list[dict[str, Any]] = []
    for it in items or []:
        if not isinstance(it, dict) or _is_preset_or_sample(it):
            continue
        blob = _text_blob(it)
        prio_v = _safe_float(it.get("priority"))
        urgent = bool(it.get("breaking") or it.get("urgent") or (prio_v is not None and prio_v >= 8))
        if urgent or any(kw in blob for kw in _BREAKING_KEYWORDS):
            out.append(it)
    return out


def detect_big_win_or_record_events(matches: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """تشخیص برد پرگل (اختلاف ≥ ۴ گل) یا بازی پرگل ویژه (مجموع ≥ ۶ گل) یا رکورد ثبت‌شده."""
    out: list[dict[str, Any]] = []
    for m in matches or []:
        if not isinstance(m, dict):
            continue
        st = normalize_match_status(m.get("status") or "FT")
        if st not in ("FT", "ET", "PEN"):
            continue
        hs = m.get("home_score") if m.get("home_score") is not None else m.get("home_goals")
        as_ = m.get("away_score") if m.get("away_score") is not None else m.get("away_goals")
        if hs is None or as_ is None:
            continue
        try:
            hi, ai = int(hs), int(as_)
        except (TypeError, ValueError):
            continue
        diff = abs(hi - ai)
        tot = hi + ai
        is_rec = bool(m.get("is_record") or m.get("record_note"))
        if diff >= 4 or tot >= 6 or is_rec:
            out.append(m)
    return out


def detect_major_injury_events(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """تشخیص مصدومیت کلیدی جدید برای بازیکنان مهم."""
    out: list[dict[str, Any]] = []
    for it in items or []:
        if not isinstance(it, dict) or _is_preset_or_sample(it):
            continue
        blob = _text_blob(it)
        chance_v = _safe_float(it.get("chance_of_playing"))
        severe_chance = (chance_v is not None and chance_v <= 25)
        if severe_chance or bool(it.get("is_major")) or any(kw in blob for kw in _INJURY_SEVERE_KEYWORDS):
            out.append(it)
    return out


def detect_transfer_confirmed_events(items: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """تشخیص انتقال رسمی یا توافق قطعی (Here We Go / Official)."""
    out: list[dict[str, Any]] = []
    for it in items or []:
        if not isinstance(it, dict) or _is_preset_or_sample(it):
            continue
        blob = _text_blob(it)
        prob_v = _safe_float(it.get("probability") if it.get("probability") is not None else it.get("confidence"))
        high_prob = (prob_v is not None and prob_v >= 90)
        if high_prob or bool(it.get("confirmed")) or any(kw in blob for kw in _TRANSFER_CONFIRMED_KEYWORDS):
            out.append(it)
    return out


def can_fire_event_routine(
    routine_id: str,
    *,
    now_dt: datetime | None = None,
    daily_total_cap: int | None = None,
    per_routine_cap: int | None = None,
    cooldown_minutes: int | None = None,
    db_path: Path | None = None,
) -> tuple[bool, str]:
    """کنترل سقف ضداسپم روزانه و کول‌داون بین رویدادها بر اساس جدول `routine_runs`."""
    now = now_dt or rr.now_tehran()
    t_date = now.strftime("%Y-%m-%d")
    tot_cap = daily_total_cap if daily_total_cap is not None else _env_int("XGPEDIA_EVENT_DAILY_CAP", 6)
    rt_cap = per_routine_cap if per_routine_cap is not None else (3 if routine_id == "e_breaking_news" else 2)
    cd_min = cooldown_minutes if cooldown_minutes is not None else _env_int("XGPEDIA_EVENT_COOLDOWN_MIN", 60)

    runs = rr.list_today_runs(t_date, db_path=db_path)
    event_runs_today = [r for r in runs.values() if str(r.get("routine_id") or "").startswith("e_")]
    if len(event_runs_today) >= tot_cap:
        return False, f"سقف روزانهٔ کل رویدادهای فوری ({tot_cap}) پر شده است."

    this_rt_runs = [r for r in event_runs_today if r.get("routine_id") == routine_id]
    if len(this_rt_runs) >= rt_cap:
        return False, f"سقف روزانهٔ روتین {routine_id} ({rt_cap}) پر شده است."

    for r in this_rt_runs:
        fired_s = str(r.get("fired_at") or "").strip()
        if not fired_s:
            continue
        try:
            fdt = datetime.fromisoformat(fired_s)
            if fdt.tzinfo is None:
                fdt = fdt.replace(tzinfo=now.tzinfo)
            if (now - fdt) < timedelta(minutes=cd_min):
                return False, f"روتین {routine_id} در دورهٔ کول‌داون ({cd_min} دقیقه) است."
        except ValueError:
            continue

    return True, "ok"


def evaluate_event_triggers(
    *,
    now_dt: datetime | None = None,
    breaking_news_items: list[dict[str, Any]] | None = None,
    finished_matches: list[dict[str, Any]] | None = None,
    injury_items: list[dict[str, Any]] | None = None,
    transfer_items: list[dict[str, Any]] | None = None,
    db_path: Path | None = None,
) -> list[dict[str, Any]]:
    """ارزیابی همهٔ روتین‌های فعال `EVENT:*` و برگرداندن فهرست رویدادهای واجد اجرا (با ضداسپم و ضدتکرار)."""
    now = now_dt or rr.now_tehran()
    t_date = now.strftime("%Y-%m-%d")
    active = rm.resolve_active_routines(include_events=True, db_path=db_path)
    event_routines = [r for r in active if str(r.get("schedule_spec") or "").upper().startswith("EVENT:")]
    if not event_routines:
        return []

    used_hashes = rr._load_recent_used_hashes(within_days=14, db_path=db_path)
    today_runs = rr.list_today_runs(t_date, db_path=db_path)
    triggered: list[dict[str, Any]] = []
    for r in event_routines:
        rid = str(r["id"])
        spec = str(r.get("schedule_spec") or "").strip()
        ev_type = spec.split(":", 1)[1].strip().lower() if ":" in spec else ""
        card_type = str(r["card_type"])

        allowed, _reason = can_fire_event_routine(rid, now_dt=now, db_path=db_path)
        if not allowed:
            continue

        candidates: list[dict[str, Any]] = []
        if ev_type == "breaking_news":
            raw = breaking_news_items
            if raw is None:
                try:
                    from src.xgpedia.providers.breaking_news_free import list_breaking_news_items

                    raw = _extract_live_only_items(list_breaking_news_items(include_live=True))
                except Exception as exc:
                    log.debug("event breaking_news fetch skipped: %s", exc)
                    raw = []
            candidates = detect_breaking_news_events(raw)
        elif ev_type == "big_win_or_record":
            raw = finished_matches
            if raw is None:
                try:
                    from src.xgpedia import today_workflow as tw

                    rec = tw.list_recent_finished_fixtures(hours=6.0) or []
                    raw = [
                        {
                            "fixture_id": rr._mget(m, "fixture_id"),
                            "home_team": rr._mget(m, "home_en") or rr._mget(m, "home_team"),
                            "away_team": rr._mget(m, "away_en") or rr._mget(m, "away_team"),
                            "home_score": rr._mget(m, "home_score") if rr._mget(m, "home_score") is not None else rr._mget(m, "home_goals"),
                            "away_score": rr._mget(m, "away_score") if rr._mget(m, "away_score") is not None else rr._mget(m, "away_goals"),
                            "status": "FT",
                        }
                        for m in rec
                    ]
                except Exception as exc:
                    log.debug("event big_win_or_record fetch skipped: %s", exc)
                    raw = []
            candidates = detect_big_win_or_record_events(raw)
        elif ev_type == "major_injury":
            raw = injury_items
            if raw is None:
                try:
                    from src.xgpedia.providers.injury_free import list_injury_items

                    raw = _extract_live_only_items(list_injury_items(include_live=True))
                except Exception as exc:
                    log.debug("event major_injury fetch skipped: %s", exc)
                    raw = []
            candidates = detect_major_injury_events(raw)
        elif ev_type == "transfer_confirmed":
            raw = transfer_items
            if raw is None:
                try:
                    from src.xgpedia.providers.transfer_radar_free import list_transfer_items

                    raw = _extract_live_only_items(list_transfer_items(include_live=True))
                except Exception as exc:
                    log.debug("event transfer_confirmed fetch skipped: %s", exc)
                    raw = []
            candidates = detect_transfer_confirmed_events(raw)

        for cand in candidates:
            fp = rr._item_content_fingerprint(f"event:{ev_type}:{card_type}", cand)
            if fp in used_hashes:
                continue
            rk = f"{t_date}:{rid}:ev_{fp[:10]}"
            if rk in today_runs:
                continue
            label = str(
                cand.get("title")
                or cand.get("headline")
                or (f"{cand.get('home_team', '')} {cand.get('home_score', '')}-{cand.get('away_score', '')} {cand.get('away_team', '')}".strip()
                    if cand.get("home_team") else "")
                or cand.get("player")
                or ev_type
            )[:90]
            triggered.append(
                {
                    "routine_id": rid,
                    "event_type": ev_type,
                    "title_fa": r["title_fa"],
                    "card_type": card_type,
                    "target_ref": f"ev_{fp[:10]}",
                    "target_label": label,
                    "run_key": rk,
                    "content_hash": fp,
                    "payload": cand,
                }
            )
            break  # حداکثر ۱ رویداد به ازای هر نوع روتین در هر چرخهٔ پایش

    return triggered
