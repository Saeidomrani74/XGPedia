"""REL-04 — منوی ماژول‌های دوئل بازیکنان دادهٔ کارت را می‌خواند."""
from __future__ import annotations

from src.xgpedia.render.card_kit import h2h_players_card as h2h


def _on(mods):
    return {m["id"] for m in mods if m["enabled"]}


# REL-04
def test_h2h_players_menu_disables_modules_without_data():
    item = {"p1": {"name": "A"}, "p2": {"name": "B"}}
    for slide, *_ in h2h.H2H_PLAYERS_SLIDES:
        mods, missing = h2h.get_h2h_players_modules(item, slide)
        assert not _on(mods) & {"finishing", "trend", "dna", "radar", "pitch"}
        assert len(missing) == len(set(next(s[3] for s in h2h.H2H_PLAYERS_SLIDES if s[0] == slide))
                                   & {"finishing", "trend", "dna", "radar", "pitch"})


def test_h2h_players_menu_keeps_modules_with_data():
    player = {"name": "A", "goals": 3, "xgTotal": 2.5, "shots": 20, "bigChanceConv": 40, "trend": [0.1, 0.2],
              "dna": [60] * len(h2h.DNA_AXES), "radar": [70] * 8, "zones": [1, 2, 3]}
    for slide, _, _, active in h2h.H2H_PLAYERS_SLIDES:
        mods, missing = h2h.get_h2h_players_modules({"p1": player, "p2": player}, slide)
        assert _on(mods) == set(active) and missing == []
