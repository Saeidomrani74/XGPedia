"""D239 — قالب استودیوی انتقال برای دادهٔ نبوده، پیش‌فرض ساختگی نمی‌کشد (سیاهه §۱۹)."""
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "studio_templates" / "transfer_radar.html"

PIPELINE = "مسیر پیشرفت معامله"
HEATMAP = "نقشه حرارتی و نقش جدید"


@pytest.fixture(scope="module")
def browser():
    sync_api = pytest.importorskip("playwright.sync_api")
    with sync_api.sync_playwright() as p:
        try:
            b = p.chromium.launch()
        except sync_api.Error as e:
            pytest.skip(f"chromium در دسترس نیست: {e}")
        yield b
        b.close()


@pytest.fixture
def open_studio(browser, tmp_path):
    """قالب را (با حذف اختیاری بخشی از دادهٔ پیش‌فرض‌ها) آفلاین باز می‌کند."""
    pages = []

    def _open(*strip: str):
        html = SRC.read_text(encoding="utf-8")
        for pattern in strip:
            html, n = re.subn(pattern, "", html)
            assert n, pattern
        f = tmp_path / "t.html"
        f.write_text(html, encoding="utf-8")
        page = browser.new_page()
        pages.append(page)
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.route(re.compile(r"^https?://"), lambda route: route.abort())
        page.goto(f.as_uri(), wait_until="domcontentloaded")
        assert not errors
        return page

    yield _open
    for page in pages:
        page.close()


def _slide(page, sid: str) -> str:
    page.evaluate("s => document.querySelector(`.sb[data-s=${s}]`).click()", sid)
    return page.evaluate("() => document.getElementById('ea').innerHTML")


def _type(page, field: str, value: str) -> str:
    page.evaluate(
        "([i, v]) => { const e = document.getElementById(i); e.value = v;"
        " e.dispatchEvent(new Event('input')); }",
        [field, value],
    )
    return page.evaluate("() => document.getElementById('ea').innerHTML")


def test_full_preset_still_shows_everything(open_studio) -> None:
    page = open_studio()
    assert PIPELINE in _slide(page, "slide1")
    heat = _slide(page, "slide2")
    assert HEATMAP in heat and 'marker-end="url(#arw)"' in heat


def test_missing_stage_hides_pipeline(open_studio) -> None:
    page = open_studio(r",stage:\d")
    assert PIPELINE not in _slide(page, "slide1")


def test_missing_hotspots_hides_heatmap(open_studio) -> None:
    page = open_studio(r",hotspots:\[(\[[\d,]+\],?)+\]")
    assert HEATMAP not in _slide(page, "slide2")


def test_missing_arrow_draws_no_movement(open_studio) -> None:
    page = open_studio(r",arrow:\[[\d,]+\]")
    heat = _slide(page, "slide2")
    assert HEATMAP in heat and 'marker-end="url(#arw)"' not in heat


def test_cleared_age_is_hidden(open_studio) -> None:
    page = open_studio()
    age_span = re.compile(r"<span>[^<]*ساله</span>")  # فقط سن سربرگ، نه «قرارداد ۵ ساله»
    assert age_span.search(_slide(page, "slide1"))
    assert not age_span.search(_type(page, "e-age", ""))


def test_cleared_shirt_number_is_not_nine(open_studio) -> None:
    page = open_studio()
    _type(page, "e-num", "")
    jersey = _slide(page, "slide1")
    assert not re.search(r">\s*(۹|9|null|undefined)\s*</text>", jersey)
    heat = _slide(page, "slide2")
    assert not re.search(r">\s*(null|undefined)\s*</text>", heat)
