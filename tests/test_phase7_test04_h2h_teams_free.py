"""فاز ۷ / TEST-04 (الف) — characterization برای ``providers/h2h_teams_free``. شبکه جعل می‌شود."""
from __future__ import annotations

import io
import json
import time

import pytest

from src.xgpedia.providers import h2h_teams_free as h2h
from src.xgpedia.providers import pl_picker_free


def _event(ev_id="10", name="Chelsea at Arsenal", date="2026-09-05T14:00Z", venue="Emirates", sides=("home", "away")) -> dict:
    teams = (
        {"id": "359", "displayName": "Arsenal", "abbreviation": "ARS", "color": "e20520", "logo": "a.png"},
        {"id": "363", "displayName": "Chelsea", "abbreviation": "CHE", "color": "144992"},
    )
    return {"id": ev_id, "name": name, "date": date, "competitions": [{
        "venue": {"fullName": venue},
        "competitors": [{"homeAway": side, "team": team} for side, team in zip(sides, teams)],
    }]}


@pytest.fixture
def api(monkeypatch: pytest.MonkeyPatch):
    """``api.payload(url)`` پاسخ را می‌دهد؛ ``api.urls`` درخواست‌ها."""

    class Api:
        urls: list[str] = []
        payload = staticmethod(lambda url: {})

    state = Api()
    state.urls = []

    def fake(url, *, headers=None, timeout=8.0):
        state.urls.append(url)
        return state.payload(url)

    monkeypatch.setattr(h2h, "_http_get_json", fake)
    monkeypatch.setitem(h2h._LIVE_CACHE, "ts", 0.0)
    monkeypatch.setitem(h2h._LIVE_CACHE, "items", [])
    monkeypatch.setattr(pl_picker_free, "build_smart_pl_h2h_team_suggestions", lambda **_k: [])
    return state


def _fail(_url):
    raise OSError("down")


def _parse(api) -> list[dict]:
    return h2h._parse_espn_scoreboard_fixtures("eng.1", "لیگ برتر", "Premier League", "20260901-20260907")


# ── HTTP و اسکوربورد ────────────────────────────────────────────────────────


def test_http_get_json_merges_headers(monkeypatch: pytest.MonkeyPatch) -> None:
    seen = {}

    def fake_urlopen(req, timeout):
        seen.update(url=req.full_url, headers=dict(req.header_items()), timeout=timeout)
        return io.BytesIO(json.dumps({"ok": 1}).encode())

    monkeypatch.setattr(h2h.urllib.request, "urlopen", fake_urlopen)
    assert h2h._http_get_json("https://x.test/a", headers={"X-Auth-Token": "t"}, timeout=2) == {"ok": 1}
    assert seen["headers"]["X-auth-token"] == "t" and seen["headers"]["User-agent"] == h2h.USER_AGENT
    assert (seen["url"], seen["timeout"]) == ("https://x.test/a", 2)


def test_scoreboard_item_has_no_invented_numbers(api) -> None:
    api.payload = lambda url: {"events": [_event()]}
    [item] = _parse(api)

    assert api.urls == ["https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/scoreboard?dates=20260901-20260907"]
    assert item["id"] == "espn_h2h_eng.1_10"
    assert (item["home"]["code"], item["away"]["code"]) == ("ARS", "CHE")
    assert (item["stadiumScope"], item["home"]["logoUrl"], item["away"]["logoUrl"]) == ("Emirates", "a.png", "")
    assert item["draws"] is None and item["recent"] == [] and item["_hydrated"] is False
    for side in ("home", "away"):
        for key in ("wins", "goals", "xgPerMatch", "cleanSheets", "last10WinPct", "king"):
            assert item[side][key] is None, (side, key)


def test_scoreboard_skips_unusable_events(api) -> None:
    api.payload = lambda url: {"events": [
        "junk", _event(ev_id=""), _event(name="NFL Super Bowl"), {"id": "1", "competitions": []},
        _event(sides=("home", "home")), _event(ev_id="99"),
    ]}
    assert [i["espn_event_id"] for i in _parse(api)] == ["99"]


def test_scoreboard_error_gives_empty_list(api) -> None:
    api.payload = _fail
    assert _parse(api) == []


# ── فهرست زنده ──────────────────────────────────────────────────────────────


def test_live_list_sorts_merges_skips_failed_league_and_caches(api, monkeypatch: pytest.MonkeyPatch) -> None:
    first, second = (lg[0] for lg in h2h.ESPN_SOCCER_LEAGUES[:2])

    def payload(url):
        if f"/{first}/" in url:
            return {"events": [_event(ev_id="late", date="2026-09-09T00:00Z")]}
        if f"/{second}/" in url:
            return {"events": [_event(ev_id="early", date="2026-09-02T00:00Z")]}
        raise OSError("down")

    api.payload = payload
    monkeypatch.setattr(pl_picker_free, "build_smart_pl_h2h_team_suggestions",
                        lambda **_k: [{"id": "smart", "event_date": "2026-09-05"}])

    items = h2h.fetch_live_h2h_teams_items()
    assert [i.get("espn_event_id") or i["id"] for i in items] == ["early", "smart", "late"]
    calls = len(api.urls)
    assert calls == len(h2h.ESPN_SOCCER_LEAGUES[:8])

    assert len(h2h.fetch_live_h2h_teams_items(limit=2)) == 2
    assert len(api.urls) == calls  # کش تازه
    h2h.fetch_live_h2h_teams_items(force_refresh=True)
    assert len(api.urls) == 2 * calls
    h2h._LIVE_CACHE["ts"] = time.time() - h2h._CACHE_TTL_SEC - 1
    h2h.fetch_live_h2h_teams_items()
    assert len(api.urls) == 3 * calls


