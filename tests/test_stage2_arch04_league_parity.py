"""ARCH-04 — تطابق کلید‌به‌کلید خروجی پنج ارائه‌دهندهٔ لیگ ESPN با پیش از یکپارچه‌سازی.

`fixtures/arch04/expected.json` از روی کد پیش از refactor ساخته شده است
(`XGP_WRITE_ARCH04=1`). تغییر آن یعنی تغییر رفتار.
"""
from __future__ import annotations

import importlib
import io
import json
import os
import urllib.request
from pathlib import Path

import pytest

EXPECTED = Path(__file__).parent / "fixtures" / "arch04" / "expected.json"
LEAGUES = {
    "ucl": ("uefa.champions", "_UCL_CACHE", "_resolve_club_meta"),
    "laliga": ("esp.1", "_LL_CACHE", "_resolve_laliga_club"),
    "seriea": ("ita.1", "_SA_CACHE", "_resolve_seriea_club"),
    "bundesliga": ("ger.1", "_BL_CACHE", "_resolve_bundesliga_club"),
    "ligue1": ("fra.1", "_L1_CACHE", "_resolve_ligue1_club"),
}
CLUBS = [
    ("Arsenal", "ARS"), ("Real Madrid", "RMA"), ("Barcelona", "BAR"), ("Inter Milan", "INT"),
    ("Bayern Munich", "MUN"), ("Paris Saint-Germain", "PSG"), ("Juventus", "JUV"),
    ("Borussia Dortmund", "DOR"), ("Marseille", "MAR"), ("Unknown Rovers", ""), ("Nowhere FC", "NOW"),
]


def _entry(i: int, name: str, tla: str, complete: bool = False) -> dict:
    stats = {
        "points": 30 - 2 * i, "gamesPlayed": 12, "wins": 9 - i // 2, "ties": i % 3,
        "losses": i // 2, "pointsFor": 25 - i, "pointsAgainst": 8 + i, "rank": i + 1,
    }
    if i % 2 == 0:
        stats["pointDifferential"] = stats["pointsFor"] - stats["pointsAgainst"]
    if i == 9:
        stats.pop("rank")
    if i == 10 and not complete:
        stats = {}
    return {
        "team": {"displayName": name, "abbreviation": tla},
        "stats": [{"name": k, "value": v} for k, v in stats.items()] + ["junk"],
    }


def _standings(complete: bool = False) -> dict:
    first = [_entry(i, n, t, complete) for i, (n, t) in enumerate(CLUBS)]
    second = [_entry(0, "Second Group FC", "SGF")]
    return {"children": [{}, {"standings": {"entries": first}}, {"standings": {"entries": second}}]}


def _side(where: str, name: str, tla: str, score) -> dict:
    side = {"homeAway": where, "team": {"displayName": name, "abbreviation": tla}}
    if score is not None:
        side["score"] = score
    return side


def _scoreboard() -> dict:
    return {"events": [
        {"id": "1", "date": "2026-12-20T18:00Z", "status": {"type": {"completed": True, "shortDetail": "FT"}},
         "competitions": [{"competitors": [_side("home", "Arsenal", "ARS", "2"), _side("away", "Juventus", "JUV", "1")]}]},
        {"date": "2026-12-21T18:00Z", "status": {"type": {"description": "Scheduled"}},
         "competitions": [{"competitors": [_side("away", "Nowhere FC", "", None), _side("home", "Real Madrid", "RMA", None)]}]},
        {"id": "3", "competitions": []},
        {"id": "4", "competitions": [{"competitors": [_side("home", "Arsenal", "ARS", "0")]}]},
    ]}


