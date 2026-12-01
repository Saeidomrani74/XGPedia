"""تست رگرسیون `v0.97.6` (یکپارچگی سراسری کپسول قطعه‌قطعهٔ واحد در `unified_shell.py` و کل ۲۶ کارت)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.render.card_kit.unified_shell import render_shell_document


def test_unified_shell_injects_global_segmented_capsule_css() -> None:
    html = render_shell_document(
        title="Test",
        fmt="4:5",
        header_html="",
        body_html='<div class="xg-seg-bar"></div>',
        footer_html="",
    )
    assert ".xg-seg-bar::after" in html
    assert ".tt-st-bars>div>div::after" in html
    assert ".in-bar-r>div::after" in html
    assert ".ou-fill::after" in html
    assert ".m-bars>div>div::after" in html
    assert "repeating-linear-gradient(90deg,transparent 0 11px,rgba(7,13,29,.60) 11px 14px)" in html


def test_permanent_visual_unification_rule_recorded_in_bible() -> None:
    pb = Path("PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert "قانون دائمی یکپارچگی سراسری کل ۲۶ کارت و فایل‌های HTML" in pb
