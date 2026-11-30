"""تست‌های نسخهٔ v0.86.0: ویوئر تعاملی چندپریست/چنداسلاید/ماژولار برای هر ۲۵ Design Master + دارایی مشترک سبک."""
from __future__ import annotations

import json
from pathlib import Path

from tools.export_design_masters import MASTER_EXPORTERS, export_design_masters


def test_v860_interactive_design_masters_have_all_presets_slides_formats_and_shared_assets(tmp_path: Path):
    manifest = export_design_masters(
        out_dir=tmp_path,
        cards=["on_this_day", "quote", "birthday", "this_or_that", "news", "standings"],
        formats=["4:5"],
        strict=True,
        interactive=True,
        asset_mode="shared",
    )
    assert manifest["all_compliant"] is True
    assert manifest["interactive"] is True
    assert manifest["asset_mode"] == "shared"
    assert (tmp_path / "_assets" / "fonts.css").exists()
    assert (tmp_path / "index.html").exists()

    by_id = {it["card_id"]: it for it in manifest["items"]}
    assert by_id["this_or_that"]["presets_count"] >= 10
    assert by_id["this_or_that"]["slides_count"] >= 4
    assert by_id["on_this_day"]["slides_count"] >= 6  # 4 slides + themes
    assert by_id["quote"]["slides_count"] >= 5
    assert by_id["birthday"]["slides_count"] >= 3
    assert by_id["news"]["slides_count"] >= 4
    assert by_id["standings"]["presets_count"] >= 4
    assert all(it["formats_count"] == 3 for it in manifest["items"])

    # Every generated HTML links shared _assets/fonts.css, has zero external CDN links, and includes showcase JSON
    for cid in ("on_this_day", "quote", "birthday", "this_or_that", "news", "standings"):
        raw = (tmp_path / f"{cid}.html").read_text(encoding="utf-8")
        assert '_assets/fonts.css' in raw
        assert 'id="xg-showcase-data"' in raw
        assert "fonts.googleapis.com" not in raw
        assert "cdn.tailwindcss.com" not in raw
        assert "scanModules" in raw


def test_v860_all_25_cards_manifest_and_gallery_present_on_disk():
    dm_dir = Path("design_masters")
    manifest = json.loads((dm_dir / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_exported"] == 25
    assert manifest["all_compliant"] is True
    assert manifest["interactive"] is True
    assert (dm_dir / "index.html").exists()
    assert (dm_dir / "_assets" / "fonts.css").exists()
    for cid in MASTER_EXPORTERS:
        assert (dm_dir / f"{cid}.html").exists()
