"""تست‌های رگرسیون پچ `v0.98.0` (نام‌های فارسی بدون اعراب در سراسر پروژه، جدول کامل + GF:GA، لوگوهای ESPN، حذف تگ <b> از کپشن‌ها و حذف پیام اضافه پس از انتشار)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.config import team_name_fa
from src.xgpedia.providers import standings_free as sf
from src.xgpedia.render.card_kit import injury_card, player_card, players_rating_card, standings_card


def test_team_name_fa_handles_diacritics_and_european_clubs() -> None:
    assert team_name_fa("Atlético Madrid") == "اتلتیکو مادرید"
    assert team_name_fa("Sevilla") == "سویا"
    assert team_name_fa("Alavés") == "آلاوس"
    assert team_name_fa("Racing Santander") == "راسینگ سانتاندر"
    assert team_name_fa("1. FC Köln") == "کلن"
    assert team_name_fa("Saint-Étienne") in ("سنت اتین", "سنت\u200cاتین")
    assert team_name_fa("Como 1907") == "کومو"


def test_standings_free_resolve_team_never_leaves_known_clubs_english() -> None:
    for raw, expected in [
        ("Atlético Madrid", "اتلتیکو مادرید"),
        ("Sevilla", "سویا"),
        ("Alavés", "آلاوس"),
        ("Racing Santander", "راسینگ سانتاندر"),
    ]:
        fa_name, _, _, _ = sf._resolve_team(raw)
        assert fa_name == expected


def test_standings_card_full_table_and_gf_ga_fallback_when_form_empty() -> None:
    teams = [
        {
            "rank": i,
            "name": f"تیم {i}",
            "code": f"T{i:02d}",
            "color": "#E62E45",
            "sec": "#FFFFFF",
            "mp": 14,
            "w": 10,
            "d": 2,
            "l": 2,
            "gf": 30 - i,
            "ga": 10 + i,
            "pts": 40 - i,
            "form": [],
        }
        for i in range(1, 21)
    ]
    lg = {
        "name": "لالیگا اسپانیا",
        "round": "جدول زنده • هفته ۱۴",
        "season": "26/27",
        "teams": teams,
        "zones": {"ucl": [1, 4], "uel": [5, 5], "uecl": [6, 6], "rel": [18, 20]},
    }
    html_out = standings_card.render_standings_html(lg, fmt="4:5", slide="slide1")
    assert "تیم 20" in html_out or "تیم ۲۰" in html_out
    assert "گل زده : خورده" in html_out
    assert "فرم ۵ بازی" not in html_out


def test_all_card_captions_free_of_raw_html_bold_tags() -> None:
    lg = {"name": "لالیگا اسپانیا", "round": "هفته ۱۴", "teams": [{"name": "بارسلونا", "pts": 39, "mp": 14}]}
    cap_st = standings_card.build_standings_caption(lg)
    assert "<b>" not in cap_st and "</b>" not in cap_st

    cap_inj = injury_card.build_injury_caption({"name": "پدری", "club": "بارسلونا"})
    assert "<b>" not in cap_inj and "</b>" not in cap_inj

    cap_pl = player_card.build_player_caption({"name": "لامین یامال", "club": "بارسلونا"})
    assert "<b>" not in cap_pl and "</b>" not in cap_pl

    cap_pr = players_rating_card.build_players_rating_caption({
        "home": {"name": "بارسلونا"},
        "away": {"name": "رئال مادرید"},
        "homeGoals": 3,
        "awayGoals": 1,
    })
    assert "<b>" not in cap_pr and "</b>" not in cap_pr


def test_telegram_bot_no_redundant_post_publish_next_match_prompt() -> None:
    tb_txt = (Path(__file__).resolve().parents[1] / "src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "برای انتخاب بازی بعدی امروز" not in tb_txt
