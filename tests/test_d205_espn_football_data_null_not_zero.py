"""D205 — سیاهه §۵: آمار/نتیجهٔ نبودهٔ ESPN و گلِ نبودهٔ football-data صفر نمی‌شود."""
from __future__ import annotations

from contextlib import contextmanager
from types import SimpleNamespace

from src.xgpedia.providers import espn_league_live
from src.xgpedia.providers.espn_free import parse_espn_finished_summary, parse_espn_upcoming

_FULL = {"points": 30, "gamesPlayed": 12, "wins": 9, "ties": 3, "losses": 0, "pointsFor": 25, "pointsAgainst": 8}


def _resolve(name: str, tla: str) -> tuple[str, str, str]:
    return name, tla or "XXX", "#000000"


def _table(*stats_list: dict) -> list[dict]:
    entries = [
        {"team": {"displayName": f"T{i}"}, "stats": [{"name": k, "value": v} for k, v in st.items()]}
        for i, st in enumerate(stats_list, 1)
    ]
    return espn_league_live.parse_standings({"standings": {"entries": entries}}, _resolve)


def test_missing_standing_stats_are_none_and_real_zero_is_kept() -> None:
    full, empty = _table(_FULL, {})
    assert (full["lost"], full["gd"]) == (0, 17)
    for key in ("points", "played", "won", "drawn", "lost", "gf", "ga", "gd"):
        assert empty[key] is None, key


def test_rows_with_missing_points_still_sort() -> None:
    rows = _table({"rank": 1}, {**_FULL, "rank": 1})
    assert [r["name"] for r in rows] == ["T2", "T1"]


def _wrapup(rows: list[dict]) -> dict | None:
    return espn_league_live.build_wrapup(
        rows, wrapup_id="x", competition="c", round_label="r", source="s", verdict=lambda *a: "v"
    )


def test_wrapup_is_not_built_from_an_incomplete_table() -> None:
    assert _wrapup(_table(*[_FULL] * 6)) is not None
    assert _wrapup(_table(*[_FULL] * 6, {})) is None


def _event(state: str, home_score, away_score) -> dict:
    side = lambda where, score: {"homeAway": where, "team": {"displayName": where}, "score": score}  # noqa: E731
    return {
        "status": {"type": {"state": state, "completed": state == "post"}},
        "competitions": [{"competitors": [side("home", home_score), side("away", away_score)]}],
    }


def test_scoreboard_has_no_score_when_missing_or_not_started() -> None:
    events = [_event("pre", "0", "0"), _event("in", None, ""), _event("post", "0", "2")]
    got = espn_league_live.parse_scoreboard({"events": events}, _resolve)
    assert [(m["home"]["score"], m["away"]["score"]) for m in got] == [(None, None), (None, None), (0, 2)]


def test_goal_without_minute_sorts_after_extra_time_goals() -> None:
    def goal(name: str, clock: dict | None) -> dict:
        return {
            "scoringPlay": True, "team": {"id": "1"}, "clock": clock,
            "participants": [{"athlete": {"shortName": name}}],
        }

    side = lambda where, tid: {"homeAway": where, "team": {"id": tid, "displayName": where}, "score": "1"}  # noqa: E731
    summary = {
        "header": {"competitions": [{"competitors": [side("home", "1"), side("away", "2")]}]},
        "keyEvents": [goal("NoClock", None), goal("Extra", {"value": 105 * 60})],
    }
    got = parse_espn_finished_summary(summary)
    assert got["details"]["scorers_home"] == "Extra 105′، NoClock"


def test_missing_assist_count_is_not_printed_as_none() -> None:
    def leaders(name: str, **value) -> dict:
        return {"name": name, "leaders": [{"athlete": {"displayName": "P"}, **value}]}

    home = {"homeAway": "home", "team": {"displayName": "A FC"},
            "leaders": [leaders("goals", value=3), leaders("assists")]}
    away = {"homeAway": "away", "team": {"displayName": "B FC"}}
    got = parse_espn_upcoming({"events": [{"competitions": [{"competitors": [home, away]}]}]})
    (player,) = got["key_players"].values()
    assert "None" not in player["s2"]


def test_fdo_scorer_without_goal_count_is_not_zero_goals(monkeypatch) -> None:
    from src.xgpedia import sync_enrichments

    saved: list[str] = []

    @contextmanager
    def fake_db():
        yield SimpleNamespace(execute=lambda sql, args: saved.append(args[2]))

    monkeypatch.setattr(sync_enrichments, "_sync_db", fake_db)
    raw = SimpleNamespace(
        payload={"scorers": [{"team": {"name": "Arsenal FC"}, "player": {"name": "P"}, "goals": None}]},
        provider="football-data-org", collected_at="2026-12-29T00:00:00Z",
    )
    sync_enrichments.sync_fdo_scorers(raw)
    assert "0 گل" not in saved[0]
