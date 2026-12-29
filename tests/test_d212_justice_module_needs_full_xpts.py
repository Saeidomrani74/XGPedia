"""D212 — ماژول «عدالت آماری» بدون xPTS همهٔ تیم‌ها، «بدشانس‌ترین تیم جدول» نمی‌سازد."""
from __future__ import annotations

from src.xgpedia.render.card_kit import standings_card


def _league(with_xpts: int) -> dict:
    teams = [
        {"name": f"تیم{i}", "code": f"T{i}", "pts": 20 - i, "mp": 8, "xpts": 12.0 if i <= with_xpts else None}
        for i in range(1, 7)
    ]
    return {"id": "x", "name": "لیگ", "teams": teams}


def test_partial_xpts_makes_no_table_wide_claim() -> None:
    lg = _league(3)
    assert standings_card._render_justice_module(lg, "") == ""
    mods, missing = standings_card.get_standings_modules(lg, "slide2")
    assert "justice" not in [m["id"] for m in mods]
    assert any("عدالت آماری" in title for title in missing)


def test_full_xpts_keeps_both_cards() -> None:
    lg = _league(6)
    html = standings_card._render_justice_module(lg, "")
    assert "بدشانس‌ترین تیم جدول" in html and "خوش‌شانس‌ترین" in html
    assert "justice" in [m["id"] for m in standings_card.get_standings_modules(lg, "slide2")[0]]
