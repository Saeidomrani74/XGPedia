"""آزمون‌های موج ۴ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.5`).

بررسی مهاجرت کامل ۴ کارت موج ۴ روی `unified_shell.py` و `design_tokens.py`:
  1. `players_rating` (`players_rating_card.py`)
  2. `value_radar` (`value_radar_card.py`)
  3. `transfer_radar` (`transfer_radar_card.py`)
  4. `injury_lab` (`injury_card.py`)
"""
from __future__ import annotations

import json
from pathlib import Path

from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_ATTR,
    check_design_system_compliance,
)
from src.xgpedia.render.visual_qa import check_offline_html

WAVE4_CARDS = ("players_rating", "value_radar", "transfer_radar", "injury_lab")


def test_wave4_four_cards_pass_design_system_across_all_formats() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    for card_id in WAVE4_CARDS:
        assert card_id in MASTER_EXPORTERS
        fn = MASTER_EXPORTERS[card_id]
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            label = f"{card_id}({fmt})"
            assert check_offline_html(html_str, label) == []
            issues = check_design_system_compliance(html_str, label, fmt=fmt)
            assert not issues, f"Wave 4 compliance failure for {label}: {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str


def test_wave4_players_rating_uses_svg_stadium_icon() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    pr_html = MASTER_EXPORTERS["players_rating"]("4:5")
    assert "🏟" not in pr_html
    assert "xg-hd-ic" in pr_html


def test_export_design_masters_generates_all_eighteen_masters(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] >= 18
    for cid in WAVE4_CARDS:
        assert (tmp_path / f"{cid}.html").exists()
    loaded = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["total_exported"] >= 18
