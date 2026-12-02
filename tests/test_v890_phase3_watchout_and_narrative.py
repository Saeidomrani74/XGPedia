"""تست‌های فاز ۳ (`v0.89.0`): هشدار اختصاصی تیم (`watchout`) و روایت‌گری هوشمند ۷ لیگ اروپا."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.editorial.narrative import extract_narrative_hooks
from src.xgpedia.editorial.watchout import build_team_watchout, enrich_match_watchouts
from src.xgpedia.render.studio_engine import build_card_caption

ROOT = Path(__file__).resolve().parents[1]


def test_v890_build_team_watchout_data_grounded_and_null_safe():
    # وقتی هیچ دادهٔ آماری یا خبری نیست → None (null ≠ 0)
    assert build_team_watchout({"name_fa": "تیم الف"}, {"name_fa": "تیم ب"}) is None

    home = {
        "name_en": "Arsenal",
        "name_fa": "آرسنال",
        "xg_against_avg": {"value": 1.52, "n": 5},
        "corners_avg": {"value": 6.4, "n": 5},
        "last5": {"n": 5, "points": 11, "goals_for": 10, "goals_against": 7},
    }
    away = {
        "name_en": "Inter",
        "name_fa": "اینتر",
        "xg_for_avg": {"value": 1.95, "n": 5},
        "sot_avg": {"value": 5.8, "n": 5},
        "corners_avg": {"value": 6.5, "n": 5},
        "kp": {"name": "لائوتارو مارتینز"},
    }
    w = build_team_watchout(home, away, competition="لیگ قهرمانان اروپا")
    assert w is not None
    assert "اینتر" in w
    assert "کرنر" in w or "هجومی" in w


def test_v890_enrich_match_watchouts_preserves_explicit_and_wires_caption():
    facts = {
        "competition": {"name_fa": "لالیگا اسپانیا", "season": "26/27"},
        "home": {
            "name_en": "Real Madrid",
            "name_fa": "رئال مادرید",
            "watchout": "هشدار دستی مالک",
            "xg_for_avg": {"value": 2.1, "n": 5},
            "corners_avg": {"value": 6.8, "n": 5},
        },
        "away": {
            "name_en": "Barcelona",
            "name_fa": "بارسلونا",
            "xg_against_avg": {"value": 1.55, "n": 5},
            "kp": {"name": "لامین یامال"},
        },
    }
    enriched = enrich_match_watchouts(facts)
    assert enriched["home"]["watchout"] == "هشدار دستی مالک"
    assert enriched["away"]["watchout"] and "رئال مادرید" in enriched["away"]["watchout"]

    cap = build_card_caption({"caption": "تحلیل پیش‌ازبازی ال‌کلاسیکو"}, facts, post_type="preview")
    assert "⚠️ باید حواسشون بهش باشه:" in cap
    assert "هشدار دستی مالک" in cap
    assert "رئال مادرید" in cap


def test_v890_extract_narrative_hooks_covers_7_leagues_tactics_and_odds():
    match_dict = {
        "competition": {"name": "Serie A", "name_fa": "سری‌آ ایتالیا"},
        "home": {
            "name_fa": "اینتر",
            "last5": {"n": 5, "points": 13, "goals_for": 12, "goals_against": 4},
            "xg_for_avg": {"value": 2.1, "n": 5},
            "xg_against_avg": {"value": 1.5, "n": 5},
            "corners_avg": {"value": 7.1, "n": 5},
            "kp": {"name": "لائوتارو مارتینز"},
        },
        "away": {
            "name_fa": "میلان",
            "last5": {"n": 5, "points": 10, "goals_for": 9, "goals_against": 8},
            "xg_for_avg": {"value": 1.5, "n": 5},
            "xg_against_avg": {"value": 1.5, "n": 5},
            "corners_avg": {"value": 4.2, "n": 5},
            "kp": {"name": "رافائل لیائو"},
        },
        "market_odds": {"home": 2.45, "draw": 3.20, "away": 2.65},
        "recent_news": [{"title": "Milan derby title race showdown"}],
    }
    hooks = extract_narrative_hooks(match_dict)
    assert len(hooks) >= 4
    joined = " | ".join(hooks)
    assert "اینتر" in joined
    assert "دربی" in joined or "ایستگاهی" in joined or "دفاعی" in joined or "نزدیک" in joined


def test_v890_phase3_marked_complete_in_roadmap():
    pb = (ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert "- [x] تحریریهٔ چندلحنی، `narrative.py`، `watchout.py`" in pb
