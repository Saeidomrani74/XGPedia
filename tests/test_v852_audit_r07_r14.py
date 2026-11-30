"""تست‌های نسخهٔ v0.85.2: بستن موارد ممیزی R07/R08 و R12–R14."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.providers import base as base_mod
from src.xgpedia.providers.fpl_free import fetch_fpl_element_summary, fetch_fpl_live_event
from src.xgpedia.providers.player_profile_free import select_best_tsdb_soccer_player
from src.xgpedia.providers.players_rating_free import (
    hydrate_fpl_match_ratings,
    player_rating_composite_key,
)


def test_r07_r08_composite_player_fixture_key_and_combined_source():
    k1 = player_rating_composite_key(42, 9001)
    k2 = player_rating_composite_key(42, 9002)
    k3 = player_rating_composite_key(99, 9001)
    assert k1 == "9001:42"
    assert k1 != k2 and k1 != k3

    # Fallback when player_id is absent uses fixture_id + normalized name
    kf = player_rating_composite_key(None, 9001, fallback_name="  Bukayo Saka ")
    assert kf == "9001:name:bukayo saka"

    # Verify R08 combined source marker is wired in players_rating_free.py
    pr_src = Path("src/xgpedia/providers/players_rating_free.py").read_text(encoding="utf-8")
    assert "منبع ترکیبی" in pr_src
    assert "is_combined_source" in pr_src
    assert "fetch_fpl_live_event" in pr_src
    assert callable(hydrate_fpl_match_ratings)


def test_r12_unified_fpl_transport_helpers_exist():
    assert callable(fetch_fpl_live_event)
    assert callable(fetch_fpl_element_summary)


def test_r13_parse_retry_after_and_with_backoff_uses_retry_after_plus_jitter():
    assert base_mod.parse_retry_after("15") == 15.0
    assert base_mod.parse_retry_after("999", max_wait_sec=60.0) == 60.0
    assert base_mod.parse_retry_after(None) is None
    assert base_mod.parse_retry_after("not-a-date") is None

    slept: list[float] = []
    orig_sleep = base_mod.time.sleep
    base_mod.time.sleep = lambda s: slept.append(float(s))
    calls = {"n": 0}

    def _flaky():
        calls["n"] += 1
        if calls["n"] == 1:
            raise base_mod.ProviderError("429 rate limit", retry_after=7.0)
        return "ok"

    try:
        assert base_mod.with_backoff(_flaky, attempts=2, base_delay=2.0) == "ok"
        assert len(slept) == 1
        assert 7.0 < slept[0] <= 8.1
    finally:
        base_mod.time.sleep = orig_sleep

    fdo_src = Path("src/xgpedia/providers/football_data_org.py").read_text(encoding="utf-8")
    assert 'r.headers.get("Retry-After")' in fdo_src


def test_r14_thesportsdb_strict_name_and_club_matching():
    candidates = [
        {"strSport": "Basketball", "strPlayer": "Gabriel Jesus", "strTeam": "Arsenal"},
        {"strSport": "Soccer", "strPlayer": "Gabriel Jesus", "strTeam": "Palmeiras"},
        {"strSport": "Soccer", "strPlayer": "Gabriel Jesus", "strTeam": "Arsenal FC"},
    ]
    best = select_best_tsdb_soccer_player(candidates, player_name="Gabriel Jesus", club_name="Arsenal")
    assert best is not None
    assert best["strTeam"] == "Arsenal FC"

    # Wrong club homonym must be rejected instead of returning wrong player
    mismatch = select_best_tsdb_soccer_player(
        [{"strSport": "Soccer", "strPlayer": "Gabriel Jesus", "strTeam": "Flamengo"}],
        player_name="Gabriel Jesus",
        club_name="Arsenal",
    )
    assert mismatch is None

    # Non-soccer always rejected
    non_soccer = select_best_tsdb_soccer_player(
        [{"strSport": "American Football", "strPlayer": "Josh Allen", "strTeam": "Buffalo Bills"}],
        player_name="Josh Allen",
    )
    assert non_soccer is None
