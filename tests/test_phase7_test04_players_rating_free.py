"""TEST-04 (ب): رفتار فعلی `players_rating_free` (بدون شبکه؛ پاسخ‌ها ساختگی‌اند).

چند انتظار رفتار مغایر `null ≠ 0` را عمداً پین می‌کنند (نشان‌خورده با «رفتار فعلی»).
"""
from __future__ import annotations

import io
import json
import urllib.request
from datetime import datetime, timedelta, timezone

import pytest

from src.xgpedia.editorial import llm_provider
from src.xgpedia.providers import fpl_free, opta_hub
from src.xgpedia.providers import players_rating_free as pr

NOW = datetime(2026, 10, 2, 20, 0, tzinfo=timezone.utc)


def iso(moment: datetime) -> str:
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def side(where: str, name: str, score="1", **team) -> dict:
    return {"homeAway": where, "score": score, "team": {"displayName": name, **team}}


def event(eid="1", *, home="Arsenal", away="Chelsea", ko=None, state="post", hg="2", ag="1") -> dict:
    return {"id": eid, "competitions": [{
        "date": ko or iso(NOW - timedelta(hours=3)),
        "status": {"type": {"state": state, "completed": state == "post"}},
        "venue": {"fullName": "Emirates"},
        "competitors": [side("home", home, hg), side("away", away, ag)],
    }]}


def scoreboard(*events: dict, now: datetime = NOW) -> list[dict]:
    return pr.parse_espn_scoreboard_finished_24h(
        {"events": list(events)}, league_slug="eng.1", league_fa="لیگ", league_en="PREMIER LEAGUE", now_utc=now
    )


def player(name: str, pos="M", *, starter=True, jersey="8", **extra) -> dict:
    return {"athlete": {"shortName": name, "displayName": f"{name} Full"}, "jersey": jersey,
            "position": {"abbreviation": pos}, "starter": starter, **extra}


def squad(prefix: str) -> list[dict]:
    lines = ["G"] + ["D"] * 4 + ["M"] * 3 + ["F"] * 3
    return [player(f"{prefix}{i}", pos) for i, pos in enumerate(lines)]


def summary(home_roster=None, away_roster=None, **header) -> dict:
    return {
        "header": {"competitions": [{"competitors": [side("home", "Arsenal", "2"), side("away", "Chelsea", "0")]}],
                   **header},
        "rosters": [{"homeAway": "home", "formation": "4-3-3", "roster": home_roster or squad("H")},
                    {"homeAway": "away", "roster": away_roster or squad("A")}],
    }


def parse(payload: dict):
    return pr.parse_espn_match_summary(
        payload, league_slug="eng.1", league_fa="لیگ", league_en="PREMIER LEAGUE", event_id="5"
    )


def test_http_get_json_sends_user_agent(monkeypatch) -> None:
    seen: dict[str, object] = {}

    def urlopen(req, timeout):
        seen.update(agent=req.get_header("User-agent"), timeout=timeout)
        return io.BytesIO(b'{"a": 1}')

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    assert pr._http_get_json("https://example.invalid", timeout=3.0) == {"a": 1}
    assert seen == {"agent": pr.USER_AGENT, "timeout": 3.0}


def test_club_meta_position_codes_and_columns() -> None:
    assert pr._resolve_club_meta("Arsenal FC")[1] == "ARS"
    assert pr._resolve_club_meta("Real Betis", "BET", "00954c") == ("Real Betis", "BET", "#00954c", "#FFFFFF")
    assert pr._resolve_club_meta("", "", "bad") == ("FC", "FC", "#38BDF8", "#FFFFFF")
    assert [pr._pos_to_line_code(p) for p in ("G", "D", "RB", "M", "AM", "F", "ST", "")] == [
        ("GK", 0), ("CB", 1), ("RB", 1), ("CM", 2), ("AM", 2), ("ST", 3), ("ST", 3), ("CM", 2)]
    squad_ = [{"line": 0}, {"line": 1}, {"line": 1}, {"line": 1}]
    pr._assign_cols(squad_)
    assert [p["col"] for p in squad_] == [0.5, 0.14, 0.5, 0.86]


@pytest.mark.parametrize(
    ("kwargs", "rating"),
    [
        ({"is_winner": True}, 6.9),
        ({"is_draw": True}, 6.6),
        ({}, 6.2),
        ({"goals": 1, "assists": 1}, 7.8),
        ({"is_draw": True, "goals": 2}, 8.5),
        ({"line": 0, "conceded": 0}, 6.7),
        ({"line": 1, "conceded": 3}, 5.7),
        ({"yc": 1, "rc": 1}, 4.8),
        ({"is_winner": True, "goals": 5}, 9.7),
        ({"bps": 22.4}, 7.6),
        ({"bps": 22.4, "goals": 1, "assists": 1}, 8.0),
    ],
)
def test_event_rating(kwargs, rating) -> None:
    base = {"is_winner": False, "is_draw": False, "goals": 0, "assists": 0, "yc": 0, "rc": 0,
            "conceded": 1, "line": 2}
    assert pr._derive_rating_from_events(**{**base, **kwargs}) == rating


