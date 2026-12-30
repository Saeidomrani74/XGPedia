"""D244: وضعیت، گرید، آمار غیبت، سابقه و ناحیهٔ نبوده پنهان می‌شوند (سیاهه §۲۲؛ null ≠ 0)."""
import pytest

from src.xgpedia.publishers.modular_cards_bot import render_modular_customizer_view
from src.xgpedia.render.card_kit.injury_card import (
    build_injury_caption,
    get_injury_modules,
    render_injury_html,
)
from tests import test_d243_injury_studio_no_defaults as d243

# fixtureهای مشترک با D243
browser, open_studio = d243.browser, d243.open_studio
SCAN, _all_slides = d243.SCAN, d243._all_slides

OUT = "غیبت قطعی"
SEV_BIG, SEV_PILL = 'in-g8 in-sev-big"', 'class="in-sev-pill"'
GRADE = 'class="fm in-grade-pill"'


def _item(**extra):
    return {"player": {"name": "آزمایشی"}, "injury": {"diagnosis": "ضربدیدگی"}, **extra}


def _render(module, header_mode="full", **extra):
    return render_injury_html(_item(**extra), enabled_modules=[module], header_mode=header_mode)


@pytest.mark.parametrize("sev", [None, "", "??"])
@pytest.mark.parametrize("mode", ["full", "compact"])
def test_card_hides_unknown_severity(sev, mode):
    html = _render("anatomical", mode, injury={"diagnosis": "x", "severity": sev})
    assert OUT not in html and "MEDICAL" not in html
    assert SEV_BIG not in html and SEV_PILL not in html and GRADE not in html


def test_card_shows_known_severity_and_grade():
    html = _render("anatomical", injury={"diagnosis": "x", "severity": "out", "grade": "GRADE II"})
    assert OUT in html and SEV_BIG in html and GRADE in html and "GRADE II" in html


def test_caption_omits_unknown_severity():
    cap = build_injury_caption(_item())
    assert OUT not in cap and "وضعیت" not in cap and "ضربدیدگی" in cap


def test_bot_panel_does_not_assume_severity():
    st = {"item": _item(), "severity": None, "slide": "slide1", "header_mode": "full",
          "fmt": "4:5", "modules": [], "platform": "telegram"}
    text, kb = render_modular_customizer_view("injury_lab", st)
    assert "🚨 وضعیت" not in text
    assert not [b for row in kb.inline_keyboard for b in row
                if ":opt:sv:" in (b.callback_data or "") and b.text.startswith("✅")]


def test_impact_drops_rows_with_a_missing_side():
    rows = [{"label": "کامل", "w": 2, "wo": 0}, {"label": "ناقص", "w": 2}]
    html = _render("impact", impact={"rows": rows})
    assert "کامل" in html and "ناقص" not in html


@pytest.mark.parametrize("row", [{"w": 1}, {"wo": 1}, {"w": None, "wo": 1}, {"w": "x", "wo": 1}])
def test_impact_module_is_missing_without_a_complete_row(row):
    mods, _ = get_injury_modules(_item(impact={"rows": [row]}))
    assert "impact" not in [m["id"] for m in mods]


def test_history_drops_unknown_values():
    html = _render("history", history={"seasons": [{"yr": "23/24"}, {"yr": "24/25", "days": 0}]})
    assert "24/25" in html and "23/24" not in html
    assert "کل ۳ فصل" not in html and "ریسک عود مجدد</div>" not in html


def test_history_keeps_real_zero_totals():
    hist = {"seasons": [{"yr": "24/25", "days": 0}], "totalDays": 0}
    html = _render("history", history=hist)
    assert "۰ روز</div>" in html and "بازی</div>" not in html


def test_history_module_is_missing_without_days():
    mods, _ = get_injury_modules(_item(history={"seasons": [{"yr": "23/24"}]}))
    assert "history" not in [m["id"] for m in mods]


def test_card_hides_scan_for_unspecified_zone():
    html = _render("anatomical", injury={"diagnosis": "x", "zone": "unspecified"})
    assert SCAN not in html and "UNSPECIFIED" not in html


# ── قالب استودیو ────────────────────────────────────────────────


def _slides_without_errors(page) -> str:
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    html = _all_slides(page)
    assert not errors
    return html


def _bad(html: str) -> list[str]:
    return [t for t in ("NaN", "undefined", "null") if t in html]


def test_studio_hides_missing_severity_and_grade(open_studio):
    page = open_studio(r'severity:"[a-z]+",|grade:"[^"]*",')
    html = _slides_without_errors(page) + page.inner_html("#prb")
    assert OUT not in html and not _bad(html)


def test_studio_hides_missing_history_numbers(open_studio):
    page = open_studio(r",days:\d+|totalDays:\d+,|,missedGames:\d+")
    html = _slides_without_errors(page)
    assert "کل ۳ فصل" not in html and not _bad(html)


def test_studio_hides_incomplete_impact_rows(open_studio):
    page = open_studio(r",wo:[\d.]+")
    html = _slides_without_errors(page)
    assert "شوک آماری غیبت" not in html and not _bad(html)


def test_studio_hides_scan_for_unspecified_zone(open_studio):
    page = open_studio(r'zone:"(hamstring|acl|groin|ankle)"', 'zone:"unspecified"')
    assert SCAN not in _slides_without_errors(page)
