"""REL-05 — دادهٔ غایب یا غیرعددی در رندر: نه کرش، نه جعل، نه باکس خالی."""
from __future__ import annotations

import pytest

from src.xgpedia.render import post_match_cards
from src.xgpedia.render.card_kit import debate_card, h2h_players_card as h2h
from src.xgpedia.render.card_kit.number_of_day_card import get_number_of_day_modules
from src.xgpedia.render.card_kit.this_or_that_card import get_tot_modules


def _on(mods):
    return {m["id"] for m in mods if m["enabled"]}


# REL-05
def test_h2h_players_without_xgp_renders_dash_not_crash():
    html = h2h.render_h2h_players_html({"p1": {"name": "A"}, "p2": {"name": "B", "xgp": 7.5}})
    assert "۷.۵" in html and ">—</span>" in h2h._rating_ring(None, "#fff")
    assert "۰.۰" not in h2h._rating_ring(None, "#fff")


@pytest.mark.parametrize("field,bad", [("number", "N/A"), ("rating", "—"), ("runner", "x")])
def test_motm_with_non_numeric_values_is_dropped(field, bad):
    raw = {"side": "home", "name": "A", "pos": "FW", "number": 9, "rating": 8.1, "chips": [{}],
           "runnerUp": {"side": "away", "name": "B", "rating": 7.0}}
    assert post_match_cards._valid_motm(raw) is not None
    if field == "runner":
        raw["runnerUp"]["rating"] = bad
    else:
        raw[field] = bad
    assert post_match_cards._valid_motm(raw) is None


def test_number_of_day_menu_disables_modules_without_data():
    mods, missing = get_number_of_day_modules({"number": "9"})
    assert _on(mods) == {"fx"} and len(missing) == 2
    mods, missing = get_number_of_day_modules({"kpis": [["1", "گل"]], "benchVal": 5})
    assert _on(mods) == {"kpis", "bench", "fx"} and missing == []


def test_this_or_that_tags_need_tags():
    assert "tags" not in _on(get_tot_modules({"a": {}, "b": {}}))
    assert "tags" in _on(get_tot_modules({"a": {"tags": ["x"]}, "b": {}}))


def test_debate_menu_disables_verdict_without_text():
    mods, missing = debate_card.get_debate_modules({"title": "t"})
    assert "verdict" not in _on(mods) and len(missing) == 1


@pytest.mark.parametrize("slide", [s[0] for s in debate_card.DEBATE_SLIDES])
@pytest.mark.parametrize("fmt", ["4:5", "9:16", "16:9"])
def test_debate_without_verdict_has_no_empty_verdict_box(slide, fmt):
    item = {"title": "عنوان", "sideA": {"name": "الف"}, "sideB": {"name": "ب"}, "metrics": [{"label": "بدون‌داده"}]}
    html = debate_card.render_debate_html(item, slide=slide, fmt=fmt)
    for marker in ("جمع‌بندی تحریریه XGPedia</div>", "جمع‌بندی تحریریه XGPedia</span>", "✦ </div>"):
        assert marker not in html
    assert "بدون‌داده" not in html  # ردیف بدون عدد با ۵۰ ساختگی رسم نمی‌شود
