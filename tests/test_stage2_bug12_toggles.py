"""BUG-12 — چهار toggle واقعاً اثر دارند و پیش‌فرض خاموش‌اند."""
import pytest

from src.xgpedia.render.card_kit import debate_card, quote_card

TOGGLES = [(quote_card, "render_quote_html", "get_quote_modules", "grid", 'id="xgl-grid"'),
           (quote_card, "render_quote_html", "get_quote_modules", "scan", 'class="abs-fill scanl"'),
           (debate_card, "render_debate_html", "get_debate_modules", "pitch", 'id="xgl-pitch"'),
           (debate_card, "render_debate_html", "get_debate_modules", "scan", 'class="abs-fill scanl"')]


@pytest.mark.parametrize("mod,render,getter,toggle,marker", TOGGLES, ids=["q-grid", "q-scan", "d-pitch", "d-scan"])
def test_toggle_changes_output_and_is_off_by_default(mod, render, getter, toggle, marker):
    fn = getattr(mod, render)
    default = fn({})
    off = fn({}, modules=[{"id": toggle, "enabled": False}])
    on = fn({}, modules=[{"id": toggle, "enabled": True}])
    assert marker not in default and default == off
    assert marker in on
    declared = {m["id"]: m["enabled"] for m in getattr(mod, getter)({})[0]}
    assert declared[toggle] is False