def test_finished_window() -> None:
    check = lambda ko: pr.is_finished_within_24h(ko, now_utc=NOW)  # noqa: E731
    assert check(iso(NOW - timedelta(hours=3))) == (True, 3900.0)
    assert check(iso(NOW - timedelta(minutes=90))) == (True, 1.0)
    assert check(iso(NOW - timedelta(hours=27)))[0] is False
    assert check(iso(NOW + timedelta(hours=1))) == (False, -1.0)
    assert check("") == check("junk") == (False, -1.0)
    assert check("2026-10-02T17:00:00") == (True, 3900.0)  # بدون منطقهٔ زمانی = UTC


def test_scoreboard_keeps_only_finished_football_in_window() -> None:
    out = scoreboard(
        event("1"),
        event("2", state="in"),
        event("3", ko=iso(NOW - timedelta(days=3))),
        event("4", home="Dallas NFL"),
        event("5", hg="x"),
        event(""),
        {"id": "6"},
        "junk",
    )
    assert [m["espn_event_id"] for m in out] == ["1"]
    match = out[0]
    assert (match["homeGoals"], match["awayGoals"], match["homeXg"], match["stadium"]) == (2, 1, None, "Emirates")
    assert match["needs_summary_fetch"] is True and match["id"] == "espn_eng.1_1"
    assert pr.parse_espn_scoreboard_finished_24h(None, league_slug="a", league_fa="b", league_en="c") == []


@pytest.mark.parametrize("missing", [None, ""])
def test_missing_score_is_never_zero(missing) -> None:
    assert scoreboard(event("1", hg=missing)) == []
    assert scoreboard(event("1", ag=missing)) == []
    payload = summary()
    payload["header"]["competitions"][0]["competitors"][0]["score"] = missing
    assert parse(payload) is None


def test_real_zero_score_is_kept() -> None:
    assert scoreboard(event("1", hg=0, ag="0"))[0]["homeGoals"] == 0


def test_summary_builds_lineups_events_and_motm() -> None:
    home = squad("H")
    home[9] = player("Saka", "F", plays=[{"scoringPlay": True, "clock": {"displayValue": "23'"}},
                                          {"yellowCard": True}], stats=[{"name": "goalAssists", "value": 1}],
                     subbedOut=True)
    home += [
        player("Sub1", "M", starter=False, subbedIn=True,
               plays=[{"substitution": True, "clock": {"displayValue": "60'"}}]),
        player("Bench", "M", starter=False),
        {"athlete": {}},
    ]
    out = parse(summary(home, week=7, season={"year": 2026}))
    xi = out["home"]["xi"]
    saka = next(p for p in xi if p["name"] == "Saka")
    assert (saka["g"], saka["a"], saka["yc"], saka["sub"], saka["motm"], saka["rating"]) == (1, 1, 1, 1, 1, 8.2)
    assert [p["motm"] for p in xi + out["away"]["xi"]].count(1) == 1
    assert [(s["name"], s["min"]) for s in out["home"]["subs"]] == [("Sub1", "60'")]
    assert (out["home"]["formation"], out["homeScorers"], out["awayScorers"]) == ("4-3-3", "Saka 23'", "—")
    assert (out["season"], out["weekCode"], out["needs_summary_fetch"]) == ("26/27", "W7", False)


def test_summary_leaves_missing_numbers_empty() -> None:
    home = squad("H")
    home[0] = player("Keeper", "G", jersey="")
    home.append(player("Sub1", starter=False, subbedIn=True))
    out = parse(summary(home))
    assert out["home"]["xi"][0]["num"] == ""
    assert out["home"]["subs"][0]["min"] == ""
    assert out["home"]["links"] == out["away"]["links"] == []  # شبکهٔ پاس بدون داده


@pytest.mark.parametrize(
    "payload",
    [None, {}, {"header": {"competitions": [{"competitors": []}]}},
     summary(home_roster=squad("H")[:6]), {**summary(), "rosters": []}],
)
def test_summary_rejects_incomplete_payloads(payload) -> None:
    assert parse(payload) is None


