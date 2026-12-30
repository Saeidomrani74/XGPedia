"""تأمین دادهٔ چندمنبعی و کاملاً رایگان برای کارت ماژولار «نتایج بازی‌های روز» (Matchday Results Studio — D59).

منابع رایگان (بدون وابستگی به `requests`، منحصراً Association Football / Soccer):
  1. ESPN Soccer Public Scoreboard API (`site.api.espn.com/apis/site/v2/sports/soccer/{league}/scoreboard`)
     + فید جامع `soccer/all/scoreboard` برای پوشش کامل بازی‌های ۲۴ ساعت اخیر در سراسر فوتبال جهان
     — جستجوی دقیق و موازی بازی‌هایی که **از ۱ ثانیه قبل تا ۲۴ ساعت قبل به اتمام رسیده‌اند** (`is_finished_within_24h`)
       با استخراج نتیجه نهایی، نتیجه نیمه اول (در صورت وجود)، گلزنان و دقایق گل، و گروه‌بندی در کارت جامع ۲۴ ساعت اخیر
       و کارت مجزا برای هر لیگ دارای بازی پایان‌یافته.
  2. پریست‌های آماده (`config/matchday_results_presets.json`).

قانون `null ≠ 0`: وقتی xG از ESPN در دسترس نیست، `xg: None` می‌ماند و هیچ xG جعلی ساخته نمی‌شود.
"""
from __future__ import annotations

from src.xgpedia.providers.fpl_fixture_stats import SplitUnavailable, fixture_stats
from src.xgpedia.config import current_season_label

import concurrent.futures
import json
import re
import time
import urllib.request
from datetime import datetime, timedelta, timezone
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.providers.players_rating_free import (
    ESPN_SOCCER_LEAGUES,
    _clean_fa_text,
    _resolve_club_meta,
    is_finished_within_24h,
)
from src.xgpedia.providers.shared import espn_final_label

PRESETS_PATH = ROOT / "config" / "matchday_results_presets.json"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

_NON_SOCCER_RE = re.compile(
    r"\b(nfl|nba|mlb|nhl|afl|cfl|ncaa|super\s*bowl|quarterback|touchdown|rugby|gaelic|cricket|tennis|golf|ufc|f1)\b",
    re.IGNORECASE,
)

_LIVE_CACHE: dict[str, Any] = {"ts": 0.0, "items": []}
_CACHE_TTL_SEC = 180.0



_UNDERSTAT_LEAGUE_BY_SLUG: dict[str, str] = {
    "eng.1": "EPL",
    "esp.1": "La_liga",
    "ita.1": "Serie_A",
    "ger.1": "Bundesliga",
    "fra.1": "Ligue_1",
}


def _resolve_pl_logo_fast(name_en: str, tla: str) -> str | None:
    try:
        from src.xgpedia.providers.pl_badges_free import get_pl_badge_data_uri
        return get_pl_badge_data_uri(name_en, tla_hint=tla, fetch_network=False)
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.matchday_results", _em_exc)
        return None


def _norm_team_key(name: str) -> str:
    import unicodedata as _ud
    s = "".join(c for c in _ud.normalize("NFKD", str(name or "").lower()) if not _ud.combining(c))
    s = re.sub(r"\b(fc|cf|afc|sc|sv|ac|as|ssc|rcd|ud|cd|real|club|de|la|el|the)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", "", s)


def _fetch_understat_league_xg_matches(u_league: str, *, timeout: float = 5.5) -> list[dict[str, Any]]:
    """استخراج xG واقعی تمام بازی‌های پایان‌یافته یک لیگ از Understat (datesData — یک درخواست سبک بدون کلید)."""
    now = datetime.now(timezone.utc)
    cur_yr = now.year if now.month >= 7 else now.year - 1
    for yr in (cur_yr, cur_yr - 1):
        try:
            req = urllib.request.Request(
                f"https://understat.com/league/{u_league}/{yr}",
                headers={"User-Agent": USER_AGENT, "Accept-Language": "en-US,en;q=0.9"},
            )
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                html_txt = resp.read().decode("utf-8", errors="replace")
            m = re.search(r"datesData\s*=\s*JSON\.parse\('([^']+)'\)", html_txt)
            if not m:
                continue
            dates = json.loads(m.group(1).encode("utf-8").decode("unicode_escape"))
            if isinstance(dates, list) and dates:
                return [d for d in dates if isinstance(d, dict) and d.get("isResult")]
        except Exception as _em_exc:
            from src.xgpedia.core.error_metrics import record_error as _rec_err
            _rec_err("provider.matchday_results", _em_exc)
            continue
    return []


def _match_understat_xg(
    dates: list[dict[str, Any]], home_en: str, away_en: str, hs: int, as_: int,
    *, match_date: str = "",
) -> tuple[float, float] | None:
    hn = _norm_team_key(home_en)
    an = _norm_team_key(away_en)
    if not hn or not an:
        return None
    for d in reversed(dates):
        dh = _norm_team_key(str((d.get("h") or {}).get("title") or ""))
        da = _norm_team_key(str((d.get("a") or {}).get("title") or ""))
        dg = d.get("goals") or {}
        dxg = d.get("xG") or {}
        if not dh or not da or dxg.get("h") is None or dxg.get("a") is None:
            continue
        if match_date and str(d.get("datetime") or d.get("date") or "")[:10] != match_date[:10]:
            continue
        if hn == dh and an == da:
            try:
                if int(dg.get("h")) == hs and int(dg.get("a")) == as_:
                    return round(float(dxg["h"]), 2), round(float(dxg["a"]), 2)
            except (TypeError, ValueError):
                continue
    return None


def _extract_competitor_xg(comp_obj: dict[str, Any]) -> float | None:
    for st in (comp_obj.get("statistics") or []):
        if not isinstance(st, dict):
            continue
        nm = str(st.get("name") or st.get("label") or "").lower().strip()
        if nm in ("expectedgoals", "expected goals", "xg", "expected_goals") or "expectedgoal" in nm:
            try:
                return round(float(st.get("displayValue") or st.get("value")), 2)
            except (TypeError, ValueError):
                pass
    return None


