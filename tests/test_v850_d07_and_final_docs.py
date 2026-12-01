"""تست‌های نسخهٔ v0.85.0: بهینه‌سازی دارایی‌های سنگین (D-07) و همگام‌سازی مستندات نهایی."""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET

from src.xgpedia.config import ROOT


def test_d07_studio_templates_have_no_large_inline_base64_and_refs_exist():
    st_dir = ROOT / "studio_templates"
    b64_re = re.compile(r"data:image/webp;base64,[A-Za-z0-9+/=]{200,}")
    ref_re = re.compile(r"\.\./brand/backgrounds/[A-Za-z0-9_./-]+\.webp")

    for name in ("breaking_news.html", "on_this_day.html", "player_fc27.html", "player_profile.html"):
        raw = (st_dir / name).read_text(encoding="utf-8")
        assert b64_re.search(raw) is None, f"Large inline base64 still present in {name}"
        refs = ref_re.findall(raw)
        assert refs, f"Expected relative brand/backgrounds references in {name}"
        for rel in refs:
            resolved = (st_dir / rel).resolve()
            assert resolved.exists() and resolved.stat().st_size > 1000, f"Missing referenced asset {rel}"


def test_d07_heavy_crest_svgs_optimized_and_valid_xml():
    crests_dir = ROOT / "brand" / "crests"
    assert (crests_dir / "PSG.svg").stat().st_size < 50_000
    assert (crests_dir / "COV.svg").stat().st_size < 150_000
    assert (crests_dir / "LIV.svg").stat().st_size < 700_000

    for code in ("LIV", "PSG", "COV", "BRG", "ALA", "HUL", "LEN", "SUN", "TOU", "VLD", "MAR"):
        p = crests_dir / f"{code}.svg"
        raw = p.read_text(encoding="utf-8")
        assert "<svg" in raw
        ET.fromstring(raw.encode("utf-8"))


def test_final_docs_updated_for_v850_and_sanitized():
    bible = (ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert re.search(r"v0\.8[5-9]\.\d+|v0\.9\d\.\d+|v[1-9]\.", bible)
    assert "C:\\Users\\saeid" not in bible
    assert "- [x] **فاز ۰ (زیرساخت واحد)**" in bible
    assert ("- [x] **موج ۶ (۳ کارت + نهایی)**" in bible or "- [x] **موج ۱ تا ۶" in bible)

    audit = (ROOT / "docs" / "AUDIT_STATUS_v0.83.3_FA.md").read_text(encoding="utf-8")
    for key in ("D-14", "D-07", "R37", "R45"):
        assert key in audit
    assert "v0.85.0" in audit

    plan = (ROOT / "docs" / "UNIFIED_DESIGN_SYSTEM_PLAN_FA.md").read_text(encoding="utf-8")
    assert "v0.85.0" in plan
