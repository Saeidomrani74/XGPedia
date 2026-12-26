"""BUG-11 — هیچ «None٪» روی کارت نمی‌آید."""
from src.xgpedia.render.card_kit import lineup_injuries_card as lineup


def test_missing_availability_never_prints_none_percent():
    for item in ({"home": {"name": "الف"}, "away": {"name": "ب"}},
                 {"home": {"name": "الف", "availability_pct": 90}, "away": {"name": "ب"}}):
        for slide, *_ in lineup.LINEUP_SLIDES:
            html = lineup.render_lineup_injuries_html(item, slide=slide)
            assert "None٪" not in html and "None%" not in html
