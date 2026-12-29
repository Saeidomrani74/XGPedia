"""D228: متن خلاصهٔ کارت ۲۴ ساعته همان بازی‌های روی کارت را می‌شمارد، با رقم فارسی."""
from __future__ import annotations

import re

from src.xgpedia.providers import matchday_results_free as md
from src.xgpedia.providers import open_football_hub, opta_hub

LEAGUES = [
    ("eng.1", "لیگ برتر انگلیس", "PREMIER LEAGUE"),
    ("esp.1", "لالیگا اسپانیا", "LA LIGA"),
    ("ita.1", "سری آ ایتالیا", "SERIE A"),
]


def _match(slug: str, league: str, n: int, elapsed: int) -> dict:
    return {
        "home": {"name": "میزبان", "code": f"H{n}", "score": 2},
        "away": {"name": "مهمان", "code": f"A{n}", "score": 1},
        "league_slug": slug, "league": league, "event_id": f"{slug}-{n}",
        "finished_elapsed_sec": elapsed,
    }


def _cards(monkeypatch, pl: int, liga: int, seria: int = 0) -> dict[str, dict]:
    def build(idx: int, count: int) -> list[dict]:
        slug, fa, _ = LEAGUES[idx]
        return [_match(slug, fa, idx * 50 + i, 100 * (idx + 1)) for i in range(count)]

    by_slug = {"esp.1": build(1, liga), "ita.1": build(2, seria)}
    monkeypatch.setattr(md, "ESPN_SOCCER_LEAGUES", LEAGUES)
    monkeypatch.setattr(md, "_fetch_fpl_finished_24h_matches", lambda now: (build(0, pl), None))
    monkeypatch.setattr(md, "_fetch_league_24h", lambda slug, *a: by_slug.get(slug, []))
    monkeypatch.setattr(md, "enrich_matches_with_real_xg", lambda *a, **k: None)
    monkeypatch.setattr(md, "_LIVE_CACHE", {"ts": 0.0, "items": None})
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    monkeypatch.setattr(open_football_hub, "fetch_openligadb_bundesliga_matchday", lambda: [])
    return {c["id"]: c for c in md.fetch_live_matchday_results_items(force_refresh=True)}


def test_note_counts_only_the_matches_on_the_card(monkeypatch) -> None:
    note = _cards(monkeypatch, pl=8, liga=3)["live_24h_all"]["editorialNote"]
    assert "در ۸ مسابقهٔ اخیر لیگ برتر انگلیس مجموعاً ۲۴ گل" in note


def test_note_digits_are_persian(monkeypatch) -> None:
    for card in _cards(monkeypatch, pl=2, liga=3).values():
        assert not re.search(r"[0-9]", card["editorialNote"]), card["id"]


def test_note_reads_naturally_for_more_than_two_leagues(monkeypatch) -> None:
    note = _cards(monkeypatch, pl=2, liga=2, seria=2)["live_24h_all"]["editorialNote"]
    assert "در ۶ مسابقهٔ اخیر چند لیگ مجموعاً ۱۸ گل" in note
