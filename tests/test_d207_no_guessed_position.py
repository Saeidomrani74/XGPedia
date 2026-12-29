"""D207 — پست بازیکن حدس زده نمی‌شود؛ پستِ نامعلوم «گلزن» است."""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

import pytest

from src.xgpedia import sync_enrichments
from src.xgpedia.providers import open_football_hub, top_scorers_free, understat
from src.xgpedia.providers.espn_free import parse_espn_upcoming


def _espn_key_player(category: str, position: str) -> dict:
    athlete = {"displayName": "P One", "position": {"abbreviation": position}}
    side = lambda where, name: {  # noqa: E731
        "homeAway": where,
        "team": {"displayName": name},
        "leaders": [{"name": category, "leaders": [{"athlete": athlete, "displayValue": "7"}]}],
    }
    event = {
        "status": {"type": {"state": "pre"}},
        "competitions": [{"competitors": [side("home", "Arsenal"), side("away", "Chelsea")]}],
    }
    return parse_espn_upcoming({"events": [event]})["key_players"]


def test_espn_unknown_position_is_not_a_forward() -> None:
    players = _espn_key_player("goals", "")
    assert players and {p["pos"] for p in players.values()} == {"گلزن"}
    assert {p["pos"] for p in _espn_key_player("goals", "D").values()} == {"مدافع"}


def test_espn_other_leader_category_is_not_reported_as_goals() -> None:
    assert _espn_key_player("totalShots", "F") == {}


def test_football_data_scorer_has_no_invented_position(monkeypatch) -> None:
    saved: list[tuple] = []

    @contextmanager
    def _db():
        yield SimpleNamespace(execute=lambda _sql, args=(): saved.append(args))

    monkeypatch.setattr(sync_enrichments, "_sync_db", _db)
    payload = {"scorers": [{"team": {"name": "Arsenal FC"}, "player": {"name": "P One"}, "goals": 7}]}
    sync_enrichments.sync_fdo_scorers(SimpleNamespace(payload=payload, provider="x", collected_at="t"))
    assert '"pos": "گلزن"' in saved[0][2]


def test_openligadb_scorer_has_no_invented_position() -> None:
    card = open_football_hub.parse_openligadb_top_scorers([{"goalGetterName": "P One", "goalCount": 7}])
    assert card["players"][0]["pos"] == "گلزن"


@pytest.mark.parametrize(
    ("raw", "expected"),
    [("", "گلزن"), ("Left-Back", "مدافع"), ("Centre-Forward", "مهاجم"), ("Right Winger", "مهاجم"),
     ("Central Midfield", "هافبک"), ("Goalkeeper", "دروازه‌بان")],
)
def test_league_scorer_position_follows_the_source(raw: str, expected: str) -> None:
    entry = top_scorers_free._build_league_scorer_entry("P One", "Arsenal", "ARS", 7, None, None, raw)
    assert entry["pos"] == expected


def test_understat_substitute_flag_is_not_a_position() -> None:
    assert understat._pos_to_fa("S") != "مهاجم"
    assert understat._pos_to_fa("F S") == "مهاجم"
