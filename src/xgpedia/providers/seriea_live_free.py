"""پرووایدر ۱۰۰٪ رایگان داده‌های زندهٔ سری آ ایتالیا (`ita.1` — Serie A) — بدون `requests`.

منابع رایگان و بدون کلید (با ثبت خودکار در موتور یادگیری `APIHealthRouter`):
  - جدول ۲۰تیمی سری آ: `site.api.espn.com/apis/v2/sports/soccer/ita.1/standings`
  - برنامه و نتایج زندهٔ سری آ: `site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard`
"""
from __future__ import annotations

import logging
from typing import Any

from src.xgpedia.providers import espn_league_live
from src.xgpedia.providers.espn_league_live import CACHE_TTL as _CACHE_TTL
from src.xgpedia.providers.espn_league_live import USER_AGENT  # noqa: F401

log = logging.getLogger(__name__)

_SA_CACHE: dict[str, tuple[float, Any]] = {}


def _espn_get_json(url: str, health_key: str, *, force_refresh: bool = False, timeout: float = 6.5) -> dict[str, Any] | None:
    return espn_league_live.get_json(
        url, health_key, cache=_SA_CACHE, ttl=_CACHE_TTL, log=log, label="SerieA",
        force_refresh=force_refresh, timeout=timeout,
    )


def _resolve_seriea_club(name_en: str, tla: str = "") -> tuple[str, str, str]:
    return espn_league_live.resolve_club(name_en, tla, "#38BDF8")


def fetch_seriea_standings(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت جدول زندهٔ سری آ ایتالیا با نام فارسی، کد ۳حرفی، رنگ و آمار کامل."""
    url = "https://site.api.espn.com/apis/v2/sports/soccer/ita.1/standings"
    data = _espn_get_json(url, "seriea:standings", force_refresh=force_refresh)
    return espn_league_live.parse_standings(data, _resolve_seriea_club)


def fetch_seriea_scoreboard(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت مسابقات زنده، اخیر و پیش‌رو سری آ ایتالیا از ESPN."""
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/ita.1/scoreboard"
    data = _espn_get_json(url, "seriea:scoreboard", force_refresh=force_refresh)
    return espn_league_live.parse_scoreboard(data, _resolve_seriea_club)


def build_seriea_matchweek_wrapup(*, force_refresh: bool = False) -> dict[str, Any] | None:
    """ساخت نسخهٔ زندهٔ «خلاصهٔ هفته سری آ ایتالیا» برای کارت matchweek_wrapup."""
    return espn_league_live.build_wrapup(
        fetch_seriea_standings(force_refresh=force_refresh),
        wrapup_id="live_mw_seriea",
        competition="سری آ ایتالیا",
        round_label="خلاصهٔ هفتهٔ سری آ ایتالیا",
        source="ESPN Serie A / XGPedia",
        verdict=lambda leader, top_att, top_def: (
            f"{leader['name']} با {leader['points']} امتیاز صدرنشین سری آ است؛ "
            f"{top_att['name']} با {top_att['gf']} گل زده زهردارترین حمله و {top_def['name']} با تنها {top_def['ga']} گل خورده بهترین خط دفاعی ایتالیا را در اختیار دارند."
        ),
    )