def _infer_understat_league(m: dict[str, Any]) -> str | None:
    slug = str(m.get("league_slug") or "").strip().lower()
    if slug in _UNDERSTAT_LEAGUE_BY_SLUG:
        return _UNDERSTAT_LEAGUE_BY_SLUG[slug]
    blob = f"{m.get('league_en') or ''} {m.get('league') or ''} {m.get('tag') or ''}".lower()
    if "premier" in blob or "لیگ برتر انگلیس" in blob or "eng.1" in blob:
        return "EPL"
    if "laliga" in blob or "la liga" in blob or "لالیگا" in blob or "esp.1" in blob:
        return "La_liga"
    if "serie a" in blob or "سری آ" in blob or "ita.1" in blob:
        return "Serie_A"
    if "bundesliga" in blob or "بوندس" in blob or "ger.1" in blob:
        return "Bundesliga"
    if "ligue 1" in blob or "لیگ یک" in blob or "fra.1" in blob:
        return "Ligue_1"
    return None


def _fetch_espn_event_xg(slug: str, event_id: str, *, timeout: float = 6.0) -> tuple[float, float] | None:
    """دریافت xG واقعی یک مسابقه از اندپوینت ESPN Match Summary (boxscore.teams.statistics)."""
    if not event_id:
        return None
    s_path = slug if (slug and slug != "all") else "all"
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{s_path}/summary?event={event_id}"
    try:
        data = _http_get_json(url, timeout=timeout)
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.matchday_results", _em_exc)
        return None
    teams = ((data.get("boxscore") or {}).get("teams") or []) if isinstance(data, dict) else []
    xg_by_ha: dict[str, float] = {}
    for idx, t in enumerate(teams):
        if not isinstance(t, dict):
            continue
        ha = str(t.get("homeAway") or ("home" if idx == 0 else "away")).lower()
        for st in (t.get("statistics") or []):
            if not isinstance(st, dict):
                continue
            nm = str(st.get("name") or st.get("label") or "").lower().strip()
            if nm in ("expectedgoals", "expected goals", "xg", "expected_goals") or "expectedgoal" in nm:
                try:
                    xg_by_ha[ha] = round(float(st.get("displayValue") or st.get("value")), 2)
                except (TypeError, ValueError):
                    pass
    if "home" in xg_by_ha and "away" in xg_by_ha:
        return xg_by_ha["home"], xg_by_ha["away"]
    return None


def enrich_matches_with_real_xg(
    matches: list[dict[str, Any]],
    *,
    understat_cache: dict[str, list[dict[str, Any]]] | None = None,
) -> list[dict[str, Any]]:
    """تکمیل xG واقعی هر مسابقه از Understat (۵ لیگ بزرگ اروپا) و ESPN Summary (با رعایت اکید null != 0)."""
    u_cache = understat_cache if understat_cache is not None else {}
    needed_u_leagues: set[str] = set()
    for m in matches:
        h, a = m.get("home") or {}, m.get("away") or {}
        if h.get("xg") is not None and a.get("xg") is not None:
            continue
        ul = _infer_understat_league(m)
        if ul and ul not in u_cache:
            needed_u_leagues.add(ul)

    if needed_u_leagues:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(5, len(needed_u_leagues))) as pool:
            futs = {pool.submit(_fetch_understat_league_xg_matches, ul): ul for ul in needed_u_leagues}
            for fut in concurrent.futures.as_completed(futs):
                ul = futs[fut]
                try:
                    u_cache[ul] = fut.result()
                except Exception:
                    u_cache[ul] = []

    pending_espn: list[tuple[dict[str, Any], str, str]] = []
    for m in matches:
        h, a = m.get("home") or {}, m.get("away") or {}
        if h.get("xg") is not None and a.get("xg") is not None:
            continue
        slug = str(m.get("league_slug") or "")
        ul = _infer_understat_league(m)
        hs, as_ = int(h.get("score") or 0), int(a.get("score") or 0)
        h_en = str(h.get("name_en") or h.get("name") or "")
        a_en = str(a.get("name_en") or a.get("name") or "")
        hit: tuple[float, float] | None = None
        # اولویت ۱: xG واقعی Opta (FotMob/SofaScore) ذخیره‌شده در DB (پوشش کامل چمپیونزلیگ و ۶ لیگ)
        try:
            from src.xgpedia.providers.opta_hub import lookup_db_match_opta
            opta = lookup_db_match_opta(h_en, a_en)
            if opta and opta.get("home_xg") is not None and opta.get("away_xg") is not None:
                hit = (round(float(opta["home_xg"]), 2), round(float(opta["away_xg"]), 2))
        except Exception as _em_exc:
            from src.xgpedia.core.error_metrics import record_error as _rec_err
            _rec_err("provider.matchday_results", _em_exc)
        if hit is None and ul and u_cache.get(ul):
            hit = _match_understat_xg(
                u_cache[ul], h_en, a_en, hs, as_,
                match_date=str(m.get("date") or m.get("match_date") or m.get("kickoff_utc") or ""),
            )
        if hit is not None:
            h["xg"], a["xg"] = hit[0], hit[1]
        elif m.get("event_id"):
            pending_espn.append((m, slug, str(m["event_id"])))

    if pending_espn:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(6, len(pending_espn))) as pool:
            futs = {pool.submit(_fetch_espn_event_xg, sl, eid): m for m, sl, eid in pending_espn[:10]}
            for fut in concurrent.futures.as_completed(futs):
                m = futs[fut]
                try:
                    hit = fut.result()
                except Exception:
                    hit = None
                if hit is not None:
                    (m.get("home") or {})["xg"] = hit[0]
                    (m.get("away") or {})["xg"] = hit[1]
    return matches


def _http_get_json(url: str, timeout: float = 10.0) -> Any:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8", errors="replace"))


def load_matchday_results_presets() -> list[dict[str, Any]]:
    if not PRESETS_PATH.exists():
        return []
    try:
        data = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.matchday_results", _em_exc)
        return []


