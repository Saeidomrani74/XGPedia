"""آزمون‌های فاز ۰ دیزاین‌سیستم یکپارچهٔ XGPedia (`v0.84.0`).

پوشش کامل ۱۲ تصمیم طراحی در `docs/UNIFIED_DESIGN_SYSTEM_PLAN_FA.md` + `D-14` + `R37`:
  1. توکن‌های واحد `design_tokens.py` (کادر 12px/rx=18، ۴ گوشه 2.4px/0.70، Safe Zone 140/170، لوگو 46px، پالت --xg-*)
  2. D-14: همراستاسازی رنگ لوگو (`#FC0C26` → `#E62E45` و `#223D67` → `#FFFFFF`/`#0D1730`)
  3. R37: کش حافظهٔ CSS فونت‌های آفلاین در `design_tokens.get_cached_font_css` و `studio_engine.build_embedded_font_css`
  4. انطباق ۲ کارت مرجع (`pre_match` و `post_match`) در تمام فرمت‌های `4:5`، `9:16` و `16:9` روی `unified_shell.py`
  5. جایگزینی ایموجی `⚽` با آیکون SVG اختصاصی (`brand/icons/ball.svg`)
  6. ابزار `tools/export_design_masters.py` و تولید فایل‌های HTML مرجع + `manifest.json`
  7. گیت خودکار دیزاین‌سیستم در `visual_qa.py`
"""
from __future__ import annotations

import base64
import json
from pathlib import Path

from src.xgpedia.render.card_kit.design_tokens import (
    BRAND_LOGO_HEIGHT_PX,
    CORNER_BRACKET_OPACITY,
    CORNER_BRACKET_WIDTH,
    DESIGN_SYSTEM_ATTR,
    LEGACY_LOGO_NAVY,
    LEGACY_LOGO_RED,
    MODULE_RADIUS_PX,
    OUTER_BORDER_INSET,
    OUTER_BORDER_OPACITY,
    OUTER_BORDER_RX,
    PALETTE,
    brand_logo_data_uri,
    check_design_system_compliance,
    clear_font_css_cache,
    get_cached_font_css,
    get_stage_padding,
    normalize_brand_logo_svg,
)
from src.xgpedia.render.studio_engine import build_embedded_font_css
from src.xgpedia.render.visual_qa import (
    DESIGN_SYSTEM_MIGRATED_CARDS,
    build_flagship_card_htmls,
    check_migrated_cards_design_system,
)


def test_locked_12_design_tokens_match_plan() -> None:
    assert OUTER_BORDER_INSET == 12
    assert OUTER_BORDER_RX == 18
    assert OUTER_BORDER_OPACITY == "0.12"
    assert CORNER_BRACKET_WIDTH == "2.4"
    assert CORNER_BRACKET_OPACITY == "0.70"
    assert BRAND_LOGO_HEIGHT_PX == 46
    assert MODULE_RADIUS_PX == 22

    p45 = get_stage_padding("4:5")
    assert (p45.top, p45.bottom, p45.sides) == (24, 20, 38)
    p169 = get_stage_padding("16:9")
    assert (p169.top, p169.bottom, p169.sides) == (20, 18, 38)
    p916 = get_stage_padding("9:16")
    assert (p916.top, p916.bottom, p916.sides) == (140, 170, 38)

    assert PALETTE["bg"] == "#0D1730"
    assert PALETTE["brand"] == "#E62E45"
    assert PALETTE["pos"] == "#34D399"
    assert PALETTE["neg"] == "#FB7185"
    assert PALETTE["info"] == "#38BDF8"
    assert PALETTE["gold"] == "#F5C451"


def test_d14_brand_logo_palette_alignment() -> None:
    sample_svg = f'<svg><path fill="{LEGACY_LOGO_NAVY}"/><path fill="{LEGACY_LOGO_RED}"/></svg>'
    aligned_dark = normalize_brand_logo_svg(sample_svg, mono=False, on_dark=True)
    assert LEGACY_LOGO_RED not in aligned_dark
    assert LEGACY_LOGO_NAVY not in aligned_dark
    assert "#E62E45" in aligned_dark
    assert "#FFFFFF" in aligned_dark

    aligned_light = normalize_brand_logo_svg(sample_svg, mono=False, on_dark=False)
    assert "#0D1730" in aligned_light
    assert "#E62E45" in aligned_light

    uri = brand_logo_data_uri(mono=False, on_dark=True)
    assert uri and uri.startswith("data:image/svg+xml;base64,")
    decoded = base64.b64decode(uri.split(",", 1)[1]).decode("utf-8").upper()
    assert LEGACY_LOGO_RED not in decoded
    assert LEGACY_LOGO_NAVY not in decoded
    assert "#E62E45" in decoded


def test_r37_offline_font_css_is_cached_in_memory() -> None:
    clear_font_css_cache()
    css_1 = get_cached_font_css()
    css_2 = build_embedded_font_css()
    assert css_1 is css_2
    assert "Vazirmatn" in css_1
    assert "JetBrains Mono" in css_1


def test_reference_cards_pass_design_system_gate_across_all_formats() -> None:
    from tools.export_design_masters import _render_master_post_match, _render_master_pre_match

    for card_id, fn in (("pre_match", _render_master_pre_match), ("post_match", _render_master_post_match)):
        for fmt in ("4:5", "9:16", "16:9"):
            html_str = fn(fmt)
            issues = check_design_system_compliance(html_str, f"{card_id}({fmt})", fmt=fmt)
            assert not issues, f"Compliance issues for {card_id}({fmt}): {issues}"
            assert DESIGN_SYSTEM_ATTR in html_str
            assert f'data-xg-card="{card_id}"' in html_str
            assert f'data-xg-fmt="{fmt}"' in html_str
            if card_id == "post_match":
                # تصمیم ۱۱: حذف ایموجی ⚽ و استفاده از آیکون SVG اختصاصی
                assert "⚽" not in html_str
                assert "sc-ball-ic" in html_str


def test_visual_qa_design_system_gate_detects_regressions() -> None:
    htmls = build_flagship_card_htmls()
    report = check_migrated_cards_design_system(htmls)
    assert set(report.keys()) == set(DESIGN_SYSTEM_MIGRATED_CARDS)
    for name, issues in report.items():
        assert not issues, f"{name} failed visual_qa design system gate: {issues}"

    # شبیه‌سازی رگرسیون: حذف مارکر پوسته و خراب‌کردن ضخامت گوشه‌ها
    broken = htmls["pre_match"].replace(DESIGN_SYSTEM_ATTR, "").replace('stroke-width="2.4"', 'stroke-width="3.2"')
    bad_issues = check_design_system_compliance(broken, "broken_pre_match", fmt="4:5")
    assert len(bad_issues) >= 2


def test_export_design_masters_generates_compliant_files(tmp_path: Path) -> None:
    from tools.export_design_masters import export_design_masters

    manifest = export_design_masters(out_dir=tmp_path, cards=["pre_match", "post_match"], formats=["4:5"], strict=True)
    assert manifest["all_compliant"] is True
    assert manifest["total_exported"] == 2
    assert (tmp_path / "pre_match.html").exists()
    assert (tmp_path / "post_match.html").exists()
    manifest_file = tmp_path / "manifest.json"
    assert manifest_file.exists()
    loaded = json.loads(manifest_file.read_text(encoding="utf-8"))
    assert loaded["total_exported"] == 2
