"""آزمون‌های موج ۵ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.6`).

بررسی مهاجرت کامل ۴ کارت موج ۵ روی `unified_shell.py` و `design_tokens.py`:
  1. `news` (`news_card.py`)
  2. `quote` (`quote_card.py`)
  3. `debate` (`debate_card.py`)
  4. `number_of_day` (`number_of_day_card.py`)
"""
from __future__ import annotations

import json
from pathlib import Path

from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_ATTR,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import check_offline_html

WAVE5_CARDS = ("news", "quote", "debate", "number_of_day")


def test_wave5_four_cards_pass_design_system_across_all_formats() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    for card_id in WAVE5_CARDS:
        assert card_id in MASTER_EXPORTERS
        fn = MASTER_EXPORTERS[card_id]
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            label = f"{card_id}({fmt})"
            assert check_offline_html(html_str, label) == []
            issues = check_design_system_compliance(html_str, label, fmt=fmt)
            assert not issues, f"Wave 5 compliance failure for {label}: {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str


def test_export_design_masters_generates_all_twentytwo_masters(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] >= 22
    for cid in WAVE5_CARDS:
        assert (tmp_path / f"{cid}.html").exists()
    loaded = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["total_exported"] >= 22
