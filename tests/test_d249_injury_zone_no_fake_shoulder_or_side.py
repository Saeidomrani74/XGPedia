"""D249: کمر/دنده/بازو/دست ناحیهٔ شانه نیست؛ برچسب ناحیه سمت ساختگی ندارد."""
from pathlib import Path

import pytest

from src.xgpedia.providers import injury_free as inj
from src.xgpedia.render.card_kit.injury_card import INJURY_ZONES, render_injury_html


@pytest.mark.parametrize("news", [
    "Back injury - Unknown return date", "Lower back strain", "Rib injury",
    "Broken arm", "Wrist injury", "Broken hand",
])
def test_non_shoulder_parts_have_no_zone(news):
    assert inj.detect_injury_zone(news) == "unspecified"


@pytest.mark.parametrize("news", ["Shoulder injury", "Broken collarbone"])
def test_shoulder_is_still_detected(news):
    assert inj.detect_injury_zone(news) == "shoulder"


def test_card_hides_scan_but_keeps_diagnosis_for_back_injury():
    diag, _ = inj.translate_injury_diagnosis_fa("Back injury - Unknown return date")
    html = render_injury_html({
        "player": {"name": "تست", "club": "آرسنال"},
        "injury": {"zone": inj.detect_injury_zone("Back injury"), "diagnosis": diag},
    })
    assert diag == "آسیب‌دیدگی کمر" and diag in html
    assert "BIOMECHANICAL SCAN" not in html


def test_zone_labels_claim_no_side():
    studio = Path("studio_templates/injury_lab.html").read_text(encoding="utf-8")
    table = studio[studio.index("const t={head:{"):studio.index("},z0={")]
    assert "راست" not in table and "چپ" not in table
    assert not [z["fa"] for z in INJURY_ZONES.values() if "راست" in z["fa"] or "چپ" in z["fa"]]