def test_fpl_rating_formula() -> None:
    rate = pr._fpl_bps_to_rating
    assert rate(30, 1, 1, False, 0, 0, 90) == 8.8
    assert rate(15, 0, 0, True, 1, 0, 90) == 7.0
    assert (rate(0, 0, 0, False, 0, 1, 90), rate(150, 3, 0, False, 0, 0, 90), rate(99, 0, 0, False, 0, 0, 0)) == (
        4.6, 9.8, 6.0)


def fpl_boot() -> dict:
    elements = [{"id": i, "team": 1 if i <= 16 else 2, "web_name": f"P{i}",
                 "element_type": 1 if i in (1, 17) else 2 + (i % 3), "squad_number": 7 if i == 1 else None}
                for i in range(1, 29)]
    return {"teams": [{"id": 1, "name": "Arsenal", "short_name": "ARS"},
                      {"id": 2, "name": "Chelsea", "short_name": "CHE"}], "elements": elements}


def fpl_fixture(**over) -> dict:
    base = {"id": 50, "event": 8, "finished": True, "kickoff_time": iso(NOW - timedelta(hours=3)),
            "team_h": 1, "team_a": 2, "team_h_score": 2, "team_a_score": 0,
            "stats": [{"identifier": "goals_scored", "h": [{"element": 3}], "a": []}]}
    return {**base, **over}


def test_fpl_finished_list(monkeypatch) -> None:
    fixtures = [fpl_fixture(), fpl_fixture(finished=False), fpl_fixture(team_h_score=None),
                fpl_fixture(kickoff_time=iso(NOW - timedelta(days=4))), "junk"]
    monkeypatch.setattr(pr, "_http_get_json", lambda url, **kw: fpl_boot() if "bootstrap" in url else fixtures)
    out = pr._fetch_fpl_finished_24h_rated_matches(NOW)
    assert [(m["id"], m["weekCode"], m["homeGoals"], m["homeScorers"], m["awayScorers"]) for m in out] == [
        ("fpl_pr_50", "GW8", 2, "P3", "—")]
    monkeypatch.setattr(pr, "_http_get_json", lambda url, **kw: [])
    assert pr._fetch_fpl_finished_24h_rated_matches(NOW) == []

    def offline(url, **kw):
        raise OSError

    monkeypatch.setattr(pr, "_http_get_json", offline)
    assert pr._fetch_fpl_finished_24h_rated_matches(NOW) == []


def test_live_list_merges_dedupes_sorts_and_caches(monkeypatch) -> None:
    recent = iso(datetime.now(timezone.utc) - timedelta(hours=3))
    older = iso(datetime.now(timezone.utc) - timedelta(hours=8))
    boards = {
        "eng.1": {"events": [event("1", ko=recent), event("2", home="Liverpool", away="Everton", ko=older)]},
        "all": {"events": [event("1", ko=recent), event("3", home="Napoli", away="Juventus", ko=recent),
                           event("9", home="Liverpool", away="Everton", ko=older)]},  # همان زوج با شناسهٔ دیگر
    }
    calls: list[str] = []

    def get(url, **kw):
        slug = url.split("/soccer/")[-1].split("/")[0]
        calls.append(slug)
        if slug == "esp.1":
            raise OSError
        return boards.get(slug, {})

    fpl_row = {"home": {"code": "ARS"}, "away": {"code": "CHE"}, "homeGoals": 2, "awayGoals": 1,
               "id": "fpl_pr_1", "finished_elapsed_sec": 5000}
    monkeypatch.setattr(pr, "_http_get_json", get)
    monkeypatch.setattr(pr, "_fetch_fpl_finished_24h_rated_matches", lambda now: [fpl_row])
    monkeypatch.setattr(pr, "_LIVE_CACHE", {"ts": 0.0, "items": []})
    out = pr.fetch_live_rated_matches()
    assert [m["id"] for m in out] == ["espn_all_3", "fpl_pr_1", "espn_eng.1_2"]
    assert len(calls) == len(pr.ESPN_SOCCER_LEAGUES) + 1
    calls.clear()
    assert pr.fetch_live_rated_matches() == out and calls == []
    pr.fetch_live_rated_matches(force_refresh=True)
    assert calls


def test_composite_key() -> None:
    assert pr.player_rating_composite_key(7, 9) == "9:7"
    assert pr.player_rating_composite_key(None, None, fallback_name="  Bukayo   Saka ") == "0:name:bukayo saka"


def fpl_live() -> dict:
    def row(i: int, minutes: int = 90, fixture: int = 50) -> dict:
        return {"id": i, "explain": [{"fixture": fixture}],
                "stats": {"minutes": minutes, "bps": 40 - i, "goals_scored": 1 if i == 3 else 0,
                          "expected_goals": "0.10"}}

    rows = [row(i) for i in range(1, 12)] + [row(i, 20) for i in range(12, 17)]
    rows += [row(17, fixture=99), row(18, 0), row(1), "junk"]
    return {"elements": rows}


