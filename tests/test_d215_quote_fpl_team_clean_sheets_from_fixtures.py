"""D215 — کلین‌شیت تیم در کارت نقل‌قول از نتایج بازی‌ها می‌آید، نه از بیشینهٔ بازیکنان."""
from __future__ import annotations

from unittest.mock import patch

from src.xgpedia.providers import quote_free

# دو دروازه‌بان با چرخش: هیچ‌کدام همهٔ کلین‌شیت‌های تیم را ندارد.
BOOT = {
    "teams": [{"id": 1, "short_name": "ARS"}],
    "elements": [{"team": 1, "goals_scored": 2, "expected_goals": "1.0", "clean_sheets": 1}] * 2,
}


def _fx(home: int, away: int, hs: int | None, as_: int | None, finished: bool = True) -> dict:
    return {"finished": finished, "team_h": home, "team_a": away, "team_h_score": hs, "team_a_score": as_}


def _clean_sheets(fixtures: list[dict]) -> str | None:
    item = {"clubCode": "ARS", "stats": []}
    with patch("src.xgpedia.providers.fpl_free.fetch_fpl_bootstrap", return_value=BOOT), patch(
        "src.xgpedia.providers.fpl_free.fetch_fpl_fixtures", return_value=fixtures
    ):
        quote_free._attach_real_fpl_stats(item)
    return {s["label"]: s["val"] for s in item["stats"]}.get("کلین‌شیت")


def test_counts_home_and_away_from_finished_fixtures() -> None:
    fixtures = [_fx(1, 2, 2, 0), _fx(3, 1, 0, 0), _fx(1, 4, 1, 1), _fx(1, 5, 0, 0, finished=False)]
    assert _clean_sheets(fixtures) == "2"


def test_real_zero_stays() -> None:
    assert _clean_sheets([_fx(1, 2, 2, 1)]) == "0"


def test_unknown_is_omitted() -> None:
    assert _clean_sheets([]) is None
    assert _clean_sheets([_fx(1, 2, 2, 0), _fx(1, 3, None, None)]) is None


def test_fixtures_failure_keeps_other_team_stats() -> None:
    item = {"clubCode": "ARS", "stats": []}
    with patch("src.xgpedia.providers.fpl_free.fetch_fpl_bootstrap", return_value=BOOT), patch(
        "src.xgpedia.providers.fpl_free.fetch_fpl_fixtures", side_effect=OSError("offline")
    ):
        quote_free._attach_real_fpl_stats(item)
    assert [s["label"] for s in item["stats"]] == ["گل زده فصل", "امید گل تیم"]
