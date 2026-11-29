"""تست‌های موج ۶ (پایانی) دیزاین‌سیستم واحد (`v0.84.7` — پوشش ۱۰۰٪ کل ۲۵ کارت)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.providers.birthday_free import load_birthday_presets
from src.xgpedia.providers.on_this_day_free import load_archive_presets
from src.xgpedia.providers.this_or_that_free import load_this_or_that_presets
from src.xgpedia.render.card_kit.birthday_card import render_birthday_html
from src.xgpedia.render.card_kit.design_tokens import (
    DESIGN_SYSTEM_ATTR,
    check_design_system_compliance,
)
from src.xgpedia.render.card_kit.on_this_day_card import render_on_this_day_html
from src.xgpedia.render.card_kit.this_or_that_card import render_this_or_that_html
from src.xgpedia.render.visual_qa import (
    ALL_DESIGN_SYSTEM_CARDS,
    check_all_25_cards_design_system,
    check_offline_html,
)
from tools.export_design_masters import MASTER_EXPORTERS, export_design_masters


def test_wave6_cards_comply_across_all_formats():
    otd_item = dict(load_archive_presets()[0])
    bd_item = dict(load_birthday_presets()[0])
    tot_item = dict(load_this_or_that_presets()[0])

    for fmt in ("4:5", "9:16", "16:9"):
        cases = [
            ("on_this_day", render_on_this_day_html(otd_item, fmt=fmt)),
            ("birthday", render_birthday_html(bd_item, fmt=fmt)),
            ("this_or_that", render_this_or_that_html(tot_item, fmt=fmt)),
        ]
        for cid, html_str in cases:
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{cid}"' in html_str
            assert check_offline_html(html_str, f"{cid}({fmt})") == []
            assert check_design_system_compliance(html_str, f"{cid}({fmt})", fmt=fmt) == []


def test_all_25_design_masters_exported_and_compliant(tmp_path: Path):
    assert len(MASTER_EXPORTERS) == 25
    manifest = export_design_masters(out_dir=tmp_path, formats=["4:5"], strict=True)
    assert manifest["total_exported"] == 25
    assert manifest["all_compliant"] is True
    for card_id in MASTER_EXPORTERS:
        assert (tmp_path / f"{card_id}.html").exists()


def test_visual_qa_r45_all_25_cards_design_system_gate():
    for card_id in MASTER_EXPORTERS:
        assert card_id in ALL_DESIGN_SYSTEM_CARDS
    report = check_all_25_cards_design_system(fmt="4:5")
    assert len(report) == 25
    failures = {k: v for k, v in report.items() if v}
    assert failures == {}