def _extract_scorers_and_ht(comp: dict[str, Any], home_tid: str, away_tid: str) -> tuple[str, str, str]:
    h_parts: list[str] = []
    a_parts: list[str] = []
    ht_h, ht_a = 0, 0
    for det in (comp.get("details") or []):
        if not isinstance(det, dict) or not det.get("scoringPlay"):
            continue
        clk = str((det.get("clock") or {}).get("displayValue") or "").strip()
        athletes = det.get("athletesInvolved") or []
        scorer = str(athletes[0].get("shortName") or athletes[0].get("displayName") or "") if athletes and isinstance(athletes[0], dict) else ""
        suffix = " (پ)" if det.get("penaltyKick") else (" (گ.خ)" if det.get("ownGoal") else "")
        tid = str((det.get("team") or {}).get("id") or "")
        m_num = re.search(r"(\d+)", clk)
        minute_val = int(m_num.group(1)) if m_num else 90
        if tid == home_tid:
            if minute_val <= 45:
                ht_h += 1
            if scorer:
                h_parts.append(f"{scorer} {clk}{suffix}".strip())
        elif tid == away_tid:
            if minute_val <= 45:
                ht_a += 1
            if scorer:
                a_parts.append(f"{scorer} {clk}{suffix}".strip())
    ht_str = f"{ht_h}-{ht_a}" if (h_parts or a_parts) else ""
    return " • ".join(h_parts[:4]), " • ".join(a_parts[:4]), ht_str


def _shootout_score(competitor: dict[str, Any]) -> int | None:
    """``shootoutScore`` رویداد ESPN؛ نبوده یا نامعتبر = ``None`` (D234)."""
    raw = competitor.get("shootoutScore")
    if isinstance(raw, bool):
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return int(val) if val >= 0 and val.is_integer() else None


def parse_espn_finished_24h_matches(
    payload: dict[str, Any],
    *,
    slug: str,
    league_fa: str,
    league_en: str,
    now_utc: datetime | None = None,
) -> list[dict[str, Any]]:
    """استخراج صرفاً بازی‌های پایان‌یافته بین ۱ ثانیه تا ۲۴ ساعت گذشته از Scoreboard ESPN."""
    ref_now = now_utc or datetime.now(timezone.utc)
    matches: list[dict[str, Any]] = []
    for ev in (payload.get("events") or []):
        if not isinstance(ev, dict):
            continue
        ev_name = str(ev.get("name") or "")
        if _NON_SOCCER_RE.search(ev_name):
            continue
        comps = ev.get("competitions") or []
        if not comps or not isinstance(comps[0], dict):
            continue
        comp = comps[0]
        st = (comp.get("status") or {}).get("type") or (ev.get("status") or {}).get("type") or {}
        # D230: «post» بدون completed یعنی به‌تعویق‌افتاده/لغو/نیمه‌کاره، نه نتیجه.
        if not st.get("completed"):
            continue
        kickoff_iso = str(comp.get("date") or ev.get("date") or "")
        ok_24h, elapsed_sec = is_finished_within_24h(kickoff_iso, now_utc=ref_now)
        if not ok_24h:
            continue

        competitors = comp.get("competitors") or []
        home_c = next((c for c in competitors if c.get("homeAway") == "home"), None)
        away_c = next((c for c in competitors if c.get("homeAway") == "away"), None)
        if not home_c or not away_c:
            continue
        ht = home_c.get("team") or {}
        at = away_c.get("team") or {}
        h_fa, h_code, h_col, h_sec = _resolve_club_meta(
            str(ht.get("displayName") or ht.get("shortDisplayName") or "Home"),
            str(ht.get("abbreviation") or ""),
            str(ht.get("color") or ""),
        )
        a_fa, a_code, a_col, a_sec = _resolve_club_meta(
            str(at.get("displayName") or at.get("shortDisplayName") or "Away"),
            str(at.get("abbreviation") or ""),
            str(at.get("color") or ""),
        )
        if h_col.upper() == a_col.upper():
            a_col = "#38BDF8"
        try:
            # D230: امتیاز نبوده صفر نمی‌شود (null ≠ 0)؛ بازی بی‌امتیاز وارد کارت نمی‌شود.
            hs = int(home_c.get("score"))
            as_ = int(away_c.get("score"))
        except (TypeError, ValueError):
            continue

        h_sc, a_sc, ht_str = _extract_scorers_and_ht(comp, str(ht.get("id") or ""), str(at.get("id") or ""))
        ev_league = str(((ev.get("season") or {}).get("slug")) or league_fa)
        matches.append({
            "event_id": str(ev.get("id") or ""),
            "kickoff_iso": kickoff_iso,
            "finished_elapsed_sec": int(elapsed_sec),
            "league_slug": slug,
            "league": league_fa,
            "league_fa": league_fa,
            "league_en": league_en,
            "home": {
                "name": h_fa,
                "name_en": str(ht.get("displayName") or ht.get("shortDisplayName") or ""),
                "code": h_code,
                "color": h_col,
                "secondary": h_sec,
                "logoUrl": _resolve_pl_logo_fast(str(ht.get("displayName") or ""), h_code),
                "score": hs,
                "xg": _extract_competitor_xg(home_c),
                "scorers": h_sc,
            },
            "away": {
                "name": a_fa,
                "name_en": str(at.get("displayName") or at.get("shortDisplayName") or ""),
                "code": a_code,
                "color": a_col,
                "secondary": a_sec,
                "logoUrl": _resolve_pl_logo_fast(str(at.get("displayName") or ""), a_code),
                "score": as_,
                "xg": _extract_competitor_xg(away_c),
                "scorers": a_sc,
            },
            "status": espn_final_label(st),
            "ht": ht_str,
            "tag": league_fa if league_fa != "فوتبال جهان" else ev_league,
        })
        # D234: فقط برای بازیِ پنالتی و وقتی عدد هر دو تیم معتبر و نابرابر است.
        if matches[-1]["status"] == "PEN":
            h_so, a_so = _shootout_score(home_c), _shootout_score(away_c)
            if h_so is not None and a_so is not None and h_so != a_so:
                matches[-1]["home"]["shootout"] = h_so
                matches[-1]["away"]["shootout"] = a_so
    matches.sort(key=lambda m: int(m.get("finished_elapsed_sec") or 0))
    return matches


def _fetch_league_24h(slug: str, league_fa: str, league_en: str, dates_param: str, now_utc: datetime) -> list[dict[str, Any]]:
    url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/scoreboard?dates={dates_param}"
    try:
        payload = _http_get_json(url, timeout=6.5)
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.matchday_results", _em_exc)
        return []
    return parse_espn_finished_24h_matches(payload, slug=slug, league_fa=league_fa, league_en=league_en, now_utc=now_utc)


