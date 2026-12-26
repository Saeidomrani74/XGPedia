"""پرووایدر ۱۰۰٪ رایگان داده‌های زندهٔ بوندس‌لیگا آلمان (`ger.1` — Bundesliga) — بدون `requests`.

منابع رایگان و بدون کلید (با ثبت خودکار در موتور یادگیری `APIHealthRouter`):
  - جدول ۱۸تیمی بوندس‌لیگا: `site.api.espn.com/apis/v2/sports/soccer/ger.1/standings`
  - برنامه و نتایج زندهٔ بوندس‌لیگا: `site.api.espn.com/apis/site/v2/sports/soccer/ger.1/scoreboard`
"""
from __future__ import annotations

import logging
from typing import Any

from src.xgpedia.providers import espn_league_live
from src.xgpedia.providers.espn_league_live import CACHE_TTL as _CACHE_TTL
from src.xgpedia.providers.espn_league_live import USER_AGENT  # noqa: F401

log = logging.getLogger(__name__)

_BL_CACHE: dict[str, tuple[float, Any]] = {}


def _espn_get_json(url: str, health_key: str, *, force_refresh: bool = False, timeout: float = 6.5) -> dict[str, Any] | None:
    return espn_league_live.get_json(
        url, health_key, cache=_BL_CACHE, ttl=_CACHE_TTL, log=log, label="Bundesliga",
        force_refresh=force_refresh, timeout=timeout,
    )


def _resolve_bundesliga_club(name_en: str, tla: str = "") -> tuple[str, str, str]:
    return espn_league_live.resolve_club(name_en, tla, "#DC052D")


def fetch_bundesliga_standings(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت جدول زندهٔ بوندس‌لیگا آلمان با نام فارسی، کد ۳حرفی، رنگ و آمار کامل."""
    url = "https://site.api.espn.com/apis/v2/sports/soccer/ger.1/standings"
    data = _espn_get_json(url, "bundesliga:standings", force_refresh=force_refresh)
    return espn_league_live.parse_standings(data, _resolve_bundesliga_club)


def fetch_bundesliga_scoreboard(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت مسابقات زنده، اخیر و پیش‌رو بوندس‌لیگا آلمان از ESPN."""
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/ger.1/scoreboard"
    data = _espn_get_json(url, "bundesliga:scoreboard", force_refresh=force_refresh)
    return espn_league_live.parse_scoreboard(data, _resolve_bundesliga_club)


def build_bundesliga_matchweek_wrapup(*, force_refresh: bool = False) -> dict[str, Any] | None:
    """ساخت نسخهٔ زندهٔ «خلاصهٔ هفته بوندس‌لیگا آلمان» برای کارت matchweek_wrapup."""
    return espn_league_live.build_wrapup(
        fetch_bundesliga_standings(force_refresh=force_refresh),
        wrapup_id="live_mw_bundesliga",
        competition="بوندس‌لیگا آلمان",
        round_label="خلاصهٔ هفتهٔ بوندس‌لیگا آلمان",
        source="ESPN Bundesliga / XGPedia",
        verdict=lambda leader, top_att, top_def: (
            f"{leader['name']} با {leader['points']} امتیاز صدرنشین بوندس‌لیگا است؛ "
            f"{top_att['name']} با {top_att['gf']} گل زده بهترین خط حمله و {top_def['name']} با {top_def['ga']} گل خورده مستحکم‌ترین خط دفاعی آلمان را دارند."
        ),
    )
