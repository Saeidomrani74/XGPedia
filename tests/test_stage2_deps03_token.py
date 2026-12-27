"""DEPS-03 — یک توکن football-data.org با دو نام؛ نام قدیمی مقدم است (U10/D92)."""
from __future__ import annotations

import pytest

OLD, NEW = "FOOTBALL_DATA_API_KEY", "FOOTBALL_DATA_ORG_TOKEN"
CASES = [({OLD: "old"}, "old"), ({NEW: "new"}, "new"), ({OLD: "old", NEW: "new"}, "old"), ({OLD: "  ", NEW: " new "}, "new"), ({}, "")]


@pytest.fixture(params=CASES, ids=["old", "new", "both", "blank-old", "none"])
def expected(request, monkeypatch) -> str:
    env, token = request.param
    for name in (OLD, NEW):
        monkeypatch.delenv(name, raising=False)
    for name, value in env.items():
        monkeypatch.setenv(name, value)
    return token


def test_shared_helper_and_top_scorers(expected: str) -> None:
    from src.xgpedia.config import football_data_token
    from src.xgpedia.providers.top_scorers_free import _get_fdo_token

    assert football_data_token() == _get_fdo_token() == expected


def test_fixtures_client(expected: str) -> None:
    from src.xgpedia.providers.base import ProviderError
    from src.xgpedia.providers.football_data_org import FootballDataOrg

    if not expected:
        with pytest.raises(ProviderError):
            FootballDataOrg()
    else:
        assert FootballDataOrg().token == expected


def test_standings_sends_the_resolved_token(expected: str, monkeypatch) -> None:
    from src.xgpedia.providers import standings_free as st

    sent: set[str] = set()

    def fake_get(url, headers=None, timeout=0.0):
        if headers and "X-Auth-Token" in headers:
            sent.add(headers["X-Auth-Token"])
        raise RuntimeError("offline")

    monkeypatch.setattr(st, "_http_get", fake_get)
    monkeypatch.setattr(st, "fetch_understat_league_xg", lambda *a, **k: {})
    monkeypatch.setattr(st, "fetch_fpl_premier_league_standings", lambda *a, **k: None)
    monkeypatch.setattr(st, "_LIVE_CACHE", {"ts": 0.0, "items": []})
    st.fetch_live_standings(force_refresh=True)
    assert sent == ({expected} if expected else set())


def test_gate3_health_reports_token(expected: str) -> None:
    from src.xgpedia.core.alerting import collect_gate3_health

    assert collect_gate3_health()["env_checks"][NEW] is bool(expected)


def test_scripts_read_both_names() -> None:
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    for rel in ("check_env.py", "tools/fetch_player_photos.py"):
        text = (root / rel).read_text(encoding="utf-8")
        assert OLD in text and NEW in text, rel
