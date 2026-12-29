"""D211 — پست ناشناختهٔ FotMob «بازیکن» است، نه «مهاجم»."""
from __future__ import annotations

import pytest

from src.xgpedia.providers.xg_engine_fotmob import _fotmob_pos_fa


@pytest.mark.parametrize("raw", [None, "", "32", 115, "sub"])
def test_unknown_position_is_neutral(raw: object) -> None:
    # «بازیکن» خالی نیست، تا ماژول MOTM (که پست لازم دارد) حذف نشود.
    assert _fotmob_pos_fa(raw) == "بازیکن"


@pytest.mark.parametrize("raw", ["3", "FW", "ST", "Striker", "centre-forward", "left winger", "CF"])
def test_known_forwards_stay_forwards(raw: str) -> None:
    assert _fotmob_pos_fa(raw) == "مهاجم"


def test_other_known_positions_are_unchanged() -> None:
    assert _fotmob_pos_fa(None, usual_position=3) == "مهاجم"
    assert _fotmob_pos_fa("attacking midfielder") == "هافبک"
    assert _fotmob_pos_fa("wing-back") == "مدافع"
    assert _fotmob_pos_fa(11) == "دروازه‌بان"
