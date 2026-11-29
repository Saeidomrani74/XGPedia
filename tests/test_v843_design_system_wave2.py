"""آزمون‌های موج ۲ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.3`).

بررسی مهاجرت کامل ۴ کارت موج ۲ روی `unified_shell.py` و `design_tokens.py`:
  1. `live_ticker` (`live_ticker_card.py`)
  2. `shotmap_xg` (`shotmap_xg_card.py`)
  3. `lineup_injuries` (`lineup_injuries_card.py`)
  4. `matchweek_wrapup` (`matchweek_wrapup_card.py`)
"""
from __future__ import annotations

import json
from pathlib import Path

from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_ATTR,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import check_offline_html

WAVE2_CARDS = ("live_ticker", "shotmap_xg", "lineup_injuries", "matchweek_wrapup")


def test_wave2_four_cards_pass_design_system_across_all_formats() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    for card_id in WAVE2_CARDS:
        assert card_id in MASTER_EXPORTERS
        fn = MASTER_EXPORTERS[card_id]
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            label = f"{card_id}({fmt})"
            assert check_offline_html(html_str, label) == []
            issues = check_design_system_compliance(html_str, label, fmt=fmt)
            assert not issues, f"Wave 2 compliance failure for {label}: {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str


def test_wave2_header_emojis_replaced_with_svg_icons() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    sm_html = MASTER_EXPORTERS["shotmap_xg"]("4:5")
    mw_html = MASTER_EXPORTERS["matchweek_wrapup"]("4:5")
    assert "🎯" not in sm_html
    assert "📊" not in mw_html
    assert "xg-hd-ic" in sm_html and "xg-hd-ic" in mw_html


def test_export_design_masters_generates_all_ten_masters(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] >= 10
    for cid in ("pre_match", "post_match", "standings", "form_power", "top_scorers", "matchday_results", *WAVE2_CARDS):
        assert (tmp_path / f"{cid}.html").exists()
    loaded = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["total_exported"] >= 10
