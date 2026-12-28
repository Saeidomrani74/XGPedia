"""PERF-07: کوئری مردهٔ گل‌ها حذف شد و خروجی فهرست shot map تغییری نکرد."""
from __future__ import annotations

import json
import sqlite3

from src.xgpedia import db as dbmod
from src.xgpedia.providers import opta_hub


def _seed() -> None:
    dbmod.init_db()
    day = "2026-09-12T15:00:00+00:00"
    shots = [[50.0, 30.0, 0.2, "goal", "A", 10]]
    with dbmod.db() as conn:
        conn.execute(
            "INSERT INTO fixtures (fixture_id, provider, competition, season, kickoff_utc, home_team, away_team,"
            " status, collected_at) VALUES ('t:1','t','Premier League','2026',?,'Arsenal FC','Chelsea FC',"
            "'finished',?)", (day, day))
        for team, goals in (("Arsenal FC", 2), ("Chelsea FC", 1)):
            for metric, value in (("expected_goals", 1.2), ("goals", goals)):
                conn.execute("INSERT INTO fixture_statistics (fixture_id, team, metric, value, provider,"
                             " collected_at) VALUES ('t:1',?,?,?,'fotmob',?)", (team, metric, value, day))
        conn.execute("INSERT INTO fixture_post_match VALUES ('t:1',?,'fotmob',?)",
                     (json.dumps({"home_shots": shots, "away_shots": shots, "xg_provider": "fotmob"}), day))


def test_goals_come_from_metrics_and_no_discarded_query(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dbmod, "DATABASE_PATH", tmp_path / "p07.sqlite")
    _seed()
    queries: list[str] = []
    real = sqlite3.connect

    def traced(*args, **kwargs):
        conn = real(*args, **kwargs)
        conn.set_trace_callback(queries.append)
        return conn

    monkeypatch.setattr(sqlite3, "connect", traced)
    items = opta_hub.list_db_shotmap_matches()
    assert len(items) == 1
    assert (items[0]["home"]["goals"], items[0]["away"]["goals"]) == (2, 1)
    assert not [q for q in queries if "SELECT value FROM fixture_statistics" in q]
