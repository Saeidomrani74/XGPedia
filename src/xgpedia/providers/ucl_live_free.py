"""پرووایدر ۱۰۰٪ رایگان داده‌های زندهٔ لیگ قهرمانان اروپا (UEFA Champions League) — بدون `requests`.

منابع رایگان و بدون کلید (با ثبت خودکار در موتور یادگیری `APIHealthRouter`):
  - جدول ۳۶تیمی مرحلهٔ لیگ چمپیونزلیگ: `site.api.espn.com/apis/v2/sports/soccer/uefa.champions/standings`
  - برنامه و نتایج زندهٔ چمپیونزلیگ: `site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard`
"""
from __future__ import annotations

import logging
from typing import Any

from src.xgpedia.providers import espn_league_live
from src.xgpedia.providers.espn_league_live import CACHE_TTL as _CACHE_TTL
from src.xgpedia.providers.espn_league_live import USER_AGENT  # noqa: F401

log = logging.getLogger(__name__)

_UCL_CACHE: dict[str, tuple[float, Any]] = {}


def _espn_get_json(url: str, health_key: str, *, force_refresh: bool = False, timeout: float = 6.5) -> dict[str, Any] | None:
    return espn_league_live.get_json(
        url, health_key, cache=_UCL_CACHE, ttl=_CACHE_TTL, log=log, label="UCL",
        force_refresh=force_refresh, timeout=timeout,
    )


def _resolve_club_meta(name_en: str, tla: str = "") -> tuple[str, str, str]:
    """برگرداندن `(name_fa, code, color)` برای هر باشگاه چمپیونزلیگ (انگلیسی یا اروپایی)."""
    from src.xgpedia.providers.pl_badges_free import lookup_pl_club
    info = lookup_pl_club(name_en, tla_hint=tla)
    if info:
        return str(info[0]), str(info[1]), str(info[2])
    from src.xgpedia.providers.ucl_badges_free import lookup_ucl_club
    uinfo = lookup_ucl_club(name_en, tla_hint=tla)
    if uinfo:
        return str(uinfo[0]), str(uinfo[1]), str(uinfo[2])
    return name_en, (tla or name_en[:3]).upper()[:3], "#38BDF8"


def fetch_ucl_standings(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت جدول زندهٔ لیگ قهرمانان اروپا با نام فارسی، کد ۳حرفی، رنگ و آمار کامل."""
    url = "https://site.api.espn.com/apis/v2/sports/soccer/uefa.champions/standings"
    data = _espn_get_json(url, "ucl:standings", force_refresh=force_refresh)
    return espn_league_live.parse_standings(data, _resolve_club_meta)


def fetch_ucl_scoreboard(*, force_refresh: bool = False) -> list[dict[str, Any]]:
    """دریافت مسابقات زنده، اخیر و پیش‌رو لیگ قهرمانان اروپا از ESPN."""
    url = "https://site.api.espn.com/apis/site/v2/sports/soccer/uefa.champions/scoreboard"
    data = _espn_get_json(url, "ucl:scoreboard", force_refresh=force_refresh)
    return espn_league_live.parse_scoreboard(data, _resolve_club_meta)


def build_ucl_matchweek_wrapup(*, force_refresh: bool = False) -> dict[str, Any] | None:
    """ساخت نسخهٔ زندهٔ «خلاصهٔ هفته لیگ قهرمانان اروپا (UCL)» برای کارت matchweek_wrapup."""
    return espn_league_live.build_wrapup(
        fetch_ucl_standings(force_refresh=force_refresh),
        wrapup_id="live_mw_ucl",
        competition="لیگ قهرمانان اروپا",
        round_label="خلاصهٔ مرحلهٔ لیگ چمپیونزلیگ",
        source="ESPN UEFA Champions League / XGPedia",
        verdict=lambda leader, top_att, top_def: (
            f"{leader['name']} با {leader['points']} امتیاز صدرنشین مرحلهٔ لیگ چمپیونزلیگ است؛ "
            f"{top_att['name']} با {top_att['gf']} گل زده زهردارترین خط حمله و {top_def['name']} با تنها {top_def['ga']} گل خورده مستحکم‌ترین دفاع را در اختیار دارند."
        ),
    )
