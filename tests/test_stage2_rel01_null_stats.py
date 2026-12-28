"""REL-01 — مقدار NULL در fixture_statistics نه میانگین را می‌شکند و نه صفر حساب می‌شود."""
from __future__ import annotations

import sqlite3

import pytest

from src.xgpedia import db as db_mod
from src.xgpedia import sync

XG, CSV = "expected_goals", sync.PRIMARY_STATS_PROVIDER


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.executescript(db_mod.SCHEMA.replace("PRAGMA journal_mode=WAL;", ""))
    yield c
    c.close()


def _match(c, i, stats):
    fid = f"t:{i}"
    c.execute(
        "INSERT INTO fixtures (fixture_id, provider, competition, season, kickoff_utc, home_team, away_team, status, collected_at)"
        " VALUES (?, 't', 'PL', '2026-27', ?, 'A', 'B', 'finished', 'now')",
        (fid, f"2026-09-{i:02d}T12:00:00Z"),
    )
    for team, metric, value in stats:
        c.execute(
            "INSERT INTO fixture_statistics (fixture_id, team, metric, value, provider, collected_at) VALUES (?,?,?,?,?,'now')",
            (fid, team, metric, value, CSV),
        )


@pytest.mark.parametrize(
    "fn,team,metric",
    [
        (sync._team_xg_avg, "A", XG),
        (sync._team_corners_avg, "A", "corner_kicks"),
        (sync._team_sot_avg, "A", "shots_on_target"),
        (sync._team_xga_avg, "B", XG),
    ],
)
def test_average_skips_null_rows(conn, fn, team, metric):
    for i, value in enumerate([1.0, None, 3.0], start=1):
        _match(conn, i, [("A", metric, value)])
    got = fn(conn, team, "2027-01-01")
    assert (got["n"], got["avg"]) == (2, 2.0)


def test_series_skips_null_rows(conn):
    for i, value in enumerate([1.0, None, 3.0], start=1):
        _match(conn, i, [("A", XG, value)])
    assert sync._team_xg_series(conn, "A", "2027-01-01") == [1.0, 3.0]


def test_only_null_values_mean_no_data(conn):
    _match(conn, 1, [("A", XG, None)])
    assert sync._team_xg_avg(conn, "A", "2027-01-01") is None
    assert sync._team_xg_series(conn, "A", "2027-01-01") is None


def test_form_counts_only_matches_with_both_scores(conn):
    _match(conn, 1, [("A", "goals", 2), ("B", "goals", 0)])
    _match(conn, 2, [("A", "goals", 1), ("B", "goals", None)])
    assert sync.last5_from_db(conn, "A", "2027-01-01") == {"n": 1, "points": 3, "goals_for": 2, "goals_against": 0}
