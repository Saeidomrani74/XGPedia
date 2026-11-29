"""تست‌های جامع کارت ماژولار «رتبه‌بندی قدرت فرم در برابر جایگاه جدول» (`form_power` — v0.81.0)."""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v810_compute_form_power_ranking_and_null_safety():
    from src.xgpedia.providers.form_power_free import compute_form_power_table

    st_item = {
        "id": "live_pl",
        "code": "PL",
        "name": "لیگ برتر انگلیس",
        "leagueEn": "PREMIER LEAGUE",
        "season": "26/27",
        "teams": [
            {"rank": 1, "name": "منچسترسیتی", "name_en": "Manchester City", "code": "MCI", "mp": 10, "pts": 25, "gd": 15, "form": ["L", "D", "L", "W", "D"]},
            {"rank": 2, "name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "mp": 10, "pts": 23, "gd": 12, "form": ["W", "W", "D", "W", "W"]},
            {"rank": 8, "name": "برنتفورد", "name_en": "Brentford", "code": "BRE", "mp": 10, "pts": 15, "gd": 1, "form": ["W", "W", "W", "W", "W"]},
            {"rank": 12, "name": "فولام", "name_en": "Fulham", "code": "FUL", "mp": 0, "pts": 0, "gd": 0, "form": ["D", "L", "L", "D", "L"]},
            {"rank": 15, "name": "تیم بدون فرم", "name_en": "No Form FC", "code": "NFC", "mp": 10, "pts": 9, "form": []},
        ],
    }
    fp = compute_form_power_table(st_item, db_xg_l5={"Brentford": 2.12})
    assert fp is not None
    assert fp["is_preset"] is False
    # تیم بدون فرم باید کنار گذاشته شود (قانون null != 0)
    assert len(fp["teams"]) == 4
    # برنتفورد با ۵ برد پیاپی (۱۵ امتیاز، میانگین ۳٫۰) باید رتبه ۱ فرم و جهش +۷ داشته باشد
    top = fp["teams"][0]
    assert top["code"] == "BRE"
    assert top["form_rank"] == 1
    assert top["rank_delta"] == 7
    assert top["form_pts"] == 15 and top["form_ppg"] == 3.0
    assert top["xg_l5"] == 2.12
    # فولام با mp=0 باید season_ppg=None و ppg_delta=None داشته باشد (null != 0)
    ful = next(t for t in fp["teams"] if t["code"] == "FUL")
    assert ful["season_ppg"] is None and ful["ppg_delta"] is None
    # منچسترسیتی رتبه جدول ۱ ولی فرم ضعیف -> rank_delta منفی
    mci = next(t for t in fp["teams"] if t["code"] == "MCI")
    assert mci["rank_delta"] < 0


def test_v810_form_power_presets_and_sample_badge_all_formats():
    from src.xgpedia.providers.form_power_free import load_form_power_presets
    from src.xgpedia.render.card_kit.form_power_card import FORM_POWER_SLIDES, render_form_power_html
    from src.xgpedia.render.visual_qa import check_offline_html

    presets = load_form_power_presets()
    assert len(presets) >= 2
    assert all(p.get("is_preset") is True for p in presets)

    sample = presets[0]
    for fmt in ("4:5", "9:16", "16:9"):
        html = render_form_power_html(sample, fmt=fmt)
        assert "xg-sample-pill" in html and "SAMPLE" in html
        assert "XGPedia Sample" in html
        assert check_offline_html(html, f"form_power_{fmt}") == []

    for sl_id, _, _ in FORM_POWER_SLIDES:
        html = render_form_power_html(sample, slide=sl_id, fmt="4:5")
        assert "<!DOCTYPE html>" in html and "قدرت فرم در برابر جدول" in html


def test_v810_form_power_registered_in_chains_and_modular_helpers():
    dsc = json.loads((ROOT / "config" / "data_source_chains.json").read_text(encoding="utf-8"))
    assert "form_power" in dsc["cards"]

    from src.xgpedia.providers.form_power_free import fetch_form_power_items, hydrate_form_power_item
    from src.xgpedia.render.card_kit.form_power_card import (
        FORM_POWER_SLIDES,
        get_form_power_modules,
        render_form_power_html,
    )

    data = fetch_form_power_items(include_live=False)
    assert len(data["presets"]) >= 2
    mods, miss = get_form_power_modules(data["presets"][0], "slide1")
    assert len(mods) == 4 and len(FORM_POWER_SLIDES) == 5 and miss == []
    assert callable(render_form_power_html) and callable(hydrate_form_power_item)

    mh_src = (ROOT / "src" / "xgpedia" / "publishers" / "modular_cards_helpers.py").read_text(encoding="utf-8")
    mb_src = (ROOT / "src" / "xgpedia" / "publishers" / "modular_cards_bot.py").read_text(encoding="utf-8")
    assert '"form_power"' in mh_src and '"form_power"' in mb_src and '"formpower"' in mb_src