_FA_DIGITS = str.maketrans("0123456789", "۰۱۲۳۴۵۶۷۸۹")


def _fa_num(v: int | str) -> str:
    """رقم فارسی فقط برای عددهای متن؛ نام تیم‌ها دست نمی‌خورد."""
    return str(v).translate(_FA_DIGITS)


def _pack_matchday_card(
    card_id: str,
    competition: str,
    league_en: str,
    round_lbl: str,
    matches: list[dict[str, Any]],
) -> dict[str, Any]:
    total_goals = sum(int(m["home"]["score"]) + int(m["away"]["score"]) for m in matches)
    feat_idx = max(
        range(len(matches)),
        key=lambda i: (matches[i]["home"]["score"] + matches[i]["away"]["score"], -abs(matches[i]["home"]["score"] - matches[i]["away"]["score"])),
    )
    feat = matches[feat_idx]
    return {
        "id": card_id,
        "is_preset": False,
        "title": "نتایج ۲۴ ساعت اخیر",
        "competition": competition,
        "round": round_lbl,
        "leagueEn": league_en,
        "wmText": "LAST 24H",
        "day": f"{len(matches)} بازی پایان‌یافته • {total_goals} گل",
        "source": "ESPN Soccer API (24H Live)",
        "featuredIdx": feat_idx,
        "motm": None,  # قانون null != 0: بدون داده رسمی ستاره روز اختراع نمی‌شود
        "editorialNote": _clean_fa_text(
            f"در ۲۴ ساعت گذشته {_fa_num(len(matches))} مسابقه رسمی در {competition} به پایان رسید که در مجموع {_fa_num(total_goals)} گل به ثمر رسید؛ "
            f"بازی شاخص این بسته تقابل {feat['home']['name']} ({_fa_num(feat['home']['score'])}-{_fa_num(feat['away']['score'])}) {feat['away']['name']} بود."
        ),
        "matches": matches[:8],
    }






_JALALI_MONTHS = ["فروردین", "اردیبهشت", "خرداد", "تیر", "مرداد", "شهریور", "مهر", "آبان", "آذر", "دی", "بهمن", "اسفند"]
_WEEKDAYS_FA = ["دوشنبه", "سه‌شنبه", "چهارشنبه", "پنجشنبه", "جمعه", "شنبه", "یکشنبه"]


