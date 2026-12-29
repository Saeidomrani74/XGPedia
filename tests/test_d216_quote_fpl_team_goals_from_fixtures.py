"""D216 — «گل زده فصل» تیم از نتایج بازی‌ها می‌آید تا گل‌به‌خودی حریف هم شمرده شود."""
from __future__ import annotations

from unittest.mock import patch

from src.xgpedia.providers import quote_free

# بازیکنان تیم ۲ گل زده‌اند؛ گل‌های دیگر تیم گل‌به‌خودی حریف است.
BOOT = {
    "teams": [{"id": 1, "short_name": "ARS"}],
    "elements": [{"team": 1, "goals_scored": 2, "expected_goals": "1.5"}],
}


def _fx(home: int, away: int, hs: int | None, as_: int | None, finished: bool = True) -> dict:
    return {"finished": finished, "team_h": home, "team_a": away, "team_h_score": hs, "team_a_score": as_}


def _stats(fixtures: list[dict], boot: dict = BOOT) -> dict[str, str]:
    item = {"clubCode": "ARS", "stats": []}
    with patch("src.xgpedia.providers.fpl_free.fetch_fpl_bootstrap", return_value=boot), patch(
        "src.xgpedia.providers.fpl_free.fetch_fpl_fixtures", return_value=fixtures
    ):
        quote_free._attach_real_fpl_stats(item)
    return {s["label"]: s["val"] for s in item["stats"]}


def test_counts_own_goals_home_and_away() -> None:
    fixtures = [_fx(1, 2, 2, 0), _fx(3, 1, 0, 1), _fx(4, 5, 7, 7), _fx(1, 5, 4, 0, finished=False)]
    assert _stats(fixtures)["گل زده فصل"] == "3"


def test_real_zero_stays() -> None:
    assert _stats([_fx(1, 2, 0, 1)])["گل زده فصل"] == "0"


def test_unknown_result_is_omitted_not_player_sum() -> None:
    assert "گل زده فصل" not in _stats([])
    assert "گل زده فصل" not in _stats([_fx(1, 2, 2, 0), _fx(1, 3, None, None)])


def test_unknown_player_goals_do_not_hide_team_goals() -> None:
    boot = {**BOOT, "elements": [{"team": 1}]}
    assert _stats([_fx(1, 2, 3, 0)], boot)["گل زده فصل"] == "3"
