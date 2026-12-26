"""BUG-04 — دوئل بازیکنان با دادهٔ ناقص: ماژول بی‌داده حذف می‌شود، نه کرش و نه صفر."""
import pytest

from src.xgpedia.render.card_kit import h2h_players_card as card

FINISHING, TREND = "آزمایشگاه تمام‌کنندگی", "روند فرم در ۱۰ بازی اخیر"
FULL = {"xgp": 8.0, "goals": 5, "xgTotal": 4.2, "shots": 20, "bigChanceConv": 40, "trend": [7.1, 8.0]}
MODS = [{"id": m, "span": "full", "enabled": True} for m in ("finishing", "trend", "impact")]


def _render(**override):
    item = {"p1": {**FULL, "name": "A", **override}, "p2": {**FULL, "name": "B"}}
    return card.render_h2h_players_html(item, modules=MODS)


def test_complete_data_keeps_both_modules():
    html = _render()
    assert FINISHING in html and TREND in html


@pytest.mark.parametrize("field", ["goals", "xgTotal", "shots", "bigChanceConv"])
def test_missing_finishing_input_skips_only_that_module(field):
    html = _render(**{field: None})
    assert FINISHING not in html and TREND in html


def test_empty_form_series_skips_only_trend():
    html = _render(trend=[])
    assert TREND not in html and FINISHING in html


def test_missing_dna_radar_and_zones_are_skipped_not_invented():
    """D75 — بدون DNA/رادار/مناطق واقعی، هیچ مقدار پیش‌فرضی رسم نمی‌شود."""
    mods = [{"id": m, "span": "full", "enabled": True} for m in ("dna", "pitch", "radar", "impact")]
    item = {"p1": {**FULL, "name": "A"}, "p2": {**FULL, "name": "B"}}
    html = card.render_h2h_players_html(item, modules=mods)
    for title in ("اثر انگشت تاکتیکی (DNA سبک بازی)", "آزمایشگاه تاکتیکی زمین (مناطق نفوذ و شوت)", "رادار-پیتزای ۸ محوره صدک‌محور"):
        assert title not in html, title
