"""آزمون‌های موج ۳ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.4`).

بررسی مهاجرت کامل ۴ کارت موج ۳ روی `unified_shell.py` و `design_tokens.py`:
  1. `player_card` (`player_card.py`)
  2. `player_fc27` (`player_fc27_card.py`)
  3. `h2h_players` (`h2h_players_card.py`)
  4. `h2h_teams` (`h2h_teams_card.py`)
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

WAVE3_CARDS = ("player_card", "player_fc27", "h2h_players", "h2h_teams")


def test_wave3_four_cards_pass_design_system_across_all_formats() -> None:
    from tools.export_design_masters import MASTER_EXPORTERS

    for card_id in WAVE3_CARDS:
        assert card_id in MASTER_EXPORTERS
        fn = MASTER_EXPORTERS[card_id]
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            label = f"{card_id}({fmt})"
            assert check_offline_html(html_str, label) == []
            issues = check_design_system_compliance(html_str, label, fmt=fmt)
            assert not issues, f"Wave 3 compliance failure for {label}: {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str


def test_visual_qa_gates_player_fc27_flagship_card() -> None:
    assert "player_fc27" in DESIGN_SYSTEM_MIGRATED_CARDS
    htmls = build_flagship_card_htmls()
    report = check_migrated_cards_design_system(htmls)
    assert "player_fc27" in report and report["player_fc27"] == []


def test_export_design_masters_generates_all_fourteen_masters(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] >= 14
    for cid in WAVE3_CARDS:
        assert (tmp_path / f"{cid}.html").exists()
    loaded = json.loads((tmp_path / "manifest.json").read_text(encoding="utf-8"))
    assert loaded["total_exported"] >= 14
