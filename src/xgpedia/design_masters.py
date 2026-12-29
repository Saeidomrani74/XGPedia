"""ابزار تولید خودکار فایل‌های HTML طراحی مرجع (Design Masters) از روی پوستهٔ واحد XGPedia.

این اسکریپت برای هر کارت مهاجرت‌یافته به `unified_shell.py`، یک فایل HTML مستقل،
۱۰۰٪ آفلاین و ۱:۱ منطبق با خروجی واقعی ربات در پوشهٔ `design_masters/` می‌سازد
و پیش از ذخیره، گیت `check_design_system_compliance` و `check_offline_html` را روی آن اجرا می‌کند.

اجرا:
  python tools/export_design_masters.py
  python tools/export_design_masters.py --cards pre_match,post_match --all-formats
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Callable

from src.xgpedia.config import ROOT
from src.xgpedia.render.card_kit.design_tokens import (  # noqa: E402
    DESIGN_SYSTEM_VERSION,
    FORMATS,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import check_offline_html  # noqa: E402
from src.xgpedia.core.atomic_io import write_text_atomic


def _showcase_pre_match_facts() -> dict[str, Any]:
    """دادهٔ استاندارد مرجع برای کارت `pre_match` با پوشش کامل ماژول‌های اصلی."""
    return {
        "fixture_id": "master:pre_match",
        "competition": {"name": "Premier League", "season": "2026-27"},
        "matchday": 14,
        "round": "هفته ۱۴ • پیش‌بازی آماری",
        "stadium": "ورزشگاه امارات",
        "broadcast": "پخش زنده: شبکه ورزش",
        "kickoff_utc": "2026-11-29T16:30:00Z",
        "source": {"provider": "Opta / XGPedia Analytics"},
        "market_odds": {"home": 1.88, "draw": 3.70, "away": 4.10, "over25": 1.78, "btts": 1.72},
        "home": {
            "name_fa": "آرسنال",
            "name_en": "Arsenal",
            "sub": "میکل آرتتا",
            "xg_for_avg": {"value": 2.04, "n": 10},
            "xg_against_avg": {"value": 0.78, "n": 10},
            "sot_avg": {"value": 6.4, "n": 10},
            "xg_series": [1.7, 2.3, 1.5, 2.1, 1.9, 2.4, 1.8, 2.0, 2.2, 2.5],
            "recent_form": {"sequence": "WWDWW", "n": 5},
            "radar": [89, 86, 82, 91, 88, 94],
            "kp": {"name": "بوکایو ساکا", "pos": "وینگر راست", "s1": "0.94 xG+xA", "s2": "3.4 پاس کلیدی"},
        },
        "away": {
            "name_fa": "چلسی",
            "name_en": "Chelsea",
            "sub": "انزو مارسکا",
            "xg_for_avg": {"value": 1.68, "n": 10},
            "xg_against_avg": {"value": 1.09, "n": 10},
            "sot_avg": {"value": 5.6, "n": 10},
            "xg_series": [1.4, 1.9, 1.2, 1.8, 2.0, 1.5, 1.7, 1.6, 1.9, 1.8],
            "recent_form": {"sequence": "WDWLW", "n": 5},
            "radar": [81, 84, 79, 76, 83, 85],
            "kp": {"name": "کول پالمر", "pos": "هافبک هجومی", "s1": "0.98 xG+xA", "s2": "3.1 پاس کلیدی"},
        },
    }


def _showcase_post_match_facts() -> dict[str, Any]:
    """دادهٔ استاندارد مرجع برای کارت `post_match` با پوشش کامل ماژول‌های پس‌ازبازی."""
    base = _showcase_pre_match_facts()
    base["fixture_id"] = "master:post_match"
    base["round"] = "هفته ۱۴ • گزارش آماری پس از بازی"
    base["result"] = {"home_goals": 2, "away_goals": 1}
    base["home"]["scorersText"] = "ساکا ۲۸'، هاورتز ۶۷'"
    base["away"]["scorersText"] = "پالمر ۵۱'"
    base["home"]["match_stats"] = {
        "expected_goals": {"value": 2.18},
        "possession": {"value": 56},
        "total_shots": {"value": 15},
        "shots_on_target": {"value": 7},
        "big_chances": {"value": 4},
        "corner_kicks": {"value": 6},
    }
    base["away"]["match_stats"] = {
        "expected_goals": {"value": 1.14},
        "possession": {"value": 44},
        "total_shots": {"value": 9},
        "shots_on_target": {"value": 4},
        "big_chances": {"value": 2},
        "corner_kicks": {"value": 3},
    }
    base["home"]["gk"] = {"name": "داوید رایا", "saves": 3, "psxg": 1.35, "ga": 1}
    base["away"]["gk"] = {"name": "روبرت سانچز", "saves": 5, "psxg": 2.42, "ga": 2}
    base["momentum"] = [18, 26, -12, 34, 42, 15, -28, -36, -14, 22, 46, 38, 19, -10, 24, 16, 12, 28]
    base["topPlayers"] = [
        {"name": "بوکایو ساکا", "side": "home", "stat": "۱ گل • ۴ پاس کلیدی", "rating": 8.7},
        {"name": "کای هاورتز", "side": "home", "stat": "۱ گل • ۰.۷۸ xG", "rating": 8.2},
        {"name": "کول پالمر", "side": "away", "stat": "۱ گل • ۳ شوت", "rating": 8.0},
        {"name": "دکلان رایس", "side": "home", "stat": "۹۲٪ پاس • ۵ توپ‌گیری", "rating": 7.9},
        {"name": "مویسس کایسدو", "side": "away", "stat": "۶ تکل موفق", "rating": 7.6},
    ]
    base["motm"] = {
        "side": "home",
        "name": "بوکایو ساکا",
        "pos": "وینگر راست",
        "number": 7,
        "rating": 8.7,
        "chips": [
            {"label": "گل / پاس گل", "val": "۱ / ۱"},
            {"label": "امید گل (xG)", "val": "0.64"},
            {"label": "پاس کلیدی", "val": "۴"},
        ],
        "runnerUp": {"side": "away", "name": "کول پالمر", "stat": "۱ گل • ۳ خلق موقعیت", "rating": 8.0},
    }
    return base


def _showcase_draft(title: str) -> dict[str, Any]:
    return {
        "status": "ok",
        "title": title,
        "bullets": ["آرسنال با برتری امید گل وارد دربی لندن می‌شود.", "میانگین xG میزبان در ۱۰ بازی اخیر ۲.۰۴ بوده است."],
        "caption": "تحلیل آماری دربی لندن بر پایهٔ داده‌های واقعی فصل.",
        "source_note": "XGPedia Design Master",
        "uncertainties": [],
    }


def _render_master_pre_match(fmt: str) -> str:
    from src.xgpedia.render.cards import render_preview_html

    return render_preview_html(_showcase_draft("دربی لندن در امارات"), _showcase_pre_match_facts(), fmt=fmt)


def _render_master_post_match(fmt: str) -> str:
    from src.xgpedia.render.post_match_cards import render_post_match_html

    return render_post_match_html(_showcase_draft("برد شایسته آرسنال در دربی لندن"), _showcase_post_match_facts(), fmt=fmt)


def _render_master_standings(fmt: str) -> str:
    from src.xgpedia.providers.standings_free import load_standings_presets
    from src.xgpedia.render.card_kit.standings_card import render_standings_html

    item = dict(load_standings_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_standings"
    return render_standings_html(item, fmt=fmt)


def _render_master_form_power(fmt: str) -> str:
    from src.xgpedia.providers.form_power_free import load_form_power_presets
    from src.xgpedia.render.card_kit.form_power_card import render_form_power_html

    item = dict(load_form_power_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_form_power"
    return render_form_power_html(item, fmt=fmt)


def _render_master_top_scorers(fmt: str) -> str:
    from src.xgpedia.render.card_kit.top_scorers_card import render_top_scorers_html

    raw = json.loads((ROOT / "config" / "top_scorers_presets.json").read_text(encoding="utf-8"))
    items = raw.get("items") if isinstance(raw, dict) else raw
    item = dict(items[0])
    item["is_preset"] = False
    item["id"] = "master_top_scorers"
    return render_top_scorers_html(item, fmt=fmt)


def _render_master_matchday_results(fmt: str) -> str:
    from src.xgpedia.providers.matchday_results_free import load_matchday_results_presets
    from src.xgpedia.render.card_kit.matchday_results_card import render_matchday_results_html

    item = dict(load_matchday_results_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_matchday_results"
    return render_matchday_results_html(item, fmt=fmt)


def _render_master_live_ticker(fmt: str) -> str:
    from src.xgpedia.providers.live_ticker_free import load_live_ticker_presets
    from src.xgpedia.render.card_kit.live_ticker_card import render_live_ticker_html

    item = dict(load_live_ticker_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_live_ticker"
    return render_live_ticker_html(item, fmt=fmt)


def _render_master_shotmap_xg(fmt: str) -> str:
    from src.xgpedia.providers.shotmap_xg_free import load_shotmap_xg_presets
    from src.xgpedia.render.card_kit.shotmap_xg_card import render_shotmap_xg_html

    item = dict(load_shotmap_xg_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_shotmap_xg"
    return render_shotmap_xg_html(item, fmt=fmt)


def _render_master_lineup_injuries(fmt: str) -> str:
    from src.xgpedia.providers.lineup_injuries_free import load_lineup_injuries_presets
    from src.xgpedia.render.card_kit.lineup_injuries_card import render_lineup_injuries_html

    item = dict(load_lineup_injuries_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_lineup_injuries"
    return render_lineup_injuries_html(item, fmt=fmt)


def _render_master_matchweek_wrapup(fmt: str) -> str:
    from src.xgpedia.providers.matchweek_wrapup_free import load_matchweek_wrapup_presets
    from src.xgpedia.render.card_kit.matchweek_wrapup_card import render_matchweek_wrapup_html

    item = dict(load_matchweek_wrapup_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_matchweek_wrapup"
    return render_matchweek_wrapup_html(item, fmt=fmt)


def _render_master_player_card(fmt: str) -> str:
    from src.xgpedia.providers.player_profile_free import load_player_profile_presets
    from src.xgpedia.render.card_kit.player_card import render_player_html

    item = dict(load_player_profile_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_player_card"
    return render_player_html(item, fmt=fmt)


def _render_master_player_fc27(fmt: str) -> str:
    from src.xgpedia.render.card_kit.player_fc27_card import render_player_fc27_html

    raw = json.loads((ROOT / "config" / "player_fc27_presets.json").read_text(encoding="utf-8"))
    items = raw.get("items") if isinstance(raw, dict) else raw
    item = dict(items[0])
    item["is_preset"] = False
    item["id"] = "master_player_fc27"
    return render_player_fc27_html(item, fmt=fmt)


def _render_master_h2h_players(fmt: str) -> str:
    from src.xgpedia.providers.h2h_players_free import load_h2h_players_presets
    from src.xgpedia.render.card_kit.h2h_players_card import render_h2h_players_html

    item = dict(load_h2h_players_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_h2h_players"
    return render_h2h_players_html(item, fmt=fmt)


def _render_master_h2h_teams(fmt: str) -> str:
    from src.xgpedia.providers.h2h_teams_free import load_h2h_teams_presets
    from src.xgpedia.render.card_kit.h2h_teams_card import render_h2h_teams_html

    item = dict(load_h2h_teams_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_h2h_teams"
    return render_h2h_teams_html(item, fmt=fmt)


def _render_master_players_rating(fmt: str) -> str:
    from src.xgpedia.providers.players_rating_free import load_players_rating_presets
    from src.xgpedia.render.card_kit.players_rating_card import render_players_rating_html

    item = dict(load_players_rating_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_players_rating"
    return render_players_rating_html(item, fmt=fmt)


def _render_master_value_radar(fmt: str) -> str:
    from src.xgpedia.providers.value_radar_free import load_value_radar_presets
    from src.xgpedia.render.card_kit.value_radar_card import render_value_radar_html

    item = dict(load_value_radar_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_value_radar"
    return render_value_radar_html(item, fmt=fmt)


# D217: مرجع طراحی فقط جای‌نگهدار است؛ نه نام واقعی، نه عدد
_TRANSFER_MASTER_ITEM: dict[str, Any] = {
    "id": "master_transfer_radar",
    "window": "پنجرهٔ نقل‌وانتقالات",
    "source": "نام منبع",
    "status": "radar",
    "stage": 2,
    "lang": "fa",
    "player": {"name": "نام بازیکن"},
    "from": {"name": "باشگاه مبدأ", "code": "FRM"},
    "to": {"name": "باشگاه مقصد", "code": "DST"},
    "finance": {},
    "credibility": {"sources": [{"name": "نام منبع", "outlet": "نام رسانه"}]},
    "verdict": {
        "title": "تیتر تحلیل",
        "body": "متن جمع‌بندی تحریریه در این بخش قرار می‌گیرد.",
        "tag": "نکتهٔ کلیدی",
    },
}


def _render_master_transfer_radar(fmt: str) -> str:
    from src.xgpedia.render.card_kit.transfer_radar_card import render_transfer_radar_html

    item = dict(_TRANSFER_MASTER_ITEM)
    return render_transfer_radar_html(item, fmt=fmt)


def _render_master_injury_lab(fmt: str) -> str:
    from src.xgpedia.providers.injury_free import load_injury_presets
    from src.xgpedia.render.card_kit.injury_card import render_injury_html

    item = dict(load_injury_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_injury_lab"
    return render_injury_html(item, fmt=fmt)


def _render_master_news(fmt: str) -> str:
    from src.xgpedia.providers.breaking_news_free import load_news_presets
    from src.xgpedia.render.card_kit.news_card import render_news_html

    item = dict(load_news_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_news"
    return render_news_html(item, fmt=fmt)


def _render_master_quote(fmt: str) -> str:
    from src.xgpedia.providers.quote_free import load_quote_presets
    from src.xgpedia.render.card_kit.quote_card import render_quote_html

    item = dict(load_quote_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_quote"
    return render_quote_html(item, fmt=fmt)


def _render_master_debate(fmt: str) -> str:
    from src.xgpedia.providers.debate_free import load_debate_presets
    from src.xgpedia.render.card_kit.debate_card import render_debate_html

    item = dict(load_debate_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_debate"
    return render_debate_html(item, fmt=fmt)


def _render_master_number_of_day(fmt: str) -> str:
    from src.xgpedia.providers.number_of_day_free import load_number_of_day_presets
    from src.xgpedia.render.card_kit.number_of_day_card import render_number_of_day_html

    item = dict(load_number_of_day_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_number_of_day"
    return render_number_of_day_html(item, fmt=fmt)


def _render_master_on_this_day(fmt: str) -> str:
    from src.xgpedia.providers.on_this_day_free import load_archive_presets
    from src.xgpedia.render.card_kit.on_this_day_card import render_on_this_day_html

    item = dict(load_archive_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_on_this_day"
    return render_on_this_day_html(item, fmt=fmt)


def _render_master_birthday(fmt: str) -> str:
    from src.xgpedia.providers.birthday_free import load_birthday_presets
    from src.xgpedia.render.card_kit.birthday_card import render_birthday_html

    item = dict(load_birthday_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_birthday"
    return render_birthday_html(item, fmt=fmt)


def _render_master_this_or_that(fmt: str) -> str:
    from src.xgpedia.providers.this_or_that_free import load_this_or_that_presets
    from src.xgpedia.render.card_kit.this_or_that_card import render_this_or_that_html

    item = dict(load_this_or_that_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_this_or_that"
    return render_this_or_that_html(item, fmt=fmt)



def _render_master_special_poster(fmt: str) -> str:
    from src.xgpedia.render.card_kit.special_poster_card import (
        load_special_poster_presets,
        render_special_poster_html,
    )

    item = dict(load_special_poster_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_special_poster"
    return render_special_poster_html(item, fmt=fmt)


# رجیستری مرکزی کل ۲۶ کارت مهاجرت‌یافته به دیزاین‌سیستم واحد (فاز ۰ + موج ۱ تا ۶ = ۲۵/۲۵)
MASTER_EXPORTERS: dict[str, Callable[[str], str]] = {
    "pre_match": _render_master_pre_match,
    "post_match": _render_master_post_match,
    "standings": _render_master_standings,
    "form_power": _render_master_form_power,
    "top_scorers": _render_master_top_scorers,
    "matchday_results": _render_master_matchday_results,
    "live_ticker": _render_master_live_ticker,
    "shotmap_xg": _render_master_shotmap_xg,
    "lineup_injuries": _render_master_lineup_injuries,
    "matchweek_wrapup": _render_master_matchweek_wrapup,
    "player_card": _render_master_player_card,
    "player_fc27": _render_master_player_fc27,
    "h2h_players": _render_master_h2h_players,
    "h2h_teams": _render_master_h2h_teams,
    "players_rating": _render_master_players_rating,
    "value_radar": _render_master_value_radar,
    "transfer_radar": _render_master_transfer_radar,
    "injury_lab": _render_master_injury_lab,
    "news": _render_master_news,
    "quote": _render_master_quote,
    "debate": _render_master_debate,
    "number_of_day": _render_master_number_of_day,
    "on_this_day": _render_master_on_this_day,
    "birthday": _render_master_birthday,
    "this_or_that": _render_master_this_or_that,
    "special_poster": _render_master_special_poster,
}


def _preset_label(item: dict[str, Any], idx: int) -> str:
    for k in ("title", "label", "nameFa", "name", "competition", "speaker", "headline", "question"):
        v = item.get(k)
        if isinstance(v, str) and v.strip():
            return f"{idx + 1}. {v.strip()[:28]}"
        if isinstance(v, dict) and v.get("name"):
            return f"{idx + 1}. {str(v['name']).strip()[:28]}"
    h = (item.get("home") or {}).get("name") if isinstance(item.get("home"), dict) else ""
    a = (item.get("away") or {}).get("name") if isinstance(item.get("away"), dict) else ""
    if h and a:
        return f"{idx + 1}. {h} × {a}"[:30]
    return f"پریست {idx + 1}"


def _build_showcase_variants(card_id: str, default_html_4x5: str) -> tuple[list[dict[str, Any]], int, int, int]:
    """تولید تمام پریست‌ها، اسلایدها/سبک‌ها و ۳ فرمت هر کارت برای ویوئر تعاملی `design_masters/*.html`."""
    variants: list[dict[str, Any]] = []
    presets_cnt = 1
    slides_cnt = 0

    def _add(vid: str, group: str, label: str, fmt: str, html_str: str) -> None:
        variants.append({"id": vid, "group": group, "label": label, "fmt": fmt, "html": html_str})

    def _prep(raw: dict[str, Any], idx: int) -> dict[str, Any]:
        it = dict(raw)
        it["is_preset"] = False
        it["id"] = f"master_{card_id}_{idx}"
        return it

    # Load all presets + slide/mode/layout renderers per card family
    if card_id == "on_this_day":
        from src.xgpedia.providers.on_this_day_free import load_archive_presets
        from src.xgpedia.render.card_kit.on_this_day_card import OTD_SLIDES, OTD_THEMES, render_on_this_day_html

        ps = load_archive_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_on_this_day_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for sid, sfa, _ in OTD_SLIDES:
            _add(f"s_{sid}", "slide", sfa, "4:5", render_on_this_day_html(p0, slide=sid, fmt="4:5"))
            slides_cnt += 1
        for tid, tmeta in OTD_THEMES.items():
            if tid != "core":
                _add(f"t_{tid}", "slide", f"تم: {tmeta['label_fa']}", "4:5", render_on_this_day_html(p0, slide="cover", theme=tid, fmt="4:5"))
                slides_cnt += 1
    elif card_id == "birthday":
        from src.xgpedia.providers.birthday_free import load_birthday_presets
        from src.xgpedia.render.card_kit.birthday_card import BIRTHDAY_MODES, render_birthday_html

        ps = load_birthday_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_birthday_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for mid, mfa, _ in BIRTHDAY_MODES:
            _add(f"m_{mid}", "slide", mfa, "4:5", render_birthday_html(p0, mode=mid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "this_or_that":
        from src.xgpedia.providers.this_or_that_free import load_this_or_that_presets
        from src.xgpedia.render.card_kit.this_or_that_card import TOT_LAYOUTS, render_this_or_that_html

        ps = load_this_or_that_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_this_or_that_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for lid, lfa, _ in TOT_LAYOUTS:
            _add(f"l_{lid}", "slide", lfa, "4:5", render_this_or_that_html(p0, layout=lid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "quote":
        from src.xgpedia.providers.quote_free import load_quote_presets
        from src.xgpedia.render.card_kit.quote_card import QUOTE_SLIDES, render_quote_html

        ps = load_quote_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_quote_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for sid, sfa, _ in QUOTE_SLIDES:
            _add(f"s_{sid}", "slide", sfa, "4:5", render_quote_html(p0, slide=sid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "debate":
        from src.xgpedia.providers.debate_free import load_debate_presets
        from src.xgpedia.render.card_kit.debate_card import DEBATE_SLIDES, render_debate_html

        ps = load_debate_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_debate_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for sid, sfa, _ in DEBATE_SLIDES:
            _add(f"s_{sid}", "slide", sfa, "4:5", render_debate_html(p0, slide=sid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "number_of_day":
        from src.xgpedia.providers.number_of_day_free import load_number_of_day_presets
        from src.xgpedia.render.card_kit.number_of_day_card import NOD_SLIDES, render_number_of_day_html

        ps = load_number_of_day_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_number_of_day_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for sid, sfa, _ in NOD_SLIDES:
            _add(f"s_{sid}", "slide", sfa, "4:5", render_number_of_day_html(p0, slide=sid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "news":
        from src.xgpedia.providers.breaking_news_free import load_news_presets
        from src.xgpedia.render.card_kit.news_card import NEWS_LAYOUTS, render_news_html

        ps = load_news_presets()
        presets_cnt = len(ps)
        for i, p in enumerate(ps):
            _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else render_news_html(_prep(p, i), fmt="4:5"))
        p0 = _prep(ps[0], 0)
        for lid, lfa, *_ in NEWS_LAYOUTS:
            _add(f"l_{lid}", "slide", lfa, "4:5", render_news_html(p0, layout=lid, fmt="4:5"))
            slides_cnt += 1
    elif card_id == "special_poster":
        from src.xgpedia.render.card_kit.special_poster_card import (
            load_special_poster_presets,
            render_special_poster_html,
        )

        ps = load_special_poster_presets()
        presets_cnt = max(1, len(ps))
        for i, p in enumerate(ps):
            _add(
                f"p{i}",
                "preset",
                _preset_label(p, i),
                "4:5",
                default_html_4x5 if i == 0 else render_special_poster_html(_prep(p, i), fmt="4:5"),
            )
        p0 = _prep(ps[0], 0)
        for sb_id, sb_lbl, is_mono in (
            ("main", "برند اصلی (XGPedia)", False),
            ("mono", "تک‌رنگ (brand_mono)", True),
            ("light", "زیربرند Light", False),
            ("iran", "زیربرند Iran", False),
        ):
            _add(
                f"sb_{sb_id}",
                "slide",
                sb_lbl,
                "4:5",
                render_special_poster_html(p0, fmt="4:5", subbrand=sb_id, brand_mono=is_mono),
            )
            slides_cnt += 1
    else:
        # All 18 modular cards: load ALL presets from their respective loader
        preset_loaders: dict[str, tuple[str, str, str, str]] = {
            "standings": ("src.xgpedia.providers.standings_free", "load_standings_presets", "src.xgpedia.render.card_kit.standings_card", "render_standings_html"),
            "form_power": ("src.xgpedia.providers.form_power_free", "load_form_power_presets", "src.xgpedia.render.card_kit.form_power_card", "render_form_power_html"),
            "top_scorers": ("src.xgpedia.providers.top_scorers_free", "load_top_scorers_presets", "src.xgpedia.render.card_kit.top_scorers_card", "render_top_scorers_html"),
            "matchday_results": ("src.xgpedia.providers.matchday_results_free", "load_matchday_results_presets", "src.xgpedia.render.card_kit.matchday_results_card", "render_matchday_results_html"),
            "live_ticker": ("src.xgpedia.providers.live_ticker_free", "load_live_ticker_presets", "src.xgpedia.render.card_kit.live_ticker_card", "render_live_ticker_html"),
            "shotmap_xg": ("src.xgpedia.providers.shotmap_xg_free", "load_shotmap_xg_presets", "src.xgpedia.render.card_kit.shotmap_xg_card", "render_shotmap_xg_html"),
            "lineup_injuries": ("src.xgpedia.providers.lineup_injuries_free", "load_lineup_injuries_presets", "src.xgpedia.render.card_kit.lineup_injuries_card", "render_lineup_injuries_html"),
            "matchweek_wrapup": ("src.xgpedia.providers.matchweek_wrapup_free", "load_matchweek_wrapup_presets", "src.xgpedia.render.card_kit.matchweek_wrapup_card", "render_matchweek_wrapup_html"),
            "player_card": ("src.xgpedia.providers.player_profile_free", "load_player_profile_presets", "src.xgpedia.render.card_kit.player_card", "render_player_html"),
            "player_fc27": ("src.xgpedia.providers.player_fc27_free", "load_player_fc27_presets", "src.xgpedia.render.card_kit.player_fc27_card", "render_player_fc27_html"),
            "h2h_players": ("src.xgpedia.providers.h2h_players_free", "load_h2h_players_presets", "src.xgpedia.render.card_kit.h2h_players_card", "render_h2h_players_html"),
            "h2h_teams": ("src.xgpedia.providers.h2h_teams_free", "load_h2h_teams_presets", "src.xgpedia.render.card_kit.h2h_teams_card", "render_h2h_teams_html"),
            "players_rating": ("src.xgpedia.providers.players_rating_free", "load_players_rating_presets", "src.xgpedia.render.card_kit.players_rating_card", "render_players_rating_html"),
            "value_radar": ("src.xgpedia.providers.value_radar_free", "load_value_radar_presets", "src.xgpedia.render.card_kit.value_radar_card", "render_value_radar_html"),
            "transfer_radar": ("src.xgpedia.providers.transfer_radar_free", "load_transfer_presets", "src.xgpedia.render.card_kit.transfer_radar_card", "render_transfer_radar_html"),
            "injury_lab": ("src.xgpedia.providers.injury_free", "load_injury_presets", "src.xgpedia.render.card_kit.injury_card", "render_injury_html"),
        }
        spec = preset_loaders.get(card_id)
        if spec:
            import importlib

            pmod = importlib.import_module(spec[0])
            rmod = importlib.import_module(spec[2])
            ps = getattr(pmod, spec[1])()
            rfn = getattr(rmod, spec[3])
            presets_cnt = max(1, len(ps))
            for i, p in enumerate(ps):
                _add(f"p{i}", "preset", _preset_label(p, i), "4:5", default_html_4x5 if i == 0 else rfn(_prep(p, i), fmt="4:5"))
            if not ps:
                _add("p0", "preset", "۱. جای‌نگهدار", "4:5", default_html_4x5)
        else:
            _add("p0", "preset", "۱. نمونهٔ اصلی", "4:5", default_html_4x5)

    # Always include all 3 formats (4:5, 9:16, 16:9) for preset 0
    renderer = MASTER_EXPORTERS[card_id]
    _add("fmt_4x5", "format", "4:5 فید (1080×1350)", "4:5", default_html_4x5)
    _add("fmt_9x16", "format", "9:16 استوری (1080×1920)", "9:16", renderer("9:16"))
    _add("fmt_16x9", "format", "16:9 عریض (1920×1080)", "16:9", renderer("16:9"))
    return variants, presets_cnt, slides_cnt, 3


def export_design_masters(
    out_dir: Path | None = None,
    *,
    cards: list[str] | None = None,
    formats: list[str] | None = None,
    strict: bool = True,
    interactive: bool = True,
    asset_mode: str = "shared",
) -> dict[str, Any]:
    """تولید فایل‌های HTML طراحی مرجع (حالت تعاملی چندپریست/چنداسلاید با دارایی مشترک سبک یا تک‌فایلی)."""
    from src.xgpedia.render.card_kit.design_tokens import get_cached_font_css
    from src.xgpedia.design_master_showcase import (
        build_gallery_index_html,
        build_interactive_master_html,
        strip_inline_fonts,
    )

    target_dir = Path(out_dir) if out_dir is not None else (ROOT / "design_masters")
    target_dir.mkdir(parents=True, exist_ok=True)

    if asset_mode == "shared":
        assets_dir = target_dir / "_assets"
        assets_dir.mkdir(parents=True, exist_ok=True)
        write_text_atomic(assets_dir / "fonts.css", get_cached_font_css(), encoding="utf-8")

    selected_cards = cards if cards is not None else list(MASTER_EXPORTERS.keys())
    selected_formats = formats if formats is not None else ["4:5"]

    exported: list[dict[str, Any]] = []
    all_issues: list[str] = []

    for card_id in selected_cards:
        if card_id not in MASTER_EXPORTERS:
            raise KeyError(f"Card '{card_id}' is not registered in MASTER_EXPORTERS")
        renderer = MASTER_EXPORTERS[card_id]
        for fmt in selected_formats:
            if fmt not in FORMATS:
                raise ValueError(f"Unsupported format: {fmt}")
            raw_html = renderer(fmt)
            label = f"{card_id}({fmt})"
            issues = check_offline_html(raw_html, label) + check_design_system_compliance(raw_html, label, fmt=fmt)
            if issues:
                all_issues.extend(issues)

            suffix = "" if fmt == "4:5" else f"_{fmt.replace(':', 'x')}"
            out_path = target_dir / f"{card_id}{suffix}.html"

            if interactive and fmt == "4:5":
                variants, p_cnt, s_cnt, f_cnt = _build_showcase_variants(card_id, raw_html)
                final_html = build_interactive_master_html(
                    card_id=card_id,
                    variants=variants,
                    asset_mode=asset_mode,
                )
            else:
                p_cnt, s_cnt, f_cnt = 1, 0, 1
                variants = [{"id": "raw"}]
                final_html = strip_inline_fonts(raw_html) if asset_mode == "shared" else raw_html

            write_text_atomic(out_path, final_html, encoding="utf-8")
            exported.append(
                {
                    "card_id": card_id,
                    "fmt": fmt,
                    "file": out_path.name,
                    "bytes": len(final_html.encode("utf-8")),
                    "presets_count": p_cnt,
                    "slides_count": s_cnt,
                    "formats_count": f_cnt,
                    "variants_count": len(variants),
                    "compliant": not issues,
                    "issues": issues,
                }
            )

    if interactive:
        gallery_html = build_gallery_index_html(exported, asset_mode=asset_mode)
        write_text_atomic(target_dir / "index.html", gallery_html, encoding="utf-8")

    manifest = {
        "design_system_version": DESIGN_SYSTEM_VERSION,
        "interactive": interactive,
        "asset_mode": asset_mode,
        "total_exported": len(exported),
        "all_compliant": not all_issues,
        "items": exported,
    }
    write_text_atomic(
        target_dir / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    if strict and all_issues:
        raise AssertionError("Design master compliance failures:\n- " + "\n- ".join(all_issues))
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Export XGPedia Unified Design System HTML Masters.")
    parser.add_argument("--out", default=None, help="Output directory (default: design_masters/)")
    parser.add_argument(
        "--cards",
        default=None,
        help="Comma-separated card IDs to export (default: all registered migrated cards)",
    )
    parser.add_argument("--fmt", default="4:5", choices=list(FORMATS.keys()), help="Target format (default: 4:5)")
    parser.add_argument("--all-formats", action="store_true", help="Export 4:5, 9:16, and 16:9 for every card")
    parser.add_argument("--static", action="store_true", help="Export raw single-snapshot HTML instead of interactive showcase")
    parser.add_argument("--asset-mode", choices=["shared", "standalone"], default="shared", help="Shared _assets/fonts.css or standalone inline fonts")
    args = parser.parse_args(argv)

    cards = [c.strip() for c in args.cards.split(",") if c.strip()] if args.cards else None
    fmts = list(FORMATS.keys()) if args.all_formats else [args.fmt]
    manifest = export_design_masters(
        Path(args.out) if args.out else None,
        cards=cards,
        formats=fmts,
        strict=True,
        interactive=not args.static,
        asset_mode=args.asset_mode,
    )
    print(f"Exported {manifest['total_exported']} design master(s) (DS v{manifest['design_system_version']}, interactive={manifest['interactive']}, asset_mode={manifest['asset_mode']}) -> OK")
    for item in manifest["items"]:
        print(f"  - {item['file']} ({item['bytes']:,} B) [presets={item['presets_count']}, slides={item['slides_count']}, fmts={item['formats_count']}, compliant={item['compliant']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
