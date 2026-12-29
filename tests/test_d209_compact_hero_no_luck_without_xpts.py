"""D209 — هدر فشردهٔ جدول بدون xPTS کامل، «بدشانس‌ترین» و «بیشترین بازدهی» ادعا نمی‌کند."""
from __future__ import annotations

import pytest

from src.xgpedia.render.card_kit import standings_card

_CLAIMS = ("بدشانس‌ترین تیم", "بیشترین بازدهی")


def _league(with_xpts: int) -> dict:
    teams = [
        {"name": f"تیم{i}", "code": f"T{i}", "pts": 20 - i, "mp": 8, "gf": 15 - i, "ga": i,
         "xpts": 12.0 if i <= with_xpts else None}
        for i in range(1, 7)
    ]
    return {"id": "x", "name": "لیگ", "teams": teams}


@pytest.mark.parametrize("with_xpts", [0, 3])
def test_no_luck_claim_without_full_xpts(with_xpts: int) -> None:
    hero = standings_card._render_hero(_league(with_xpts), "compact", False)
    assert not any(c in hero for c in _CLAIMS)
    assert "بهترین حمله" in hero and "repeat(2,1fr)" in hero


def test_full_xpts_keeps_all_four_cards() -> None:
    hero = standings_card._render_hero(_league(6), "compact", False)
    assert all(c in hero for c in _CLAIMS) and "repeat(4,1fr)" in hero
