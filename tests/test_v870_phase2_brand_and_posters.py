"""تست‌های جامع تکمیل فاز ۲ (`v0.87.0`): لوگوهای زیربرندها (`brand_mono`, `light`, `iran`) و پوسترهای ویژهٔ دربی/فینال/Matchday/نتیجه سنگین/رکورد."""
from __future__ import annotations

import json
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_v870_subbrand_svg_assets_valid_and_aligned():
    from src.xgpedia.render.card_kit.brand_logos import (
        SUBBRAND_LOGO_DIR,
        get_subbrand_spec,
        list_subbrands,
        subbrand_logo_html,
        subbrand_svg_data_uri,
    )

    assert set(list_subbrands()) >= {"main", "mono", "light", "iran"}
    expected_svgs = (
        "xgpedia-mono.svg",
        "xgpedia-light.svg",
        "xgpedia-iran.svg",
        "xgpedia-club-template.svg",
    )
    for fn in expected_svgs:
        p = SUBBRAND_LOGO_DIR / fn
        assert p.exists(), f"Missing sub-brand SVG: {fn}"
        ET.fromstring(p.read_bytes())
        uri = subbrand_svg_data_uri(fn)
        assert uri and uri.startswith("data:image/svg+xml;base64,")

    # سوئیچ دو‌رنگ / تک‌رنگ و زیربرندها
    h_light = subbrand_logo_html(subbrand="light")
    assert 'data-subbrand="light"' in h_light and "LIGHT" in h_light
    h_iran = subbrand_logo_html(subbrand="iran")
    assert 'data-subbrand="iran"' in h_iran and "IRAN" in h_iran and "xg-sb-tri" in h_iran
    h_iran_mono = subbrand_logo_html(subbrand="iran", mono=True)
    assert "xg-sb-tri" not in h_iran_mono  # در حالت تک‌رنگ نوار سه‌رنگ حذف می‌شود
    h_club = subbrand_logo_html(subbrand="club", custom_label="UCL")
    assert "UCL" in h_club
    assert get_subbrand_spec("iran")["handle"] == "@XGPediaIran"


def test_v870_unified_header_supports_subbrands_and_brand_mono():
    from src.xgpedia.render.card_kit.unified_shell import build_unified_header

    hdr = build_unified_header(
        league_title="لیگ برتر ایران",
        round_text="هفته ۱۵",
        subbrand="iran",
        brand_mono=False,
    )
    assert 'data-subbrand="iran"' in hdr and "IRAN" in hdr

    hdr_mono = build_unified_header(
        league_title="فینال اروپا",
        round_text="فینال",
        subbrand="mono",
        brand_mono=True,
    )
    assert "bl-img" in hdr_mono or "bl-word" in hdr_mono


def test_v870_special_poster_all_5_modes_and_3_formats_design_system_compliant():
    from src.xgpedia.render.card_kit.design_tokens import check_design_system_compliance
    from src.xgpedia.render.card_kit.special_poster_card import (
        VALID_POSTER_MODES,
        load_special_poster_presets,
        render_special_poster_html,
    )

    presets = load_special_poster_presets()
    assert len(presets) == 5
    modes_found = {p["mode"] for p in presets}
    assert modes_found == set(VALID_POSTER_MODES)

    for p in presets:
        for fmt in ("4:5", "9:16", "16:9"):
            html = render_special_poster_html(p, fmt=fmt)
            issues = check_design_system_compliance(html, f"special_poster:{p['mode']}:{fmt}", fmt=fmt)
            assert not issues, f"Compliance failures: {issues}"
            assert 'data-xg-card="special_poster"' in html


def test_v870_design_master_special_poster_and_visual_qa_registered():
    from src.xgpedia.render.visual_qa import ALL_DESIGN_SYSTEM_CARDS

    assert "special_poster" in ALL_DESIGN_SYSTEM_CARDS
    assert len(ALL_DESIGN_SYSTEM_CARDS) >= 26

    dm_file = ROOT / "design_masters" / "special_poster.html"
    assert dm_file.exists(), "design_masters/special_poster.html must be exported"
    raw = dm_file.read_text(encoding="utf-8")
    assert 'data-xg-card="special_poster"' in raw
    assert 'data-xg-showcase="interactive"' in raw

    manifest = json.loads((ROOT / "design_masters" / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["total_exported"] >= 26
    assert manifest["all_compliant"] is True
    ids = {it["card_id"] for it in manifest["items"]}
    assert "special_poster" in ids
