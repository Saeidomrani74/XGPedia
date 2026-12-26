"""BUG-03 — `_http_get_json` فقط بدنه (یا None) برمی‌گرداند، نه جفت (status, body)."""
from src.xgpedia.providers import xg_engine

_SCOREBOARD = {"events": [{"id": "77", "competitions": [{"competitors": [
    {"homeAway": "home", "team": {"displayName": "Lyon"}},
    {"homeAway": "away", "team": {"displayName": "Porto"}},
]}]}]}


def test_valid_payloads_reach_the_parser(monkeypatch):
    from src.xgpedia.providers import espn_free

    monkeypatch.setattr(xg_engine, "_http_get_json", lambda url, **k: _SCOREBOARD if "?dates=" in url else {"ok": 1})
    monkeypatch.setattr(espn_free, "parse_espn_finished_summary", lambda *a, **k: {
        "home_stats": {"expected_goals": 1.4}, "away_stats": {"expected_goals": 0.6}})
    res = xg_engine.fetch_espn_uefa_match_xg("Lyon", "Porto", "2026-12-10", competition="UEFA Europa League")
    assert res == {"provider": "espn-summary", "home_xg": 1.4, "away_xg": 0.6, "event_id": "77"}


def test_missing_payload_returns_none(monkeypatch):
    monkeypatch.setattr(xg_engine, "_http_get_json", lambda url, **k: None)
    assert xg_engine.fetch_espn_uefa_match_xg("Lyon", "Porto", "2026-12-10", competition="UEFA Europa League") is None