def test_fpl_hydration_builds_pitch_and_team_xg(monkeypatch) -> None:
    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda **kw: fpl_boot())
    monkeypatch.setattr(fpl_free, "fetch_fpl_live_event", lambda gw, **kw: fpl_live())
    item = {"provider": "fpl", "needs_summary_fetch": True, "fpl_event": 8, "fpl_team_h": 1, "fpl_team_a": 2,
            "fpl_fixture_id": 50, "home": {"xi": []}, "away": {"xi": []}}
    out = pr.hydrate_players_rating_match(item)
    home = out["home"]
    assert (len(home["xi"]), len(home["subs"]), out["away"]["xi"]) == (11, 5, [])
    # ردیف تکراری یک‌بار جمع می‌شود و تیمِ بدون داده None می‌ماند (null≠0)
    assert (out["homeXg"], out["awayXg"], out["needs_summary_fetch"]) == (1.6, None, False)
    keeper = home["xi"][0]
    assert (keeper["name"], keeper["num"], keeper["x"], keeper["y"], keeper["rating_key"]) == ("P1", "7", 50, 88, "50:1")
    assert home["formation"].count("-") == 2
    assert item["needs_summary_fetch"] is True  # ورودی دست نمی‌خورد


def test_hydration_returns_item_unchanged_when_data_unavailable(monkeypatch) -> None:
    def offline(*args, **kwargs):
        raise OSError

    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", offline)
    monkeypatch.setattr(pr, "_http_get_json", offline)
    for item in (
        {"needs_summary_fetch": False},
        {"needs_summary_fetch": True},
        {"needs_summary_fetch": True, "espn_slug": "eng.1", "espn_event_id": "5"},
        {"needs_summary_fetch": True, "provider": "fpl"},
        {"needs_summary_fetch": True, "provider": "fpl", "fpl_event": 1, "fpl_team_h": 1, "fpl_team_a": 2},
    ):
        assert pr.hydrate_players_rating_match(item) is item


def test_espn_hydration_without_opta(monkeypatch) -> None:
    monkeypatch.setattr(pr, "_http_get_json", lambda url, **kw: summary())
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    item = {"needs_summary_fetch": True, "espn_slug": "eng.1", "espn_event_id": "5"}
    out = pr.hydrate_players_rating_match(item)
    assert len(out["home"]["xi"]) == 11 and "is_combined_source" not in out


def test_list_items(monkeypatch) -> None:
    monkeypatch.setattr(pr, "fetch_live_rated_matches", lambda force_refresh=False: [{"f": force_refresh}])
    assert pr.list_players_rating_items(force_refresh=True)["live"] == [{"f": True}]
    offline = pr.list_players_rating_items(include_live=False)
    assert offline["live"] == [] and offline["presets"] == pr.load_players_rating_presets() != []


def match() -> dict:
    return parse(summary())


def test_enrich_keeps_existing_verdict() -> None:
    item = {"verdict": {"body": "x"}}
    assert pr.enrich_players_rating_match(item) == item


def test_enrich_uses_llm_json(monkeypatch) -> None:
    reply = 'متن {"title": "تیتر", "body": "تحلیل", "tag": ""} پایان'
    monkeypatch.setattr(llm_provider, "generate_text", lambda *a, **kw: reply)
    verdict = pr.enrich_players_rating_match(match())["verdict"]
    assert (verdict["title"], verdict["body"]) == ("تیتر", "تحلیل")
    assert verdict["tag"].startswith("ستاره زمین:")


@pytest.mark.parametrize("reply", ["", "no json", "{broken}", '{"title": "فقط تیتر"}'])
def test_enrich_falls_back_to_template(monkeypatch, reply) -> None:
    monkeypatch.setattr(llm_provider, "generate_text", lambda *a, **kw: reply)
    out = pr.enrich_players_rating_match(match())
    motm = next(p for p in out["home"]["xi"] + out["away"]["xi"] if p["motm"])
    assert "2-0" in out["verdict"]["body"] and motm["name"] in out["verdict"]["tag"]


def test_enrich_offline_never_calls_llm_or_hydrates(monkeypatch) -> None:
    def forbidden(*args, **kwargs):
        raise AssertionError("network")

    monkeypatch.setattr(llm_provider, "generate_text", forbidden)
    monkeypatch.setattr(pr, "hydrate_players_rating_match", forbidden)
    out = pr.enrich_players_rating_match({"needs_summary_fetch": True, "home": {}, "away": {}}, fetch_network=False)
    assert out["verdict"] is None  # بدون نمرهٔ بازیکن، جمع‌بندی ساخته نمی‌شود
