"""D206 — سیاهه §۶: آمار نبودهٔ جدول لیگ نه صفر می‌شود و نه روی کارت ادعا می‌سازد."""
from __future__ import annotations

from src.xgpedia.providers import iran_pgpl, matchweek_wrapup_free, open_football_hub, standings_free
from src.xgpedia.providers.form_power_free import compute_form_power_table
from src.xgpedia.render.card_kit import standings_card

_SPEC = next(s for s in standings_free.STANDINGS_LEAGUE_SPECS if s["id"] == "live_laliga")
_KEYS = ("mp", "w", "d", "l", "gf", "ga", "pts")
_ESPN = {"gamesPlayed": 10, "wins": 7, "ties": 0, "losses": 3, "pointsFor": 20, "pointsAgainst": 0, "points": 21}


def _espn_entry(name: str, stats: dict) -> dict:
    return {"team": {"displayName": name}, "stats": [{"name": k, "value": v} for k, v in stats.items()]}


def _espn(monkeypatch, *stats: dict) -> dict:
    monkeypatch.setattr("src.xgpedia.config.team_crest_path", lambda *_a: None)
    monkeypatch.setattr(
        "src.xgpedia.providers.dynamic_crests.fetch_and_cache_crest_data_uri", lambda *_a, **_k: ""
    )
    entries = [_espn_entry(f"Zz{i}", s) for i, s in enumerate(stats, 1)]
    return standings_free.parse_espn_standings({"standings": {"entries": entries}}, _SPEC)


def _assert_empty_and_real_zero(full: dict, empty: dict) -> None:
    assert (full["d"], full["ga"]) == (0, 0)
    for key in _KEYS:
        assert empty[key] is None, key


def test_espn_missing_stats_are_none_and_points_are_not_derived(monkeypatch) -> None:
    no_points = {k: v for k, v in _ESPN.items() if k != "points"}
    table = _espn(monkeypatch, _ESPN, {}, no_points)
    by_name = {t["nameEn"]: t for t in table["teams"]}
    _assert_empty_and_real_zero(by_name["Zz1"], by_name["Zz2"])
    assert by_name["Zz3"]["pts"] is None


def test_espn_float_rank_is_the_official_rank(monkeypatch) -> None:
    table = _espn(monkeypatch, {**_ESPN, "rank": 2.0}, {**_ESPN, "points": 9, "rank": 1.0})
    assert [(t["nameEn"], t["rank"]) for t in table["teams"]] == [("Zz2", 1), ("Zz1", 2)]


def test_football_data_missing_stats_are_none() -> None:
    full = {"position": 1, "team": {"name": "Zz1"}, "playedGames": 10, "won": 7, "draw": 0, "lost": 3,
            "goalsFor": 20, "goalsAgainst": 0, "points": 21}
    table = standings_free.parse_football_data_standings(
        {"standings": [{"type": "TOTAL", "table": [full, {"team": {"name": "Zz2"}}]}]}, _SPEC
    )
    _assert_empty_and_real_zero(*table["teams"])


def test_table_without_numbers_makes_no_claim_about_week_or_leader(monkeypatch) -> None:
    table = _espn(monkeypatch, {}, {})
    assert table["weekCode"] == "" and table["leaderTag"] == ""
    assert "هفته" not in table["round"]


def test_openligadb_and_wc26_missing_stats_are_none() -> None:
    bl = open_football_hub.parse_openligadb_standings([
        {"teamName": "Zz1", "matches": 10, "won": 7, "draw": 0, "lost": 3, "goals": 20,
         "opponentGoals": 0, "points": 21},
        {"teamName": "Zz2"},
    ])
    wc = open_football_hub.parse_wc26_standings({"standings": [_espn_entry("Zz1", _ESPN), {"name": "Zz2"}]})
    for table in (bl, wc):
        full, empty = table["teams"]
        _assert_empty_and_real_zero(full, empty)
        assert empty["gd"] is None and full["gd"] == 20


def test_openligadb_match_without_score_is_not_a_nil_nil_result() -> None:
    match = {"matchIsFinished": True, "team1": {"teamName": "a"}, "team2": {"teamName": "b"},
             "matchResults": [{"resultTypeID": 2}]}
    assert open_football_hub.parse_openligadb_matchday([match]) == []


def test_pgpl_missing_stats_are_none() -> None:
    entries = [_espn_entry("Zz1", _ESPN), _espn_entry("Zz2", {})]
    rows = iran_pgpl.parse_pgpl_espn_standings({"standings": {"entries": entries}})
    card = standings_free.build_pgpl_standings_card({"rows": rows})
    full, empty = card["teams"]
    _assert_empty_and_real_zero(full, empty)
    assert empty["gd"] is None and empty["played"] is None


def _league(n: int = 8, **broken) -> dict:
    teams = [
        {"rank": i, "name": f"تیم{i}", "code": f"T{i}", "color": "#112233", "mp": 10, "w": 5, "d": 2,
         "l": 3, "gf": 20 - i, "ga": i, "pts": 30 - i, "form": [], "xpts": None, "xg90": None,
         "xga90": None, "relP": 10}
        for i in range(1, n + 1)
    ]
    teams[1].update(broken)
    return {"id": "x", "name": "لیگ", "round": "r", "teams": teams,
            "zones": {"rel": [n - 1, n]}}


def test_wrapup_needs_a_complete_table_and_keeps_a_real_zero_defence() -> None:
    build = matchweek_wrapup_free._build_standings_based_wrapup
    for key in ("pts", "mp", "gf", "ga"):
        assert build(_league(**{key: None}), "i", "L") is None, key
    assert build(_league(ga=0), "i", "L")["awards"]["bestDefense"]["name"] == "تیم2"


def test_card_shows_dash_for_missing_values() -> None:
    empty = dict.fromkeys(_KEYS)
    lg = _league(**empty)
    table = standings_card._render_table_module(
        lg, lens="classic", table_slice="full", spotlight=None, show_mov=False, show_leg=False, span_cls=""
    )
    row = table.split('class="srow')[2]
    assert row.count("—") >= 7 and "۰" not in row


def test_card_makes_no_table_wide_claim_from_an_incomplete_table() -> None:
    hero = standings_card._render_hero(_league(gf=None, ga=None), "compact", False)
    assert "بهترین حمله" not in hero and "بهترین دفاع" not in hero
    full = standings_card._render_hero(_league(), "hero", False)
    partial = standings_card._render_hero(_league(pts=None), "hero", False)
    assert 'class="tps"' in full and 'class="tps"' not in partial


def test_relegation_gap_is_not_computed_from_a_made_up_safe_line() -> None:
    lg = _league()
    lg["teams"][-3]["pts"] = None  # آخرین تیم بالای خط سقوط
    html = standings_card._render_relegation_module(lg, "")
    assert "تا بقا" not in html and "حاشیه امن" not in html


def test_caption_omits_missing_points() -> None:
    caption = standings_card.build_standings_caption(_league(pts=None))
    assert "( امتیاز)" not in caption and "تیم2 |" in caption


def test_form_power_keeps_unknown_goal_difference_unknown() -> None:
    lg = _league(gf=None, ga=None)
    for t in lg["teams"]:
        t["form"] = ["W", "D", "L", "W", "W"]
    got = {t["code"]: t for t in compute_form_power_table(lg, db_xg_l5={}, db_form_l5={})["teams"]}
    assert got["T2"]["gd"] is None and got["T1"]["gd"] == 18
