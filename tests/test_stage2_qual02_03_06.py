"""G4-B — کاهش تکرار بدون تغییر رفتار (QUAL-02/03/06)."""
from __future__ import annotations

import sqlite3

import pytest

from src.xgpedia import sync


def _db(rows: list[tuple[str, str, str, float]]) -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute("CREATE TABLE fixtures (fixture_id, status, kickoff_utc, home_team, away_team)")
    conn.execute("CREATE TABLE fixture_statistics (fixture_id, metric, provider, team, value)")
    for i, (metric, provider, day, value) in enumerate(rows):
        conn.execute("INSERT INTO fixtures VALUES (?,?,?,?,?)", (i, "finished", day, "A", f"B{i}"))
        conn.execute("INSERT INTO fixture_statistics VALUES (?,?,?,?,?)", (i, metric, provider, "A", value))
    return conn


@pytest.mark.parametrize(
    ("metric", "wrapper"),
    [("corner_kicks", sync._team_corners_avg), ("shots_on_target", sync._team_sot_avg)],
)
def test_qual02_one_query_for_both_metrics(metric: str, wrapper) -> None:
    fallback = sync._FALLBACK_GOAL_PROVIDERS[0]
    primary = _db([(metric, sync.PRIMARY_STATS_PROVIDER, "2026-01-01", 4), (metric, fallback, "2026-01-02", 9)])
    only_fallback = _db([(metric, fallback, "2026-01-02", 9)])
    for conn, avg in ((primary, 4), (only_fallback, 9)):
        expected = {"n": 1, "avg": avg}
        assert wrapper(conn, "A", "2026-02-01") == expected
        assert sync._team_metric_avg(conn, "A", metric, "2026-02-01") == expected
    assert wrapper(_db([]), "A", "2026-02-01") is None


def test_qual03_both_sides_share_one_parser() -> None:
    from types import SimpleNamespace

    from src.xgpedia.providers import this_or_that_free as tot

    draft = SimpleNamespace(
        title="*کدام؟*", caption="رأی بده", source_note="دوئل", uncertainties=[],
        bullets=["A: علی | مهاجم | al-i | تیز، تند، دقیق، اضافه", "b: رضا | هافبک | *** |"],
    )
    out = tot.generate_ai_debate_proposal(llm_provider=SimpleNamespace(generate=lambda *_: draft))
    a, b = out["a"], out["b"]
    assert (a["name"], a["sub"], a["code"], a["tags"]) == ("علی", "مهاجم", "ALI", ["تیز", "تند", "دقیق"])
    assert (b["name"], b["sub"], b["code"], b["tags"]) == ("رضا", "هافبک", "B", ["خلاقیت", "سرعت", "دریبل"])
    assert callable(tot._apply_side_line)


def test_qual06_radar_card_keys_are_plain_literals() -> None:
    from pathlib import Path

    from src.xgpedia.render.card_kit import transfer_radar_card

    assert "chr(" not in Path(transfer_radar_card.__file__).read_text(encoding="utf-8")
