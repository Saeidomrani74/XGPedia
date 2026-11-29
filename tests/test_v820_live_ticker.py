"""تست‌های جامع «تیکر زنده دقیقه‌به‌دقیقه (Live Ticker) + کارت بین دو نیمه» (`live_ticker` — v0.82.0)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v820_parse_live_plays_and_build_halftime_item_null_safe():
    from src.xgpedia.providers.live_ticker_free import (
        build_live_ticker_item,
        format_live_ticker_text_fa,
        parse_live_plays,
    )

    plays = {
        "items": [
            {"clock": {"displayValue": "14'"}, "scoringPlay": True, "team": {"id": "359"}, "participants": [{"athlete": {"displayName": "Bukayo Saka"}}], "text": "Goal! Arsenal 1, Chelsea 0."},
            {"clock": {"displayValue": "33'"}, "yellowCard": True, "team": {"id": "363"}, "participants": [{"athlete": {"displayName": "Moises Caicedo"}}], "text": "Yellow Card"},
            {"clock": {"displayValue": "41'"}, "redCard": True, "team": {"id": "363"}, "participants": [{"athlete": {"displayName": "Reece James"}}], "text": "Red Card"},
            {"clock": {"displayValue": "45'"}, "type": {"text": "Substitution"}, "team": {"id": "363"}, "participants": [{"athlete": {"displayName": "Malo Gusto"}}], "text": "Substitution"},
        ]
    }
    evs = parse_live_plays(plays, home_team_id="359", away_team_id="363")
    assert [e["type"] for e in evs] == ["goal", "yellow_card", "red_card", "substitution"]
    assert evs[0]["side"] == "home" and evs[1]["side"] == "away"

    ev_obj = {
        "id": "82001",
        "competitions": [{
            "status": {"displayClock": "HT", "type": {"state": "in", "name": "STATUS_HALFTIME"}},
            "competitors": [
                {"id": "359", "homeAway": "home", "score": "1", "team": {"id": "359", "displayName": "Arsenal"}, "statistics": [{"name": "possessionPct", "displayValue": "60"}]},
                {"id": "363", "homeAway": "away", "score": "0", "team": {"id": "363", "displayName": "Chelsea"}, "statistics": [{"name": "possessionPct", "displayValue": "40"}]},
            ],
        }],
    }
    item = build_live_ticker_item(ev_obj, plays, league_slug="eng.1", competition_fa="لیگ برتر انگلیس", competition_en="PREMIER LEAGUE")
    assert item is not None
    assert item["phase"] == "HT" and item["clock"] == "بین دو نیمه"
    assert item["home"]["score"] == 1 and item["away"]["score"] == 0
    # فقط possession موجود بوده؛ xg نباید جعلی ساخته شود (null != 0)
    assert "possession" in item["stats"] and "xg" not in item["stats"]
    txt = format_live_ticker_text_fa(item)
    assert len(txt) <= 1024 and "#تیکر_زنده" in txt


def test_v820_live_ticker_presets_all_formats_offline_and_sample_badge():
    from src.xgpedia.providers.live_ticker_free import load_live_ticker_presets
    from src.xgpedia.render.card_kit.live_ticker_card import LIVE_TICKER_SLIDES, render_live_ticker_html
    from src.xgpedia.render.visual_qa import check_offline_html

    presets = load_live_ticker_presets()
    assert len(presets) >= 2
    assert all(p.get("is_preset") is True for p in presets)

    for fmt in ("4:5", "9:16", "16:9"):
        html = render_live_ticker_html(presets[0], fmt=fmt)
        assert "xg-sample-pill" in html and "SAMPLE" in html
        assert check_offline_html(html, f"live_ticker_{fmt}") == []

    for sl_id, _, _ in LIVE_TICKER_SLIDES:
        html = render_live_ticker_html(presets[0], slide=sl_id, fmt="4:5")
        assert "<!DOCTYPE html>" in html and "تیکر زنده" in html


def test_v820_live_ticker_registered_in_chains_and_bot():
    dsc = json.loads((ROOT / "config" / "data_source_chains.json").read_text(encoding="utf-8"))
    assert "live_ticker" in dsc["cards"]

    mh_src = (ROOT / "src" / "xgpedia" / "publishers" / "modular_cards_helpers.py").read_text(encoding="utf-8")
    mb_src = (ROOT / "src" / "xgpedia" / "publishers" / "modular_cards_bot.py").read_text(encoding="utf-8")
    assert '"live_ticker"' in mh_src and '"live_ticker"' in mb_src and '"liveticker"' in mb_src
