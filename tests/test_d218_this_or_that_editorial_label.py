"""D218: پرست‌های «این یا اون؟» رأی ساختگی ندارند و عددهای دست‌سازشان برچسب دارد."""

import pytest

from src.xgpedia.providers.this_or_that_free import load_this_or_that_presets
from src.xgpedia.render.card_kit.this_or_that_card import TOT_LAYOUTS, render_this_or_that_html

LABEL = "ارزیابی تحریریه"
LAYOUTS = [lid for lid, *_ in TOT_LAYOUTS]


@pytest.mark.parametrize("item", load_this_or_that_presets(), ids=lambda p: p["id"])
def test_preset_has_no_vote_share(item) -> None:
    assert "pollA" not in item
    assert "COMMUNITY SPLIT" not in render_this_or_that_html(item, enabled_modules=["poll", "stats"])


@pytest.mark.parametrize("layout", LAYOUTS)
def test_numbers_are_labelled_only_where_shown(layout) -> None:
    html = render_this_or_that_html(load_this_or_that_presets()[0], layout=layout)
    assert (LABEL in html) is (layout != "rapid")


def test_non_preset_duel_is_not_labelled() -> None:
    item = {**load_this_or_that_presets()[0], "id": "live_1", "is_preset": False}
    assert LABEL not in render_this_or_that_html(item)
