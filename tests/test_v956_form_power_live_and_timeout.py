"""تست‌های رگرسیون `v0.95.6`: فرم واقعی DB/FPL برای `form_power` و تایماوت ۱۸۰ ثانیه‌ای Smoke Test."""
from __future__ import annotations

from unittest.mock import patch

from src.xgpedia.providers import form_power_free as fpf


def test_form_power_derives_real_form_from_db_map_when_standings_form_empty() -> None:
    st_no_form = {
        "id": "live_pl",
        "code": "PL",
        "name": "لیگ برتر انگلیس",
        "leagueEn": "PREMIER LEAGUE",
        "season": "26/27",
        "is_preset": False,
        "teams": [
            {"name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "rank": 1, "mp": 10, "pts": 25, "gd": 14, "form": []},
            {"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "rank": 2, "mp": 10, "pts": 22, "gd": 11, "form": []},
            {"name": "چلسی", "name_en": "Chelsea", "code": "CHE", "rank": 3, "mp": 10, "pts": 20, "gd": 8, "form": []},
            {"name": "منچستر سیتی", "name_en": "Manchester City", "code": "MCI", "rank": 4, "mp": 10, "pts": 19, "gd": 7, "form": []},
        ],
    }
    db_form = {
        "Arsenal": ["W", "W", "D", "W", "W"],
        "Liverpool": ["W", "D", "W", "L", "W"],
        "Chelsea": ["W", "W", "W", "W", "W"],
        "Manchester City": ["L", "D", "W", "L", "D"],
    }
    res = fpf.compute_form_power_table(st_no_form, db_xg_l5={}, db_form_l5=db_form)
    assert res is not None
    assert res["is_preset"] is False
    assert res["teams"][0]["code"] == "CHE"


def test_form_power_falls_back_to_fpl_live_standings_when_fdo_form_missing() -> None:
    fdo_empty_form = [
        {
            "id": "live_pl",
            "code": "PL",
            "name": "لیگ برتر انگلیس",
            "is_preset": False,
            "teams": [
                {"name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "rank": 1, "mp": 10, "pts": 25, "gd": 14, "form": []},
                {"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "rank": 2, "mp": 10, "pts": 22, "gd": 11, "form": []},
                {"name": "چلسی", "name_en": "Chelsea", "code": "CHE", "rank": 3, "mp": 10, "pts": 20, "gd": 8, "form": []},
                {"name": "منچستر سیتی", "name_en": "Manchester City", "code": "MCI", "rank": 4, "mp": 10, "pts": 19, "gd": 7, "form": []},
            ],
        }
    ]
    fpl_with_form = {
        "id": "live_pl",
        "code": "PL",
        "name": "لیگ برتر انگلیس",
        "leagueEn": "PREMIER LEAGUE",
        "season": "26/27",
        "is_preset": False,
        "teams": [
            {"name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "rank": 1, "mp": 10, "pts": 25, "gd": 14, "form": ["W", "W", "W", "D", "W"]},
            {"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "rank": 2, "mp": 10, "pts": 22, "gd": 11, "form": ["W", "D", "W", "W", "L"]},
            {"name": "چلسی", "name_en": "Chelsea", "code": "CHE", "rank": 3, "mp": 10, "pts": 20, "gd": 8, "form": ["W", "W", "W", "W", "W"]},
            {"name": "منچستر سیتی", "name_en": "Manchester City", "code": "MCI", "rank": 4, "mp": 10, "pts": 19, "gd": 7, "form": ["L", "D", "L", "W", "D"]},
        ],
    }
    with patch("src.xgpedia.providers.standings_free.fetch_live_standings", return_value=fdo_empty_form), patch(
        "src.xgpedia.providers.form_power_free._load_db_last5_form_map", return_value={}
    ), patch(
        "src.xgpedia.providers.standings_free.fetch_fpl_premier_league_standings", return_value=fpl_with_form
    ):
        items = fpf.fetch_live_form_power_items()
    assert len(items) == 1
    assert items[0]["is_preset"] is False
    assert items[0]["teams"][0]["code"] == "CHE"
