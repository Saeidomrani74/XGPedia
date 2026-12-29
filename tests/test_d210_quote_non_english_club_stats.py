"""D210 — آمار باشگاه غیرانگلیسی در کارت نقل‌قول از شکل واقعی خروجی پارسرها خوانده می‌شود."""
from __future__ import annotations

from unittest.mock import patch

from src.xgpedia.providers import open_football_hub as hub
from src.xgpedia.providers import quote_free


def _wc26(slug: str, *rows: tuple[str, dict]) -> dict:
    table = hub.parse_wc26_standings({"standings": [{"team": {"displayName": n}, **v} for n, v in rows]}, slug)
    assert table is not None
    return table


def _stats(code: str, table: dict | None) -> list[str]:
    item = {"speaker_en": "Some Coach", "clubCode": code, "stats": []}
    with patch("src.xgpedia.providers.fpl_free.fetch_fpl_bootstrap", return_value=None), patch.object(
        hub, "fetch_wc26_standings", return_value=table
    ), patch.object(hub, "fetch_openligadb_bundesliga_standings", return_value=table):
        quote_free._attach_real_fpl_stats(item)
    return [s["val"] for s in item["stats"]]


def test_curated_club_is_matched_by_code_and_zero_goals_stay_zero() -> None:
    table = _wc26("esp.1", ("Real Madrid", {"points": 3, "goalsFor": 0, "gf": 0}))
    assert _stats("RMA", table) == ["#1", "3", "0"]


def test_leverkusen_code_differs_between_card_and_table() -> None:
    table = hub.parse_openligadb_standings([{"teamName": "Bayer 04 Leverkusen", "points": 9, "goals": 7}])
    assert _stats("LEV", table) == ["#1", "9", "7"]


def test_uncurated_league_needs_exactly_one_name_match() -> None:
    table = _wc26("fra.1", ("Paris FC", {"points": 9, "gf": 8}), ("Paris Saint-Germain", {"points": 7, "gf": 6}))
    assert _stats("PSG", table) == ["#2", "7", "6"]


def test_missing_values_and_missing_table_give_no_made_up_stats() -> None:
    assert _stats("RMA", _wc26("esp.1", ("Real Madrid", {}))) == []
    assert _stats("RMA", None) == []
