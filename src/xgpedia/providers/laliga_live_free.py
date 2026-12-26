"""پرووایدر ۱۰۰٪ رایگان داده‌های زندهٔ لالیگا اسپانیا (`esp.1` — La Liga) — بدون `requests`.

منابع رایگان و بدون کلید (با ثبت خودکار در موتور یادگیری `APIHealthRouter`):
  - جدول ۲۰تیمی لالیگا: `site.api.espn.com/apis/v2/sports/soccer/esp.1/standings`
  - برنامه و نتایج زندهٔ لالیگا: `site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard`
"""
from __future__ import annotations

import logging
from typing import Any

from src.xgpedia.providers import espn_league_live
from src.xgpedia.providers.espn_league_live import CACHE_TTL as _CACHE_TTL
from src.xgpedia.providers.espn_league_live import USER_AGENT  # noqa: F401

log = logging.getLogger(__name__)

_LL_CACHE: dict[str, tuple[float, Any]] = {}


def _espn_get_json(url: str, health_key: str, *, force_refresh: bool = False, timeout: float = 6.5) -> dict[str, Any] | None:
    return espn_league_live.get_json(
        url, health_key, cache=_LL_CACHE, ttl=_CACHE_TTL, log=log, label="LaLiga",
        force_refresh=force_refresh, timeout=timeout,
    )


def _resolve_laliga_club(name_en: str, tla: str = "") -> tuple[str, str, str]:
    return espn_league_live.resolve_club(name_en, tla, "#F59E0B")


def fetch_laliga_standings(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت جدول زندهٔ لالیگا اسپانیا با نام فارسی، کد ۳حرفی، رنگ و آمار کامل."""
    url = "https://site.api.espn.com/apis/v2/sports/soccer/esp.1/standings"
    data = _espn_get_json(url, "laliga:standings", force_refresh=force_refresh)
    return espn_league_live.parse_standings(data, _resolve_laliga_club)


def fetch_laliga_scoreboard(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت مسابقات زنده، اخیر و پیش‌رو لالیگا اسپانیا از ESPN."""
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/esp.1/scoreboard"
    data = _espn_get_json(url, "laliga:scoreboard", force_refresh=force_refresh)
    return espn_league_live.parse_scoreboard(data, _resolve_laliga_club)


def build_laliga_matchweek_wrapup(*, force_refresh: bool = False) -> dict[str, Any] | None:
    """ساخت نسخهٔ زندهٔ «خلاصهٔ هفته لالیگا اسپانیا» برای کارت matchweek_wrapup."""
    return espn_league_live.build_wrapup(
        fetch_laliga_standings(force_refresh=force_refresh),
        wrapup_id="live_mw_laliga",
        competition="لالیگا اسپانیا",
        round_label="خلاصهٔ هفتهٔ لالیگا اسپانیا",
        source="ESPN La Liga / XGPedia",
        verdict=lambda leader, top_att, top_def: (
            f"{leader['name']} با {leader['points']} امتیاز صدرنشین لالیگا است؛ "
            f"{top_att['name']} با {top_att['gf']} گل زده بهترین خط حمله و {top_def['name']} با {top_def['ga']} گل خورده مستحکم‌ترین خط دفاعی را دارند."
        ),
    )
