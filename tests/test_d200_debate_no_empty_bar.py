"""D200: بدون رأی، نوار خالی (شبیه ۰٪) کنار شاخص تحریریه کشیده نمی‌شود."""

from src.xgpedia.providers.debate_free import load_debate_presets
from src.xgpedia.render.card_kit.debate_card import render_debate_html

TRACK = 'class="stat-track"'


def test_no_vote_draws_no_bar() -> None:
    html = render_debate_html(load_debate_presets()[0])
    assert 'class="plate-stat"' in html
    assert TRACK not in html


def test_vote_keeps_bar() -> None:
    assert TRACK in render_debate_html({**load_debate_presets()[0], "voteA": 60})
