"""D199: عددهای دست‌ساز پرست‌ها «ارزیابی تحریریه» برچسب می‌خورند و به Opta نسبت داده نمی‌شوند."""

import json

import pytest

from src.xgpedia.providers.debate_free import load_debate_presets
from src.xgpedia.providers.players_rating_free import load_players_rating_presets
from src.xgpedia.render.card_kit.debate_card import render_debate_html
from src.xgpedia.render.card_kit.players_rating_card import (
    build_players_rating_caption,
    render_players_rating_html,
)

LABEL = "ارزیابی تحریریه"


@pytest.mark.parametrize("item", load_players_rating_presets(), ids=lambda p: p["id"])
def test_rating_preset_is_editorial_not_opta(item) -> None:
    html = render_players_rating_html(item)
    assert LABEL in html and LABEL in build_players_rating_caption(item)
    assert "opta" not in (html + json.dumps(item, ensure_ascii=False)).lower()


@pytest.mark.parametrize("item", load_debate_presets(), ids=lambda p: p["id"])
def test_debate_preset_is_labelled(item) -> None:
    assert LABEL in render_debate_html(item)


def test_non_preset_debate_is_not_labelled() -> None:
    item = {**load_debate_presets()[0], "id": "live_1", "is_preset": False}
    assert LABEL not in render_debate_html(item)
