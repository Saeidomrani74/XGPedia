"""D225: در هفتهٔ دوبل FPL آمار `live.stats` جمع دو بازی است، نه آمار یک بازی."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.xgpedia.providers import fpl_free, matchday_results_free as md
from src.xgpedia.providers import players_rating_free as pr

# بازی ۵۰ (موضوع تست) و بازی ۶۱ (بازی دوم تیم ۱ در همان هفته)
BOOT = {
    "teams": [{"id": 1, "name": "Arsenal", "short_name": "ARS"}, {"id": 2, "name": "Chelsea", "short_name": "CHE"}],
    "elements": [{"id": i, "team": 1 if i <= 6 else 2, "element_type": 3, "web_name": f"P{i}",
                  "first_name": "", "second_name": f"P{i}"} for i in range(1, 13)],
}


def _stats(**values) -> list[dict]:
    return [{"identifier": k, "value": v, "points": 0} for k, v in values.items()]


def _row(i: int) -> dict:
    """بازیکن تک‌بازی: جمع هفته همان آمار بازی ۵۰ است."""
    return {"id": i, "explain": [{"fixture": 50, "stats": _stats(minutes=90)}],
            "stats": {"minutes": 90, "bps": 10, "expected_goals": "0.10", "expected_assists": "0.00"}}


def _live() -> dict:
    double = {
        "id": 1,
        "explain": [{"fixture": 50, "stats": _stats(minutes=90, goals_scored=1)},
                    {"fixture": 61, "stats": _stats(minutes=45, goals_scored=2)}],
        "stats": {"minutes": 135, "bps": 90, "goals_scored": 3, "expected_goals": "1.40", "expected_assists": "0.30",
                  "yellow_cards": 1, "threat": "80.0"},
    }
    other_match_only = {
        "id": 2,
        "explain": [{"fixture": 50, "stats": _stats(minutes=0)},
                    {"fixture": 61, "stats": _stats(minutes=90)}],
        "stats": {"minutes": 90, "bps": 25, "expected_goals": "0.20"},
    }
    return {"elements": [double, other_match_only, *[_row(i) for i in range(3, 13)]]}


def _fixtures(kickoff: str = "") -> list[dict]:
    bps = {"identifier": "bps", "h": [{"element": 1, "value": 40}] + [{"element": i, "value": 10} for i in range(3, 7)],
           "a": [{"element": i, "value": 10} for i in range(7, 13)]}
    goals = {"identifier": "goals_scored", "h": [{"element": 1, "value": 1}], "a": []}
    return [{"id": 50, "event": 8, "team_h": 1, "team_a": 2, "team_h_score": 1, "team_a_score": 0,
             "finished": True, "kickoff_time": kickoff, "stats": [goals, bps]}]


def _hydrate(monkeypatch, fixtures: list[dict]) -> dict:
    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda **kw: BOOT)
    monkeypatch.setattr(fpl_free, "fetch_fpl_live_event", lambda gw, **kw: _live())
    monkeypatch.setattr(fpl_free, "fetch_fpl_fixtures", lambda **kw: fixtures)
    return pr.hydrate_players_rating_match({
        "provider": "fpl", "needs_summary_fetch": True, "fpl_event": 8, "fpl_team_h": 1, "fpl_team_a": 2,
        "fpl_fixture_id": 50, "home": {"xi": []}, "away": {"xi": []},
    })


def test_players_rating_uses_this_fixture_only(monkeypatch) -> None:
    out = _hydrate(monkeypatch, _fixtures())
    home = {p["name"]: p for p in out["home"]["xi"]}
    assert "P2" not in home  # فقط در بازی دیگر بازی کرده
    assert (home["P1"]["mins"], home["P1"]["g"], home["P1"]["yc"]) == (90, 1, 0)
    assert home["P1"]["rating"] == pr._fpl_bps_to_rating(40, 1, 0, True, 0, 0, 90)
    assert (out["homeXg"], out["awayXg"]) == (None, 0.6)  # xG بازی از جمع هفته جدا نمی‌شود


def test_players_rating_without_fixture_stats_stays_unhydrated(monkeypatch) -> None:
    out = _hydrate(monkeypatch, [])
    assert out["needs_summary_fetch"] is True and out["home"]["xi"] == []


def test_post_match_details_use_this_fixture_only() -> None:
    out = fpl_free.parse_fpl_match_post_details(BOOT, _fixtures(), _live(), "Arsenal", "Chelsea")
    assert out is not None
    top = out["motm"]
    assert (top["name"], top["rating"]) == ("P1", fpl_free._bps_to_rating(40, 1, 0))
    text = repr(out)
    assert "1.40" not in text and "1.70" not in text and "3 گل" not in text and "P2" not in text
    assert fpl_free.parse_fpl_match_post_details(
        BOOT, [{**_fixtures()[0], "stats": []}], _live(), "Arsenal", "Chelsea") is None


def test_matchday_results_use_this_fixture_only(monkeypatch) -> None:
    kickoff = (datetime.now(timezone.utc) - timedelta(hours=5)).strftime("%Y-%m-%dT%H:%M:%SZ")

    def fake_get(url: str, *args, **kwargs):
        if "bootstrap" in url:
            return BOOT
        return _live() if "/live/" in url else _fixtures(kickoff)

    monkeypatch.setattr(md, "_http_get_json", fake_get)
    monkeypatch.setattr(md, "_fetch_thesportsdb_pl_goals_and_ht", lambda *a: (None, []))
    monkeypatch.setattr(md, "_fetch_understat_match_goals_and_ht", lambda *a: (None, []))
    matches, motm = md._fetch_fpl_finished_24h_matches(datetime.now(timezone.utc))
    assert (matches[0]["home"]["xg"], matches[0]["away"]["xg"]) == (None, 0.6)
    assert motm is not None and motm["rating"] == f"{6.0 + 40 / 15 + 0.45:.1f}"
    assert "1 گل" in motm["stat"] and "xG" not in motm["stat"]
