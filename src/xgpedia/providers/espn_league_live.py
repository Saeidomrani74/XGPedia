"""منطق مشترک پنج ارائه‌دهندهٔ زندهٔ لیگ از ESPN (ARCH-04) — بدون `requests`.

هر ماژول `*_live_free.py` کش، لاگر، نگاشت باشگاه و متن‌های فارسی خودش را نگه می‌دارد
و دریافت و پارس را از اینجا می‌گیرد. خروجی با `tests/fixtures/arch04/expected.json` قفل است.
"""
from __future__ import annotations

import json
import logging
import time
import urllib.request
from typing import Any, Callable

from src.xgpedia.core import api_health

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
CACHE_TTL = 300.0

ClubResolver = Callable[[str, str], "tuple[str, str, str]"]


def get_json(
    url: str,
    health_key: str,
    *,
    cache: dict[str, tuple[float, Any]],
    ttl: float,
    log: logging.Logger,
    label: str,
    force_refresh: bool,
    timeout: float,
) -> dict[str, Any] | None:
    now = time.time()
    if not force_refresh and url in cache and (now - cache[url][0]) < ttl:
        return cache[url][1]
    if api_health.is_cooling(health_key):
        return None
    t0 = time.perf_counter()
    try:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            data = json.loads(resp.read(900_000).decode("utf-8", errors="replace"))
        api_health.record_success(health_key, (time.perf_counter() - t0) * 1000.0)
        cache[url] = (now, data)
        return data
    except Exception as e:
        api_health.record_failure(health_key, f"{type(e).__name__}: {e}", base_cooldown=120.0)
        log.warning("%s ESPN fetch failed (%s): %s", label, health_key, e)
        return None


def resolve_club(name_en: str, tla: str, fallback_color: str) -> tuple[str, str, str]:
    """`(نام فارسی، کد ۳حرفی، رنگ)` از دیکشنری باشگاه‌های اروپایی."""
    from src.xgpedia.providers.ucl_badges_free import lookup_ucl_club

    info = lookup_ucl_club(name_en, tla_hint=tla)
    if info:
        return str(info[0]), str(info[1]), str(info[2])
    return name_en, (tla or name_en[:3]).upper()[:3], fallback_color


def _int_or_none(value: Any) -> int | None:
    """عدد ESPN (۳۰.۰ یا "2")؛ نبوده یا نامعتبر `None` است نه صفر (D205)."""
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None


def _desc(value: int | None) -> tuple[bool, int]:
    return (value is None, -(value or 0))


def parse_standings(data: Any, resolve: ClubResolver) -> list[dict[str, Any]]:
    """ردیف‌های جدول؛ فقط نخستین گروه دارای داده خوانده می‌شود."""
    if not isinstance(data, dict):
        return []
    entries = []
    for ch in (data.get("children") or [data]):
        st = (ch.get("standings") or {}).get("entries") or []
        if st:
            entries = st
            break
    rows: list[dict[str, Any]] = []
    for idx, ent in enumerate(entries, 1):
        team = ent.get("team") or {}
        nm_en = str(team.get("displayName") or team.get("name") or "")
        tla_raw = str(team.get("abbreviation") or "")
        nm_fa, code, col = resolve(nm_en, tla_raw)
        stats_map = {str(s.get("name") or ""): s.get("value") for s in (ent.get("stats") or []) if isinstance(s, dict)}
        pts = _int_or_none(stats_map.get("points"))
        mp = _int_or_none(stats_map.get("gamesPlayed"))
        won = _int_or_none(stats_map.get("wins"))
        drw = _int_or_none(stats_map.get("ties"))
        lst = _int_or_none(stats_map.get("losses"))
        gf = _int_or_none(stats_map.get("pointsFor"))
        ga = _int_or_none(stats_map.get("pointsAgainst"))
        gd = _int_or_none(stats_map.get("pointDifferential"))
        if gd is None and gf is not None and ga is not None:
            gd = gf - ga
        rank = _int_or_none(stats_map.get("rank")) or idx
        rows.append({
            "rank": rank,
            "name": nm_fa,
            "name_en": nm_en,
            "code": code,
            "color": col,
            "played": mp,
            "won": won,
            "drawn": drw,
            "lost": lst,
            "gf": gf,
            "ga": ga,
            "gd": gd,
            "points": pts,
        })
    rows.sort(key=lambda r: (r["rank"], _desc(r["points"]), _desc(r["gd"])))
    return rows


