"""D222 — تقابل openfootball نام کوتاه باشگاه را هم می‌شناسد."""
from __future__ import annotations

from src.xgpedia.providers.open_football_hub import compute_openfootball_h2h


def _match(home: str, away: str) -> dict:
    return {"date": "2025-01-01", "team1": home, "team2": away, "score": {"ft": [2, 1]}}


def test_short_query_matches_full_name() -> None:
    matches = [_match("Manchester City FC", "Manchester United FC")]
    assert compute_openfootball_h2h(matches, "Man City", "Man United")["total"] == 1


def test_milan_does_not_swallow_inter() -> None:
    matches = [_match("FC Internazionale Milano", "Juventus FC")]
    assert compute_openfootball_h2h(matches, "Milan", "Juventus")["total"] == 0


def test_unmapped_full_name_still_matches() -> None:
    matches = [_match("Sheffield United FC", "Arsenal FC")]
    assert compute_openfootball_h2h(matches, "Sheffield United", "Arsenal")["total"] == 1
