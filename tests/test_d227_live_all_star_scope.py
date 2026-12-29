"""D227: روی کارت چندلیگی، ستارهٔ لیگ برتر «ستاره روز» کل بازی‌ها نیست."""
from __future__ import annotations

from src.xgpedia.providers import matchday_results_free as md
from src.xgpedia.providers import open_football_hub, opta_hub
from src.xgpedia.render.card_kit.matchday_results_card import render_matchday_results_html

STAR = {"name": "نام", "team": "تیم", "rating": "9.0"}


def _match(slug: str, league: str, n: int, elapsed: int) -> dict:
    return {
        "home": {"name": f"H{n}", "code": f"H{n}", "score": 1},
        "away": {"name": f"A{n}", "code": f"A{n}", "score": 0},
        "league_slug": slug, "league": league, "event_id": f"{slug}-{n}",
        "finished_elapsed_sec": elapsed,
    }


def _cards(monkeypatch, pl: int, liga: int, pl_elapsed: int = 100) -> dict[str, dict]:
    pl_ms = [_match("eng.1", "لیگ برتر انگلیس", i, pl_elapsed) for i in range(pl)]
    liga_ms = [_match("esp.1", "لالیگا اسپانیا", 50 + i, 200) for i in range(liga)]
    monkeypatch.setattr(md, "ESPN_SOCCER_LEAGUES", [
        ("eng.1", "لیگ برتر انگلیس", "PREMIER LEAGUE"), ("esp.1", "لالیگا اسپانیا", "LA LIGA")])
    monkeypatch.setattr(md, "_fetch_fpl_finished_24h_matches", lambda now: (pl_ms, dict(STAR)))
    monkeypatch.setattr(md, "_fetch_league_24h",
                        lambda slug, *a: liga_ms if slug == "esp.1" else [])
    monkeypatch.setattr(md, "enrich_matches_with_real_xg", lambda *a, **k: None)
    monkeypatch.setattr(md, "_LIVE_CACHE", {"ts": 0.0, "items": None})
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    monkeypatch.setattr(open_football_hub, "fetch_openligadb_bundesliga_matchday", lambda: [])
    return {c["id"]: c for c in md.fetch_live_matchday_results_items(force_refresh=True)}


def test_mixed_card_names_the_league_of_the_star(monkeypatch) -> None:
    cards = _cards(monkeypatch, pl=2, liga=3)
    assert "ستاره روز لیگ برتر •" in render_matchday_results_html(cards["live_24h_all"])
    html = render_matchday_results_html(cards["live_24h_eng_1"])
    assert "ستاره روز •" in html and "ستاره روز لیگ برتر" not in html


def test_premier_league_only_card_is_unchanged(monkeypatch) -> None:
    cards = _cards(monkeypatch, pl=5, liga=0)
    assert "ستاره روز •" in render_matchday_results_html(cards["live_24h_all"])


def test_no_star_when_card_shows_no_premier_league_match(monkeypatch) -> None:
    cards = _cards(monkeypatch, pl=2, liga=8, pl_elapsed=900)
    assert cards["live_24h_all"]["motm"] is None
