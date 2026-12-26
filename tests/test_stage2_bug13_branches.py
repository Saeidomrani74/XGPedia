"""BUG-13 — form_power و live_ticker شاخهٔ مستقل دارند."""
import pytest

from src.xgpedia.publishers.modular_cards_helpers import _get_slides_and_modules
from src.xgpedia.render.card_kit import form_power_card, live_ticker_card


@pytest.mark.parametrize("kind,slides", [("form_power", form_power_card.FORM_POWER_SLIDES),
                                         ("live_ticker", live_ticker_card.LIVE_TICKER_SLIDES)])
def test_customizer_kind_has_its_own_branch(kind, slides):
    meta, _mods, _miss = _get_slides_and_modules(kind, {}, slides[0][0])
    assert meta == slides
