"""PERF-15: فهرست shot map یک بار `init_db` می‌زند و همان نتیجهٔ جستجوی تک‌به‌تک را دارد."""
from __future__ import annotations

import json

from src.xgpedia import db as dbmod
from src.xgpedia.providers import opta_hub

_CLUBS = ["Arsenal FC", "Chelsea FC", "Liverpool FC", "Everton FC"]


def _seed() -> None:
    dbmod.init_db()
    shots = [[50.0, 30.0, 0.2, "goal", "A", 10]]
    with dbmod.db() as conn:
        for i, (h, a) in enumerate([(0, 1), (2, 3), (1, 0), (3, 2), (0, 2)]):
            fid, day = f"t:{i}", f"2026-09-{10 + i:02d}T15:00:00+00:00"
            conn.execute(
                "INSERT INTO fixtures (fixture_id, provider, competition, season, kickoff_utc, home_team,"
                " away_team, status, collected_at) VALUES (?,'t','Premier League','2026',?,?,?,'finished',?)",
                (fid, day, _CLUBS[h], _CLUBS[a], day))
            for team, xg in ((_CLUBS[h], 1.0 + i / 10), (_CLUBS[a], 0.5)):
                for metric, value in (("expected_goals", xg), ("goals", i % 3)):
                    conn.execute("INSERT INTO fixture_statistics (fixture_id, team, metric, value, provider,"
                                 " collected_at) VALUES (?,?,?,?,'fotmob',?)", (fid, team, metric, value, day))
            conn.execute("INSERT INTO fixture_post_match VALUES (?,?,'fotmob',?)",
                         (fid, json.dumps({"home_shots": shots, "away_shots": shots}), day))


def test_one_init_db_and_same_xg_as_public_lookup(tmp_path, monkeypatch) -> None:
    monkeypatch.setattr(dbmod, "DATABASE_PATH", tmp_path / "p15.sqlite")
    _seed()
    calls: list[int] = []
    real = dbmod.init_db
    monkeypatch.setattr(opta_hub, "init_db", lambda: calls.append(1) or real())
    items = opta_hub.list_db_shotmap_matches()
    assert len(items) == 5
    assert len(calls) == 1
    for item in items:
        opta = opta_hub.lookup_db_match_opta(item["home"]["name_en"], item["away"]["name_en"])
        assert (item["home"]["xg"], item["away"]["xg"]) == (round(opta["home_xg"], 2), round(opta["away_xg"], 2))
