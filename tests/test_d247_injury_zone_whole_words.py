"""D247: ناحیه و تشخیص با کلمهٔ کامل؛ زانو ≠ رباط صلیبی (سیاهه §۲۴)."""
from pathlib import Path

import pytest

from src.xgpedia.providers import injury_free as inj
from src.xgpedia.render.card_kit.injury_card import INJURY_ZONES


@pytest.mark.parametrize("news", [
    "Comeback delayed", "Alarm at the club", "Football star out", "Championship winger doubt",
    "Illness - Expected back 01 Jan", "Knock - Expected back 12 Jan", "Set to face the head coach",
])
def test_no_zone_from_unrelated_words(news):
    assert inj.detect_injury_zone(news) == "unspecified"


@pytest.mark.parametrize("news,zone", [
    ("Knee injury - Unknown return date", "knee"), ("Meniscus surgery", "knee"),
    ("ACL knee surgery", "acl"), ("Cruciate ligament injury", "acl"),
    ("Back injury - Unknown return date", "unspecified"), ("Lower back strain", "unspecified"),
    ("Broken hand", "unspecified"), ("Head injury - 75% chance of playing", "head"),
    ("Facial injury", "head"), ("Calves tightness", "calf"), ("Hamstrings", "hamstring"),
    ("Abdominal problem", "groin"),
])
def test_real_body_words(news, zone):
    assert inj.detect_injury_zone(news) == zone


@pytest.mark.parametrize("news,part", [
    ("Illness - Expected back 01 Jan", "بیماری"), ("Knock - Expected back 12 Jan", "ضرب‌خوردگی"),
    ("Championship winger knock", "ضرب‌خوردگی"), ("Back injury", "کمر"), ("Fractured toe", "انگشت پا"),
])
def test_diagnosis_uses_whole_words(news, part):
    assert part in inj.translate_injury_diagnosis_fa(news)[0]


def test_knee_zone_exists_in_card_and_studio():
    assert "صلیبی" not in INJURY_ZONES["knee"]["fa"]
    html = Path("studio_templates/injury_lab.html").read_text(encoding="utf-8")
    assert 'value="knee"' in html and "knee:{" in html
