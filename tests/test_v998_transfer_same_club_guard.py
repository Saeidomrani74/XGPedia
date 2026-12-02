"""پیشنهاد ۲۹ (v0.99.8): گارد جلوگیری از شایعهٔ «مبدأ = مقصد» در transfer_radar."""
from __future__ import annotations

import pytest

from src.xgpedia.providers import transfer_radar_free as tr


def _item(frm: str, to: str) -> dict:
    return {
        "from": {"name": frm, "sub": "", "code": "FRM"},
        "to": {"name": to, "sub": "x", "code": "ABC"},
        "rivals": [{"name": to, "prob": 60}],
    }


@pytest.mark.parametrize(
    "a,b",
    [("چلسی", "چلسی"), ("Chelsea", "Chelsea FC"), ("لیورپول", "Liverpool FC"), ("بارسلونا", "بارسلونا ")],
)
def test_same_club_destination_is_cleared(a, b):
    out = _item(a, b)
    assert tr.apply_same_club_guard(out) is True
    assert out["to"]["name"] == "" and out["rivals"] == []
    assert out["guard"] == "same_club_destination_cleared"


@pytest.mark.parametrize("a,b", [("چلسی", "آرسنال"), ("Chelsea", "Arsenal"), ("", "آرسنال"), ("چلسی", ""), ("Real Betis", "Real Valladolid"), ("Manchester City", "Manchester United")])
def test_different_or_unknown_clubs_untouched(a, b):
    out = _item(a, b)
    assert tr.apply_same_club_guard(out) is False
    assert out["to"]["name"] == b and out["rivals"] and "guard" not in out
