"""D226: ستارهٔ هر بازی مال همان بازی است و نمره‌اش کف ساختگی ندارد."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone

from src.xgpedia.providers import matchday_results_free as md
from src.xgpedia.providers import open_football_hub, opta_hub
from src.xgpedia.render.card_kit.matchday_results_card import render_matchday_results_html

TEAMS = [{"id": i, "name": n, "short_name": s} for i, n, s in
         ((1, "Arsenal", "ARS"), (2, "Chelsea", "CHE"), (3, "Liverpool", "LIV"), (4, "Everton", "EVE"))]


def _fetch(monkeypatch, bps: dict[int, int]):
    """دو بازی؛ بازیکن `n` عضو تیم `n` است و `bps` می‌گوید چه کسی آمار دارد."""
    kickoff = (datetime.now(timezone.utc) - timedelta(hours=4)).isoformat()
    boot = {"teams": TEAMS, "elements": [
        {"id": t["id"], "team": t["id"], "web_name": f"P{t['id']}"} for t in TEAMS]}
    fixtures = [
        {"id": fid, "event": 9, "finished": True, "kickoff_time": kickoff, "team_h": h,
         "team_a": a, "team_h_score": 1, "team_a_score": 0, "stats": []}
        for fid, h, a in ((11, 1, 2), (12, 3, 4))]
    live = {"elements": [{"id": p, "stats": {"minutes": 90, "bps": b}} for p, b in bps.items()]}

    def fake_get(url: str, *args, **kwargs):
        if "bootstrap" in url:
            return boot
        return live if "/live/" in url else fixtures

    monkeypatch.setattr(md, "_http_get_json", fake_get)
    monkeypatch.setattr(md, "_fetch_thesportsdb_pl_goals_and_ht", lambda *a: (None, []))
    monkeypatch.setattr(md, "_fetch_understat_match_goals_and_ht", lambda *a: (None, []))
    return md._fetch_fpl_finished_24h_matches(datetime.now(timezone.utc))


def test_each_match_gets_its_own_star(monkeypatch) -> None:
    matches, day = _fetch(monkeypatch, {1: 45, 3: 30})
    assert [m["motm"]["rating"] for m in matches] == ["9.0", "8.0"]
    assert matches[0]["motm"]["team"] != matches[1]["motm"]["team"]
    assert day == matches[0]["motm"]


def test_rating_has_no_floor_and_is_marked_estimated(monkeypatch) -> None:
    _, day = _fetch(monkeypatch, {1: 3, 3: 0})
    assert day is not None and day["rating"] == "6.2" and day["rating_estimated"] is True


def test_match_without_data_leaves_day_star_unknown(monkeypatch) -> None:
    matches, day = _fetch(monkeypatch, {1: 45})
    assert day is None
    assert matches[0]["motm"] is not None and matches[1]["motm"] is None


def test_league_card_carries_day_star(monkeypatch) -> None:
    matches, day = _fetch(monkeypatch, {1: 30, 3: 45})
    monkeypatch.setattr(md, "ESPN_SOCCER_LEAGUES", [("eng.1", "لیگ برتر انگلیس", "PREMIER LEAGUE")])
    monkeypatch.setattr(md, "_fetch_fpl_finished_24h_matches", lambda now: (matches, day))
    monkeypatch.setattr(md, "_fetch_league_24h", lambda *a: [])
    monkeypatch.setattr(md, "enrich_matches_with_real_xg", lambda *a, **k: None)
    monkeypatch.setattr(md, "_LIVE_CACHE", {"ts": 0.0, "items": None})
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    monkeypatch.setattr(open_football_hub, "fetch_openligadb_bundesliga_matchday", lambda: [])
    cards = md.fetch_live_matchday_results_items(force_refresh=True)
    assert [c["motm"] for c in cards] == [day, day]


def test_card_never_promotes_a_match_star_or_invents_a_rating(monkeypatch) -> None:
    matches, day = _fetch(monkeypatch, {1: 45, 3: 30})
    pkg = md._pack_matchday_card("t", "لیگ برتر انگلیس", "PL", "x", matches)
    assert "ستاره روز" not in render_matchday_results_html(pkg)
    pkg["motm"] = day
    assert "(برآورد XGPedia)" in render_matchday_results_html(pkg)
    pkg["motm"] = {"name": "نام", "team": "تیم"}
    html = render_matchday_results_html(pkg)
    assert "ستاره روز" in html and "۸.۸" not in html and "برآورد XGPedia)" not in html