def gregorian_to_jalali_fa(dt_utc: datetime) -> str:
    """تبدیل دقیق تاریخ میلادی به تاریخ شمسی فارسی (با وقت تهران UTC+3:30)."""
    dt = dt_utc + timedelta(hours=3, minutes=30)
    gy, gm, gd = dt.year, dt.month, dt.day
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy + 1 if gm > 2 else gy
    days = 355666 + (365 * gy) + ((gy2 + 3) // 4) - ((gy2 + 99) // 100) + ((gy2 + 399) // 400) + gd + g_d_m[gm - 1]
    jy = -1595 + (33 * (days // 12053))
    days %= 12053
    jy += 4 * (days // 1461)
    days %= 1461
    if days > 365:
        jy += (days - 1) // 365
        days = (days - 1) % 365
    if days < 186:
        jm = 1 + (days // 31)
        jd = 1 + (days % 31)
    else:
        jm = 7 + ((days - 186) // 30)
        jd = 1 + ((days - 186) % 30)
    wd = _WEEKDAYS_FA[dt.weekday()]
    return f"{wd} {jd} {_JALALI_MONTHS[jm - 1]} {jy}"


def _build_dynamic_day_title(matches: list[dict[str, Any]], comp_label: str) -> str:
    tot_g = sum(int((m.get("home") or {}).get("score") or 0) + int((m.get("away") or {}).get("score") or 0) for m in matches)
    n = max(1, len(matches))
    avg = tot_g / n
    if avg >= 3.5:
        return f"شب پرگل و طوفانی در {comp_label}" if comp_label != "روز شلوغ فوتبال" else "جشنواره گل در روز شلوغ فوتبال"
    if any(abs(int((m.get("home") or {}).get("score") or 0) - int((m.get("away") or {}).get("score") or 0)) >= 3 for m in matches):
        return f"بردهای قاطع در {comp_label}" if comp_label != "روز شلوغ فوتبال" else "شب بردهای قاطع فوتبال جهان"
    return "نتایج بازی‌های روز"


def _build_leagues_label(matches: list[dict[str, Any]]) -> str:
    leagues = []
    for m in matches:
        lg = str(m.get("comp") or m.get("league") or "").strip()
        if lg and lg not in leagues:
            leagues.append(lg)
    if len(leagues) > 2:
        return "روز شلوغ فوتبال"
    if len(leagues) == 2:
        return f"{leagues[0]} و {leagues[1]}"
    return leagues[0] if leagues else "لیگ برتر انگلیس"






def _fetch_thesportsdb_pl_goals_and_ht(
    home_en: str, away_en: str, h_score: int, a_score: int
) -> tuple[str | None, list[dict[str, Any]]]:
    """استخراج دقایق واقعی گل و نتیجه نیمه اول (HT) از TheSportsDB (رایگان و بدون کلید، لیگ برتر id=4328)."""
    from src.xgpedia.providers.injury_free import transliterate_player_name_fa
    try:
        payload = _http_get_json("https://www.thesportsdb.com/api/v1/json/3/eventspastleague.php?id=4328", timeout=7.0)
        events = payload.get("events") if isinstance(payload, dict) else []
        hn, an = home_en.lower()[:5], away_en.lower()[:5]
        for ev in (events or []):
            if not isinstance(ev, dict):
                continue
            eh = str(ev.get("strHomeTeam") or "").lower()
            ea = str(ev.get("strAwayTeam") or "").lower()
            if not ((hn in eh or eh[:5] in hn) and (an in ea or ea[:5] in an)):
                continue
            if str(ev.get("intHomeScore")) != str(h_score) or str(ev.get("intAwayScore")) != str(a_score):
                continue
            goals_out: list[dict[str, Any]] = []
            ht_h = ht_a = 0
            for field, tflag in (("strHomeGoalDetails", "h"), ("strAwayGoalDetails", "a")):
                raw = str(ev.get(field) or "").strip()
                if not raw:
                    continue
                for tok in raw.split(";"):
                    tok = tok.strip()
                    if not tok:
                        continue
                    m_min = re.search(r"(\d{1,2})(?:\+(\d{1,2}))?'", tok)
                    mn = int(m_min.group(1)) if m_min else 45
                    pname = re.sub(r"\d{1,2}(?:\+\d{1,2})?'?:?", "", tok).strip(" :-")
                    pname_fa = transliterate_player_name_fa(pname) if pname else "—"
                    goals_out.append({"min": mn, "team": tflag, "scorer": pname_fa})
                    if mn <= 45:
                        if tflag == "h":
                            ht_h += 1
                        else:
                            ht_a += 1
            if goals_out or (h_score == 0 and a_score == 0):
                goals_out.sort(key=lambda g: g["min"])
                return f"{ht_h}-{ht_a}", goals_out
    except Exception as _em_exc:
        from src.xgpedia.core.error_metrics import record_error as _rec_err
        _rec_err("provider.matchday_results", _em_exc)
    return None, []


def _fetch_understat_match_goals_and_ht(
    home_en: str, away_en: str, h_score: int, a_score: int
) -> tuple[str | None, list[dict[str, Any]]]:
    """استخراج دقیق دقایق واقعی گل‌ها و نتیجه نیمه اول (HT) یک مسابقه لیگ برتر از Understat."""
    import unicodedata as _ud
    now = datetime.now(timezone.utc)
    season_yr = now.year if now.month >= 7 else now.year - 1
    try:
        req = urllib.request.Request(f"https://understat.com/league/EPL/{season_yr}", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=6.0) as resp:
            html_txt = resp.read().decode("utf-8", errors="replace")
        m = re.search(r"datesData\s*=\s*JSON\.parse\('([^']+)'\)", html_txt)
        if not m:
            return None, []
        dates = json.loads(m.group(1).encode("utf-8").decode("unicode_escape"))
        hn = "".join(c for c in _ud.normalize("NFKD", home_en.lower()) if not _ud.combining(c))
        an = "".join(c for c in _ud.normalize("NFKD", away_en.lower()) if not _ud.combining(c))
        match_id = None
        for d in reversed(dates if isinstance(dates, list) else []):
            if not isinstance(d, dict) or not d.get("isResult"):
                continue
            dh = str((d.get("h") or {}).get("title") or "").lower()
            da = str((d.get("a") or {}).get("title") or "").lower()
            dg = d.get("goals") or {}
            if (hn[:4] in dh or dh[:4] in hn) and (an[:4] in da or da[:4] in an):
                if int(dg.get("h") or -1) == h_score and int(dg.get("a") or -1) == a_score:
                    match_id = str(d.get("id") or "")
                    break
        if not match_id:
            return None, []
        req2 = urllib.request.Request(f"https://understat.com/match/{match_id}", headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req2, timeout=6.0) as resp2:
            m_html = resp2.read().decode("utf-8", errors="replace")
        ms = re.search(r"shotsData\s*=\s*JSON\.parse\('([^']+)'\)", m_html)
        if not ms:
            return None, []
        shots_data = json.loads(ms.group(1).encode("utf-8").decode("unicode_escape"))
        from src.xgpedia.providers.injury_free import transliterate_player_name_fa
        goals_out: list[dict[str, Any]] = []
        ht_h = ht_a = 0
        for side_k, tflag in (("h", "h"), ("a", "a")):
            for sh in (shots_data.get(side_k) or []):
                if not isinstance(sh, dict):
                    continue
                if sh.get("result") == "Goal":
                    mn = int(sh.get("minute") or 45)
                    raw_p = str(sh.get("player") or "").strip()
                    pname = transliterate_player_name_fa(raw_p) if raw_p else "—"
                    goals_out.append({"min": mn, "team": tflag, "scorer": pname})
                    if mn <= 45:
                        if tflag == "h":
                            ht_h += 1
                        else:
                            ht_a += 1
                elif sh.get("result") == "OwnGoal":
                    mn = int(sh.get("minute") or 45)
                    opp = "a" if tflag == "h" else "h"
                    pname = transliterate_player_name_fa(str(sh.get("player") or "گل‌به‌خودی")) + " (گل‌به‌خودی)"
                    goals_out.append({"min": mn, "team": opp, "scorer": pname})
                    if mn <= 45:
                        if opp == "h":
                            ht_h += 1
                        else:
                            ht_a += 1
        goals_out.sort(key=lambda g: g["min"])
        return f"{ht_h}-{ht_a}", goals_out
    except Exception:
        return None, []


def _fetch_fpl_finished_24h_matches(now_utc: datetime) -> tuple[list[dict[str, Any]], dict[str, Any] | None]:
    """استخراج مسابقات پایان‌یافته لیگ برتر انگلیس در ۲۴ ساعت اخیر از FPL Official API همراه با xG واقعی و ستاره روز."""
    from src.xgpedia.providers.injury_free import transliterate_player_name_fa
    try:
        with concurrent.futures.ThreadPoolExecutor(max_workers=2) as _fpl_pool:
            _fb = _fpl_pool.submit(_http_get_json, "https://fantasy.premierleague.com/api/bootstrap-static/", 6.0)
            _ff = _fpl_pool.submit(_http_get_json, "https://fantasy.premierleague.com/api/fixtures/", 6.0)
            boot = _fb.result()
            fixtures = _ff.result()
    except Exception:
        return [], None
    if not isinstance(boot, dict) or not isinstance(fixtures, list):
        return [], None

    teams_by_id = {int(t["id"]): t for t in (boot.get("teams") or []) if isinstance(t, dict) and t.get("id") is not None}
    players_by_id = {int(e["id"]): e for e in (boot.get("elements") or []) if isinstance(e, dict) and e.get("id") is not None}

    matched_fx = []
    for fx in fixtures:
        if not isinstance(fx, dict) or not fx.get("finished"):
            continue
        ok_24h, elapsed_sec = is_finished_within_24h(str(fx.get("kickoff_time") or ""), now_utc=now_utc)
        if ok_24h:
            matched_fx.append((fx, elapsed_sec))

    if not matched_fx:
        return [], None

    # Fetch event/{gw}/live/ once per unique GW to get REAL team xG and REAL MOTM!
    live_by_gw: dict[int, dict[str, Any]] = {}
    unique_gws = sorted({int(fx["event"]) for fx, _ in matched_fx if fx.get("event")})
    if len(unique_gws) == 1:
        gw0 = unique_gws[0]
        try:
            live_by_gw[gw0] = _http_get_json(f"https://fantasy.premierleague.com/api/event/{gw0}/live/", timeout=6.0)
        except Exception:
            live_by_gw[gw0] = {}
    elif len(unique_gws) > 1:
        with concurrent.futures.ThreadPoolExecutor(max_workers=min(4, len(unique_gws))) as _gw_pool:
            _gw_futs = {
                _gw_pool.submit(_http_get_json, f"https://fantasy.premierleague.com/api/event/{gw}/live/", 6.0): gw
                for gw in unique_gws
            }
            for _gf in concurrent.futures.as_completed(_gw_futs):
                _gw = _gw_futs[_gf]
                try:
                    live_by_gw[_gw] = _gf.result()
                except Exception:
                    live_by_gw[_gw] = {}

    out: list[dict[str, Any]] = []
    best_motm: dict[str, Any] | None = None
    best_bps: int | None = None
    motm_unknown = False  # بازیِ قابل‌سنجش‌نبودن دارد؛ «ستارهٔ روز» اعلام نمی‌شود

    for fx, elapsed_sec in matched_fx:
        ht, at = fx.get("team_h"), fx.get("team_a")
        hs, as_ = fx.get("team_h_score"), fx.get("team_a_score")
        if ht not in teams_by_id or at not in teams_by_id or hs is None or as_ is None:
            continue
        hs, as_ = int(hs), int(as_)
        h_obj, a_obj = teams_by_id[int(ht)], teams_by_id[int(at)]
        h_fa, h_code, h_col, h_sec = _resolve_club_meta(str(h_obj.get("name") or ""), str(h_obj.get("short_name") or ""))
        a_fa, a_code, a_col, a_sec = _resolve_club_meta(str(a_obj.get("name") or ""), str(a_obj.get("short_name") or ""))
        if h_col.upper() == a_col.upper():
            a_col = "#38BDF8"

        # Compute REAL team xG & MOTM from event/{gw}/live/
        gw = int(fx.get("event") or 0)
        fx_id = int(fx.get("id") or 0)
        h_xg_sum: float | None = None
        a_xg_sum: float | None = None
        xg_split: set[int] = set()  # تیم‌هایی که سهم xG یک بازیکنِ دو-بازی‌شان نامعلوم است
        live_gw = live_by_gw.get(gw) or {}
        fx_motm: dict[str, Any] | None = None  # ستارهٔ همین بازی، نه «بهترینِ تا این لحظه»
        fx_bps: int | None = None
        fx_unknown = False
        for le in live_gw.get("elements") or []:
            if not isinstance(le, dict):
                continue
            eid = int(le.get("id") or 0)
            meta = players_by_id.get(eid)
            if not meta:
                continue
            tid = int(meta.get("team") or 0)
            if tid not in (int(ht), int(at)):
                continue
            try:
                st = fixture_stats(le, fx_id, fx)
            except SplitUnavailable:
                xg_split.add(tid)
                fx_unknown = True
                continue
            if st is None:
                continue
            mins = int(st.get("minutes") or 0)
            if mins <= 0:
                continue
            raw_xg, raw_xa = st.get("expected_goals"), st.get("expected_assists")
            xg_v = None if raw_xg in (None, "") else float(raw_xg)
            xa_v = None if raw_xa in (None, "") else float(raw_xa)
            if xg_v is None:
                if len(le.get("explain") or []) > 1:
                    xg_split.add(tid)
            elif tid == int(ht):
                h_xg_sum = (h_xg_sum or 0.0) + xg_v
            else:
                a_xg_sum = (a_xg_sum or 0.0) + xg_v
            bps = int(st.get("bps") or 0)
            if fx_bps is None or bps > fx_bps:
                fx_bps = bps
                g_p = int(st.get("goals_scored") or 0)
                a_p = int(st.get("assists") or 0)
                rt = round(min(9.8, 6.0 + bps / 15.0 + g_p * 0.45 + a_p * 0.3), 1)
                pname_fa = transliterate_player_name_fa(f"{meta.get('first_name', '')} {meta.get('second_name', '')}".strip() or str(meta.get("web_name") or ""))
                stat_parts = []
                if g_p:
                    stat_parts.append(f"{g_p} گل")
                if a_p:
                    stat_parts.append(f"{a_p} پاس گل")
                if xg_v is not None and xa_v is not None:
                    stat_parts.append(f"{xg_v + xa_v:.2f} xG+xA")
                fx_motm = {
                    "name": pname_fa,
                    "team": h_fa if tid == int(ht) else a_fa,
                    "color": h_col if tid == int(ht) else a_col,
                    "rating": f"{rt:.1f}",
                    "rating_estimated": True,  # از BPS ساخته شده، نمرهٔ رسمی نیست (D198)
                    "stat": " • ".join(stat_parts),
                }

        if fx_unknown or fx_motm is None:
            fx_motm = None
            motm_unknown = True
        elif best_bps is None or fx_bps > best_bps:
            best_motm, best_bps = fx_motm, fx_bps

        h_xg = None if int(ht) in xg_split or h_xg_sum is None else round(h_xg_sum, 2)
        a_xg = None if int(at) in xg_split or a_xg_sum is None else round(a_xg_sum, 2)

        # Extract real goal scorers in Persian
        h_scorers_list: list[str] = []
        a_scorers_list: list[str] = []
        goals: list[dict[str, Any]] = []
        # Distribute unknown exact minutes cleanly across match for timeline/step-chart if ESPN didn't provide exact minutes
        for stat in fx.get("stats") or []:
            if isinstance(stat, dict) and stat.get("identifier") == "goals_scored":
                for side_key, team_flag, sc_list in (("h", "h", h_scorers_list), ("a", "a", a_scorers_list)):
                    for entry in stat.get(side_key) or []:
                        pid = entry.get("element")
                        cnt = int(entry.get("value") or 1)
                        pobj = players_by_id.get(int(pid)) if pid is not None else None
                        raw_p = str((pobj or {}).get("web_name") or "—")
                        pname = transliterate_player_name_fa(raw_p)
                        sc_list.append(f"{pname} ({cnt}×)" if cnt > 1 else pname)
                        for _ in range(cnt):
                            # قاعدهٔ null ≠ 0: FPL دقیقهٔ دقیق گل نمی‌دهد، پس دقیقهٔ ساختگی تولید نمی‌کنیم
                            goals.append({"min": None, "team": team_flag, "scorer": pname})

        tot = hs + as_
        diff = abs(hs - as_)
        if h_xg is not None and a_xg is not None and ((hs > as_ and (h_xg - a_xg) < -0.35) or (as_ > hs and (h_xg - a_xg) > 0.35)):
            verdict, vlabel = "heist", "سرقت آماری"
        elif tot >= 4:
            verdict, vlabel = "thriller", "آتش‌بازی"
        elif diff >= 3:
            verdict, vlabel = "clinical", "کلینیکال"
        elif tot <= 1:
            verdict, vlabel = "cagey", "قفل تاکتیکی"
        else:
            verdict, vlabel = "deserved", "برد شایسته"

        from src.xgpedia.providers.pl_badges_free import get_pl_badge_data_uri, resolve_distinct_team_colors
        h_col, a_col = resolve_distinct_team_colors(h_col, a_col)
        h_logo = get_pl_badge_data_uri(str(h_obj.get("name") or ""), tla_hint=h_code, badge_code=int(h_obj.get("code") or 0) or None)
        a_logo = get_pl_badge_data_uri(str(a_obj.get("name") or ""), tla_hint=a_code, badge_code=int(a_obj.get("code") or 0) or None)

        # Fetch exact real goal minutes & Half-Time (HT) score from Understat when available
        real_ht, u_goals = _fetch_thesportsdb_pl_goals_and_ht(str(h_obj.get("name") or ""), str(a_obj.get("name") or ""), hs, as_)
        if not real_ht:
            real_ht, u_goals = _fetch_understat_match_goals_and_ht(str(h_obj.get("name") or ""), str(a_obj.get("name") or ""), hs, as_)
        if u_goals:
            goals = u_goals
            h_sc_str = " • ".join(f"{g['scorer']} {g['min']}'" for g in u_goals if g["team"] == "h")
            a_sc_str = " • ".join(f"{g['scorer']} {g['min']}'" for g in u_goals if g["team"] == "a")
        else:
            h_sc_str = " • ".join(f"{g['scorer']} {g['min']}'" for g in goals if g["team"] == "h")
            a_sc_str = " • ".join(f"{g['scorer']} {g['min']}'" for g in goals if g["team"] == "a")

        out.append({
            "id": f"fpl_fx_{fx_id}",
            "comp": "لیگ برتر انگلیس",
            "league": "لیگ برتر انگلیس",
            "leagueEn": "PREMIER LEAGUE",
            "featured": False,
            "elapsed_sec": int(elapsed_sec),
            "ht": real_ht,
            "tag": f"هفته {gw} لیگ برتر انگلیس",
            "home": {
                "name": h_fa, "code": h_code, "color": h_col, "color2": h_sec, "logoUrl": h_logo,
                "score": hs, "ht": real_ht, "xg": h_xg,
                "scorers": h_sc_str,
            },
            "away": {
                "name": a_fa, "code": a_code, "color": a_col, "color2": a_sec, "logoUrl": a_logo,
                "score": as_, "ht": real_ht, "xg": a_xg,
                "scorers": a_sc_str,
            },
            "goals": goals[:12],
            "motm": fx_motm,
            "verdict": verdict,
            "vLabel": vlabel,
            "source_url": "https://fantasy.premierleague.com/",
        })
    if motm_unknown:
        best_motm = None
    return out, best_motm


def fetch_live_matchday_results_items(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    now_ts = time.time()
    if not force_refresh and _LIVE_CACHE["items"] and (now_ts - _LIVE_CACHE["ts"]) < _CACHE_TTL_SEC:
        return list(_LIVE_CACHE["items"])

    now_utc = datetime.now(timezone.utc)
    start_d = (now_utc - timedelta(days=2)).strftime("%Y%m%d")
    end_d = (now_utc + timedelta(days=1)).strftime("%Y%m%d")
    dates_param = f"{start_d}-{end_d}"

    seen_ids: set[str] = set()
    by_league: dict[str, tuple[str, str, list[dict[str, Any]]]] = {}
    espn_results: list[tuple[str, str, str, list[dict[str, Any]]]] = []

    with concurrent.futures.ThreadPoolExecutor(max_workers=7) as pool:
        fpl_fut = pool.submit(_fetch_fpl_finished_24h_matches, now_utc)
        futs = {
            pool.submit(_fetch_league_24h, slug, fa_name, en_name, dates_param, now_utc): (slug, fa_name, en_name)
            for slug, fa_name, en_name in ESPN_SOCCER_LEAGUES
        }
        try:
            all_matches, fpl_motm = fpl_fut.result()
        except Exception:
            all_matches, fpl_motm = [], None
        for fut in concurrent.futures.as_completed(futs):
            slug, fa_name, en_name = futs[fut]
            try:
                ms = fut.result()
            except Exception as _em_exc:
                from src.xgpedia.core.error_metrics import record_error as _rec_err
                _rec_err("provider.matchday_results", _em_exc)
                continue
            espn_results.append((slug, fa_name, en_name, ms))

    for m in all_matches:
        m.setdefault("league_slug", "eng.1")
        m.setdefault("finished_elapsed_sec", int(m.get("elapsed_sec") or 0))
    seen_pairs = {(m['home']['code'], m['away']['code'], m['home']['score'], m['away']['score']) for m in all_matches}
    if all_matches:
        by_league["eng.1"] = ("لیگ برتر انگلیس", "PREMIER LEAGUE", list(all_matches))

    for slug, fa_name, en_name, ms in espn_results:
        uniq = []
        for m in ms:
            eid = str(m.get("event_id") or "")
            pair_k = (m["home"]["code"], m["away"]["code"], m["home"]["score"], m["away"]["score"])
            if pair_k in seen_pairs:
                continue
            if eid and eid not in seen_ids:
                seen_ids.add(eid)
                seen_pairs.add(pair_k)
                uniq.append(m)
        if uniq:
            if slug in by_league:
                by_league[slug][2].extend(uniq)
            else:
                by_league[slug] = (fa_name, en_name, uniq)
            all_matches.extend(uniq)

    # تکمیل از فید جامع soccer/all/scoreboard در صورت کم بودن نتایج لیگ‌های منتخب
    if len(all_matches) < 5:
        extra = _fetch_league_24h("all", "فوتبال جهان", "WORLD FOOTBALL", dates_param, now_utc)
        for m in extra:
            eid = str(m.get("event_id") or "")
            if eid and eid not in seen_ids:
                seen_ids.add(eid)
                pair_k = (m['home']['code'], m['away']['code'], m['home']['score'], m['away']['score'])
                if pair_k not in seen_pairs:
                    seen_pairs.add(pair_k)
                    all_matches.append(m)

    # تکمیل نتایج بوندس‌لیگا با HT، گلزنان و پنالتی‌ها از OpenLigaDB در صورت نبود در ESPN (v0.36.0)
    if "ger.1" not in by_league:
        try:
            from src.xgpedia.providers.open_football_hub import fetch_openligadb_bundesliga_matchday
            raw_bl = fetch_openligadb_bundesliga_matchday() or []
            # فقط بازی‌هایی که واقعاً در ۲۴ ساعت اخیر تمام شده‌اند وارد کارت ۲۴ ساعته شوند
            bl_ms = []
            for bm in raw_bl:
                k_iso = str(bm.get("kickoff_utc") or bm.get("date") or bm.get("match_date") or "").strip()
                if not k_iso:
                    continue
                ok24, _el = is_finished_within_24h(k_iso, now_utc=now_utc)
                if ok24:
                    bl_ms.append(bm)
            if bl_ms:
                by_league["ger.1"] = ("بوندس‌لیگا آلمان", "BUNDESLIGA", bl_ms)
                if len(all_matches) < 4:
                    all_matches.extend(bl_ms[:4])
        except Exception as _em_exc:
            from src.xgpedia.core.error_metrics import record_error as _rec_err
            _rec_err("provider.matchday_results", _em_exc)

    _u_xg_cache: dict[str, list[dict[str, Any]]] = {}
    enrich_matches_with_real_xg(all_matches, understat_cache=_u_xg_cache)
    for _slug_k, (_fn, _en, _lms) in by_league.items():
        enrich_matches_with_real_xg(_lms, understat_cache=_u_xg_cache)
    all_matches.sort(key=lambda m: int(m.get("finished_elapsed_sec") or 0))
    cards: list[dict[str, Any]] = []
    if all_matches:
        comp_lbl = _build_leagues_label(all_matches[:8])
        pkg = _pack_matchday_card(
            "live_24h_all",
            comp_lbl,
            f"PREMIER LEAGUE {current_season_label()}" if comp_lbl == "لیگ برتر انگلیس" else "MATCHDAY RESULTS",
            "تابلوی نتایج",
            all_matches[:8],
        )
        pkg["day"] = gregorian_to_jalali_fa(now_utc)
        pkg["title"] = _build_dynamic_day_title(all_matches[:8], comp_lbl)
        pkg["wmText"] = "MATCHDAY"
        # D227: ستارهٔ FPL فقط مال لیگ برتر است؛ روی کارت چندلیگی باید نام لیگ بیاید
        shown_slugs = {m.get("league_slug") for m in all_matches[:8]}
        if fpl_motm and "eng.1" in shown_slugs:
            pkg["motm"] = fpl_motm if shown_slugs == {"eng.1"} else {**fpl_motm, "scope_fa": "لیگ برتر"}
        shown_matches = all_matches[:8]
        tot_g_p = sum(int((m.get("home") or {}).get("score") or 0) + int((m.get("away") or {}).get("score") or 0) for m in shown_matches)
        # D229: متن و کارت باید یک بازی شاخص داشته باشند
        feat = shown_matches[pkg["featuredIdx"]]
        feat_h_s = int((feat.get("home") or {}).get("score") or 0)
        feat_a_s = int((feat.get("away") or {}).get("score") or 0)
        feat_h_n = str((feat.get("home") or {}).get("name") or "")
        feat_a_n = str((feat.get("away") or {}).get("name") or "")
        if feat_h_s > feat_a_s:
            feat_res_txt = f"برتری {feat_h_n} ({_fa_num(feat_h_s)}-{_fa_num(feat_a_s)}) مقابل {feat_a_n}"
        elif feat_a_s > feat_h_s:
            feat_res_txt = f"برتری {feat_a_n} ({_fa_num(feat_a_s)}-{_fa_num(feat_h_s)}) مقابل {feat_h_n}"
        else:
            feat_res_txt = f"تساوی {_fa_num(feat_h_s)}-{_fa_num(feat_a_s)} میان {feat_h_n} و {feat_a_n}"
        # D228: عددها و نام لیگ‌ها هر دو از بازی‌های روی کارت
        where_fa = "چند لیگ" if comp_lbl == "روز شلوغ فوتبال" else comp_lbl
        pkg["editorialNote"] = (
            f"در {_fa_num(len(shown_matches))} مسابقهٔ اخیر {where_fa} مجموعاً {_fa_num(tot_g_p)} گل به ثمر رسید؛ "
            f"نبرد شاخص روز با {feat_res_txt} همراه بود."
        )
        pkg["source"] = "Premier League / Opta FPL" if comp_lbl == "لیگ برتر انگلیس" else "ESPN Soccer API (24H Live)"
        cards.append(pkg)
    for slug, fa_name, en_name in ESPN_SOCCER_LEAGUES:
        if slug in by_league:
            _, _, ms = by_league[slug]
            card = _pack_matchday_card(
                f"live_24h_{slug.replace('.', '_')}",
                fa_name,
                en_name,
                f"نتایج ۲۴ ساعت اخیر • {fa_name}",
                ms[:8],
            )
            if slug == "eng.1":
                card["motm"] = fpl_motm
            cards.append(card)

    _LIVE_CACHE["ts"] = now_ts
    _LIVE_CACHE["items"] = cards
    return list(cards)


def list_all_matchday_results_items(*, include_live: bool = True, force_refresh: bool = False) -> list[dict[str, Any]]:
    presets = load_matchday_results_presets()
    live = fetch_live_matchday_results_items(force_refresh=force_refresh) if include_live else []
    return live + presets
