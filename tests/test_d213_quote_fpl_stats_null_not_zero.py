"""D213 — مسیر FPL کارت نقل‌قول: xG/گل/کلین‌شیت نبوده 0 نمی‌شود."""
from __future__ import annotations

from unittest.mock import patch

from src.xgpedia.providers import quote_free


def _stats(boot: dict, speaker: str = "", code: str = "") -> dict[str, str]:
    item = {"speaker_en": speaker, "clubCode": code, "stats": []}
    # یک بازی تمام‌شده با گل خورده: کلین‌شیت تیم صفر واقعی است (D215).
    fixtures = [{"finished": True, "team_h": 1, "team_a": 2, "team_h_score": 2, "team_a_score": 1}]
    with patch("src.xgpedia.providers.fpl_free.fetch_fpl_bootstrap", return_value=boot), patch(
        "src.xgpedia.providers.fpl_free.fetch_fpl_fixtures", return_value=fixtures
    ):
        quote_free._attach_real_fpl_stats(item)
    return {s["label"]: s["val"] for s in item["stats"]}


def _player(**stats: object) -> dict:
    return {"elements": [{"first_name": "Test", "second_name": "Player", "team": 1, **stats}]}


def _team(*players: dict) -> dict:
    return {"teams": [{"id": 1, "short_name": "ARS"}], "elements": [{"team": 1, **p} for p in players]}


def test_player_missing_values_are_omitted() -> None:
    boot = _player(minutes=90, expected_goals=None, goals_scored=None)
    assert _stats(boot, "test player") == {"دقایق بازی": "90"}


def test_player_real_zeros_stay_and_assists_need_no_goals_value() -> None:
    boot = _player(minutes=90, expected_goals="0.00", goals_scored=0, assists=0)
    assert _stats(boot, "test player") == {"امید گل (xG)": "0.00", "گل فصل": "0", "دقایق بازی": "90"}
    assert _stats(_player(minutes=90, assists=2), "test player") == {"پاس گل فصل": "2", "دقایق بازی": "90"}


def test_team_total_is_not_built_from_partial_players() -> None:
    boot = _team(
        {"goals_scored": 3, "expected_goals": "2.5", "clean_sheets": 1},
        {"goals_scored": 1},
    )
    assert _stats(boot, code="ARS") == {"گل زده فصل": "4", "کلین‌شیت": "0"}


def test_team_full_values_keep_real_zero() -> None:
    boot = _team({"goals_scored": 2, "expected_goals": "1.25", "clean_sheets": 0})
    assert _stats(boot, code="ARS") == {"گل زده فصل": "2", "امید گل تیم": "1.2", "کلین‌شیت": "0"}
