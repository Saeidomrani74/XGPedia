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
import sys
from pathlib import Path
from typing import Any, Callable

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.xgpedia.render.card_kit.design_tokens import (  # noqa: E402
    DESIGN_SYSTEM_VERSION,
    FORMATS,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import check_offline_html  # noqa: E402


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


def _render_master_transfer_radar(fmt: str) -> str:
    from src.xgpedia.providers.transfer_radar_free import load_transfer_presets
    from src.xgpedia.render.card_kit.transfer_radar_card import render_transfer_radar_html

    item = dict(load_transfer_presets()[0])
    item["is_preset"] = False
    item["id"] = "master_transfer_radar"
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


# رجیستری مرکزی کل ۲۵ کارت مهاجرت‌یافته به دیزاین‌سیستم واحد (فاز ۰ + موج ۱ تا ۶ = ۲۵/۲۵)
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
}


def export_design_masters(
    out_dir: Path | None = None,
    *,
    cards: list[str] | None = None,
    formats: list[str] | None = None,
    strict: bool = True,
) -> dict[str, Any]:
    """تولید فایل‌های HTML طراحی مرجع و اعتبارسنجی انطباق آن‌ها با دیزاین‌سیستم."""
    target_dir = Path(out_dir) if out_dir is not None else (ROOT / "design_masters")
    target_dir.mkdir(parents=True, exist_ok=True)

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
            html_str = renderer(fmt)
            label = f"{card_id}({fmt})"
            issues = check_offline_html(html_str, label) + check_design_system_compliance(html_str, label, fmt=fmt)
            if issues:
                all_issues.extend(issues)

            suffix = "" if fmt == "4:5" else f"_{fmt.replace(':', 'x')}"
            out_path = target_dir / f"{card_id}{suffix}.html"
            out_path.write_text(html_str, encoding="utf-8")
            exported.append(
                {
                    "card_id": card_id,
                    "fmt": fmt,
                    "file": out_path.name,
                    "bytes": len(html_str.encode("utf-8")),
                    "compliant": not issues,
                    "issues": issues,
                }
            )

    manifest = {
        "design_system_version": DESIGN_SYSTEM_VERSION,
        "total_exported": len(exported),
        "all_compliant": not all_issues,
        "items": exported,
    }
    (target_dir / "manifest.json").write_text(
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
    args = parser.parse_args(argv)

    cards = [c.strip() for c in args.cards.split(",") if c.strip()] if args.cards else None
    fmts = list(FORMATS.keys()) if args.all_formats else [args.fmt]
    manifest = export_design_masters(
        Path(args.out) if args.out else None,
        cards=cards,
        formats=fmts,
        strict=True,
    )
    print(f"Exported {manifest['total_exported']} design master(s) (DS v{manifest['design_system_version']}) -> OK")
    for item in manifest["items"]:
        print(f"  - {item['file']} ({item['bytes']:,} B) [compliant={item['compliant']}]")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
