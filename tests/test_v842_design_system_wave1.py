"""آزمون‌های موج ۱ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.2`).

بررسی مهاجرت کامل ۴ کارت موج ۱ روی `unified_shell.py` و `design_tokens.py`:
  1. `standings` (`standings_card.py`)
  2. `form_power` (`form_power_card.py`)
  3. `top_scorers` (`top_scorers_card.py`)
  4. `matchday_results` (`matchday_results_card.py`)
"""
from __future__ import annotations

import json
from pathlib import Path

from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_ATTR,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import (
    DESIGN_SYSTEM_MIGRATED_CARDS,
    build_flagship_card_htmls,
    check_migrated_cards_design_system,
    check_offline_html,
)

WAVE1_CARDS = ("standings", "form_power", "top_scorers", "matchday_results")


def test_wave1_four_cards_pass_design_system_across_all_formats() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    for card_id in WAVE1_CARDS:
        assert card_id in MASTER_EXPORTERS
        fn = MASTER_EXPORTERS[card_id]
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            label = f"{card_id}({fmt})"
            assert check_offline_html(html_str, label) == []
            issues = check_design_system_compliance(html_str, label, fmt=fmt)
            assert not issues, f"Wave 1 compliance failure for {label}: {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str


def test_visual_qa_gates_wave1_flagship_cards() -> None:
    assert "top_scorers" in DESIGN_SYSTEM_MIGRATED_CARDS
    assert "standings_wide_16x9" in DESIGN_SYSTEM_MIGRATED_CARDS
    htmls = build_flagship_card_htmls()
    report = check_migrated_cards_design_system(htmls)
    assert "top_scorers" in report and report["top_scorers"] == []
    assert "standings_wide_16x9" in report and report["standings_wide_16x9"] == []


def test_export_design_masters_generates_all_six_phase0_and_wave1_masters(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] >= 6
    for cid in ("pre_match", "post_match", *WAVE1_CARDS):
        assert (tmp_path / f"{cid}.html").exists()
    loaded = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["total_exported"] >= 6
