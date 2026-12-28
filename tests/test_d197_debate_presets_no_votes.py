"""D197: پرست‌های مناظره رأی و heat دست‌ساز ندارند (null≠0 و بدون عدد ساختگی)."""

import re

from src.xgpedia.providers.debate_free import load_debate_presets
from src.xgpedia.render.card_kit.debate_card import render_debate_html


def test_presets_have_no_hand_made_vote_or_heat() -> None:
    presets = load_debate_presets()
    assert presets
    for p in presets:
        assert p.get("voteA") is None and p.get("heat") is None
        assert p.get("voteTotal") == "نظرسنجی باز"
        for slide in ("slide1", "slide4"):
            html = render_debate_html(p, slide=slide)
            assert not re.search(r"[۰-۹0-9]\s*رأی", html)  # «رأی تو چیه؟» دعوت است، نه عدد
