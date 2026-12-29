"""D229: «نبرد شاخص روز» در متن کارت تجمیعی همان بازی برجستهٔ کارت است."""
from __future__ import annotations

import pytest

from src.xgpedia.providers import matchday_results_free as md
from src.xgpedia.providers import open_football_hub, opta_hub


def _match(n: int, hs: int, as_: int) -> dict:
    return {
        "home": {"name": f"میزبان{n}", "code": f"H{n}", "score": hs},
        "away": {"name": f"مهمان{n}", "code": f"A{n}", "score": as_},
        "league_slug": "eng.1", "league": "لیگ برتر انگلیس", "event_id": f"eng-{n}",
        "finished_elapsed_sec": n * 100,
    }


@pytest.mark.parametrize(
    ("score", "text"),
    [
        ((4, 3), "برتری میزبان2 (۴-۳) مقابل مهمان2"),
        ((1, 5), "برتری مهمان2 (۵-۱) مقابل میزبان2"),
        ((3, 3), "تساوی ۳-۳ میان میزبان2 و مهمان2"),
    ],
)
def test_note_names_the_featured_match(monkeypatch, score, text) -> None:
    matches = [_match(1, 1, 0), _match(2, *score)]  # تازه‌ترین: بازی ۱
    monkeypatch.setattr(md, "ESPN_SOCCER_LEAGUES", [("eng.1", "لیگ برتر انگلیس", "PREMIER LEAGUE")])
    monkeypatch.setattr(md, "_fetch_fpl_finished_24h_matches", lambda now: (matches, None))
    monkeypatch.setattr(md, "_fetch_league_24h", lambda *a: [])
    monkeypatch.setattr(md, "enrich_matches_with_real_xg", lambda *a, **k: None)
    monkeypatch.setattr(md, "_LIVE_CACHE", {"ts": 0.0, "items": None})
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: None)
    monkeypatch.setattr(open_football_hub, "fetch_openligadb_bundesliga_matchday", lambda: [])
    cards = {c["id"]: c for c in md.fetch_live_matchday_results_items(force_refresh=True)}
    card = cards["live_24h_all"]
    assert card["featuredIdx"] == 1
    assert f"نبرد شاخص روز با {text} همراه بود." in card["editorialNote"]