def _snapshot(league: str) -> dict:
    slug = LEAGUES[league][0]
    module = importlib.import_module(f"src.xgpedia.providers.{league}_live_free")
    calls: list[tuple] = []
    complete = [False]

    def fake(url, health_key, *, force_refresh=False, timeout=6.5):
        calls.append((url, health_key, force_refresh))
        return _standings(complete[0]) if url.endswith("standings") else _scoreboard()

    original = module._espn_get_json
    module._espn_get_json = fake
    try:
        out = {
            "standings": getattr(module, f"fetch_{league}_standings")(),
            "scoreboard": getattr(module, f"fetch_{league}_scoreboard")(force_refresh=True),
        }
        complete[0] = True
        out["wrapup"] = getattr(module, f"build_{league}_matchweek_wrapup")()
        module._espn_get_json = lambda *a, **k: None
        out["no_data"] = [
            getattr(module, f"fetch_{league}_standings")(),
            getattr(module, f"fetch_{league}_scoreboard")(),
            getattr(module, f"build_{league}_matchweek_wrapup")(),
        ]
    finally:
        module._espn_get_json = original
    assert all(slug in url for url, _, _ in calls)
    out["calls"] = calls
    return json.loads(json.dumps(out, ensure_ascii=False))


@pytest.mark.parametrize("league", list(LEAGUES))
def test_league_output_matches_recorded_baseline(league: str) -> None:
    got = _snapshot(league)
    if os.environ.get("XGP_WRITE_ARCH04"):
        data = json.loads(EXPECTED.read_text(encoding="utf-8")) if EXPECTED.exists() else {}
        data[league] = got
        EXPECTED.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    expected = json.loads(EXPECTED.read_text(encoding="utf-8"))[league]
    assert got == expected


@pytest.mark.parametrize("league", list(LEAGUES))
def test_cache_cooldown_and_failure_behaviour(league: str, monkeypatch) -> None:
    from src.xgpedia.core import api_health

    _, cache_name, _ = LEAGUES[league]
    module = importlib.import_module(f"src.xgpedia.providers.{league}_live_free")
    events: list[tuple] = []
    cooling = [False]
    monkeypatch.setattr(api_health, "is_cooling", lambda key: cooling[0])
    monkeypatch.setattr(api_health, "record_success", lambda key, ms: events.append(("ok", key)))
    monkeypatch.setattr(api_health, "record_failure", lambda key, msg, **kw: events.append(("fail", key, msg, kw)))

    def urlopen(req, timeout):
        events.append(("open", req.full_url, timeout, req.get_header("User-agent") == module.USER_AGENT))
        if "bad" in req.full_url:
            raise OSError("boom")
        return io.BytesIO(b'{"a": 1}')

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    cache = getattr(module, cache_name)
    monkeypatch.setattr(module, cache_name, cache)
    cache.clear()

    assert module._espn_get_json("https://x/good", "k") == {"a": 1}
    assert module._espn_get_json("https://x/good", "k") == {"a": 1}
    assert [e[0] for e in events] == ["open", "ok"] and events[0][2:] == (6.5, True)
    assert "https://x/good" in cache
    module._espn_get_json("https://x/good", "k", force_refresh=True)
    assert [e[0] for e in events].count("open") == 2
    assert module._espn_get_json("https://x/bad", "k") is None
    assert events[-1] == ("fail", "k", "OSError: boom", {"base_cooldown": 120.0})
    cooling[0] = True
    before = len(events)
    assert module._espn_get_json("https://x/other", "k") is None
    assert len(events) == before
    cache.clear()


def test_the_five_caches_stay_separate() -> None:
    caches = [
        getattr(importlib.import_module(f"src.xgpedia.providers.{lg}_live_free"), LEAGUES[lg][1])
        for lg in LEAGUES
    ]
    assert len({id(c) for c in caches}) == 5


@pytest.mark.parametrize("league", list(LEAGUES))
def test_league_module_delegates_to_the_shared_base(league: str) -> None:
    module = importlib.import_module(f"src.xgpedia.providers.{league}_live_free")
    source = Path(module.__file__).read_text(encoding="utf-8")
    assert "espn_league_live" in source
    assert "urlopen" not in source and '"points"' not in source