def parse_scoreboard(data: Any, resolve: ClubResolver) -> list[dict[str, Any]]:
    if not isinstance(data, dict):
        return []
    matches: list[dict[str, Any]] = []
    for ev in (data.get("events") or []):
        comps = ev.get("competitions") or []
        if not comps:
            continue
        c0 = comps[0]
        competitors = c0.get("competitors") or []
        h_raw = next((x for x in competitors if x.get("homeAway") == "home"), None)
        a_raw = next((x for x in competitors if x.get("homeAway") == "away"), None)
        if not h_raw or not a_raw:
            continue
        ht = h_raw.get("team") or {}
        at = a_raw.get("team") or {}
        h_fa, h_cd, h_col = resolve(str(ht.get("displayName") or ""), str(ht.get("abbreviation") or ""))
        a_fa, a_cd, a_col = resolve(str(at.get("displayName") or ""), str(at.get("abbreviation") or ""))
        st_type = ((ev.get("status") or {}).get("type") or {})
        # ESPN برای بازی شروع‌نشده "0" می‌فرستد؛ آن نتیجه نیست.
        not_started = str(st_type.get("state") or "").lower() == "pre"
        h_score = None if not_started else _int_or_none(h_raw.get("score"))
        a_score = None if not_started else _int_or_none(a_raw.get("score"))
        matches.append({
            "id": str(ev.get("id") or f"{h_cd}_{a_cd}"),
            "date": str(ev.get("date") or ""),
            "completed": bool(st_type.get("completed")),
            "status_desc": str(st_type.get("shortDetail") or st_type.get("description") or ""),
            "home": {"name": h_fa, "name_en": str(ht.get("displayName") or ""), "code": h_cd, "color": h_col, "score": h_score},
            "away": {"name": a_fa, "name_en": str(at.get("displayName") or ""), "code": a_cd, "color": a_col, "score": a_score},
        })
    return matches


def build_wrapup(
    rows: list[dict[str, Any]],
    *,
    wrapup_id: str,
    competition: str,
    round_label: str,
    source: str,
    verdict: Callable[[dict[str, Any], dict[str, Any], dict[str, Any]], str],
) -> dict[str, Any] | None:
    """دادهٔ کارت `matchweek_wrapup`؛ با کمتر از ۶ ردیف یا جدول ناقص `None`."""
    needed = ("points", "played", "gf", "ga", "gd")
    # «بهترین خط حمله/دفاع» ادعایی دربارهٔ کل جدول است؛ با ردیف ناقص قابل اثبات نیست (D205).
    if len(rows) < 6 or any(r[key] is None for r in rows for key in needed):
        return None
    top_att = max(rows, key=lambda r: (r["gf"], r["gd"]))
    top_def = min(rows, key=lambda r: (r["ga"], -r["points"]))
    leader = rows[0]
    form_rows = []
    for r in rows[:10]:
        mp = max(1, r["played"])
        ppg = round(r["points"] / mp, 2)
        form_rows.append({
            "rank": r["rank"],
            "name": r["name"],
            "code": r["code"],
            "color": r["color"],
            "points": r["points"],
            "played": r["played"],
            "gd": r["gd"],
            "gf": r["gf"],
            "ga": r["ga"],
            "form_pts": min(15, round(ppg * 5)),
            "ppg": ppg,
            "form_delta": 0,
        })
    return {
        "id": wrapup_id,
        "is_live": True,
        "competition": competition,
        "round": round_label,
        "source": source,
        "editorialVerdict": verdict(leader, top_att, top_def),
        "bestAttack": {"team": top_att["name"], "code": top_att["code"], "val": f"{top_att['gf']} گل", "sub": f"در {top_att['played']} بازی"},
        "bestDefense": {"team": top_def["name"], "code": top_def["code"], "val": f"{top_def['ga']} گل خورده", "sub": f"تفاضل {top_def['gd']:+d}"},
        "rows": form_rows,
    }