def test_list_all_puts_live_before_presets(api) -> None:
    presets = h2h.load_h2h_teams_presets()
    assert presets and h2h.list_all_h2h_teams_items(include_live=False) == presets
    assert api.urls == []
    api.payload = lambda url: {"events": [_event()]} if "/eng.1/" in url else {}
    items = h2h.list_all_h2h_teams_items()
    assert items[-len(presets):] == presets and len(items) > len(presets)


# ── سوابق تقابل ─────────────────────────────────────────────────────────────


def _item(**extra) -> dict:
    stats = dict.fromkeys(("wins", "goals", "cleanSheets", "last10WinPct"))
    return {"espn_slug": "eng.1", "espn_event_id": "10", "competition": "لیگ برتر", "draws": None,
            "home": {"id": "1", "name": "الف", **stats}, "away": {"id": "2", "name": "ب", **stats}, **extra}


def _game(gid, hid, aid, hs, as_, date="2025-03-01T00:00Z") -> dict:
    return {"id": gid, "homeTeamId": hid, "awayTeamId": aid,
            "homeTeamScore": hs, "awayTeamScore": as_, "gameDate": date}


def test_hydrate_tallies_from_current_home_side(api) -> None:
    games = [
        _game("g1", "1", "2", "3", "0"),
        _game("g2", "2", "1", "0", "1", "2024-10-01"),  # «الف» مهمان و برنده
        _game("g3", "2", "1", "2", "0", "2024-02-01"),  # «الف» مهمان و بازنده
        _game("g4", "1", "2", "1", "1", "2023-02-01"),
        _game("g1", "1", "2", "3", "0"),  # تکراری
        _game("g5", "1", "2", None, "1"),  # گل نامعلوم ≠ صفر
        _game("g6", "1", "2", "x", "1"),
        _game("g7", "8", "9", "5", "5"),  # تقابل دیگر
    ]
    api.payload = lambda url: {"headToHeadGames": [{"events": games[:4]}, {"events": games[4:]}, "junk"]}
    item = h2h.hydrate_h2h_teams_item(_item())

    assert api.urls == ["https://site.api.espn.com/apis/site/v2/sports/soccer/eng.1/summary?event=10"]
    home, away = item["home"], item["away"]
    assert (home["wins"], item["draws"], away["wins"]) == (2, 1, 1)
    assert (home["goals"], away["goals"]) == (5, 3)
    assert (home["cleanSheets"], away["cleanSheets"]) == (2, 1)
    assert (home["last10WinPct"], away["last10WinPct"]) == (50, 25)
    assert (home["biggestWin"], away["biggestWin"]) == ("3 - 0", "2 - 0")
    assert [(r["score"], r["res"], r["venue"]) for r in item["recent"]] == [
        ("3 - 0", "H", "الف"), ("1 - 0", "H", "ب"), ("0 - 2", "A", "ب"), ("1 - 1", "D", "الف")]
    assert all(r["hxg"] is None and r["axg"] is None for r in item["recent"])
    assert [m["label"] for m in item["momentum8"]] == ["2023", "2024", "2024", "2025"]
    assert [(d["h"], d["a"]) for d in item["dna"]] == [(1.25, 0.75), (2, 1), (50, 25), (2, 1)]
    assert item["round"] == "بررسی 4 تقابل رسمی اخیر (ESPN)" and item["_hydrated"] is True


def test_hydrate_keeps_five_recent_and_eight_momentum(api) -> None:
    games = [_game(f"g{i}", "1", "2", "1", "0") for i in range(10)]
    api.payload = lambda url: {"headToHeadGames": [{"events": games}]}
    item = h2h.hydrate_h2h_teams_item(_item())
    assert (item["home"]["wins"], len(item["recent"]), len(item["momentum8"])) == (10, 5, 8)
    assert item["away"]["biggestWin"] == "—"


@pytest.mark.parametrize("events", [[], [_game("g", "8", "9", "1", "0")]], ids=["empty", "unrelated"])
def test_hydrate_without_history_keeps_stats_none(api, events: list) -> None:
    api.payload = lambda url: {"headToHeadGames": [{"events": events}]}
    item = h2h.hydrate_h2h_teams_item(_item())
    assert item["draws"] is None and item["home"]["wins"] is None and item["away"]["goals"] is None
    assert "recent" not in item and item["_hydrated"] is True


@pytest.mark.parametrize("extra", [{"is_preset": True}, {"_hydrated": True}, {"espn_slug": ""}, {"espn_event_id": ""}])
def test_hydrate_skips_without_request(api, extra: dict) -> None:
    item = _item(**extra)
    before = json.dumps(item, sort_keys=True)
    assert h2h.hydrate_h2h_teams_item(item) is item
    assert api.urls == [] and json.dumps(item, sort_keys=True) == before


def test_hydrate_failure_can_be_retried(api) -> None:
    api.payload = _fail
    item = h2h.hydrate_h2h_teams_item(_item())
    assert not item.get("_hydrated") and item["home"]["wins"] is None
