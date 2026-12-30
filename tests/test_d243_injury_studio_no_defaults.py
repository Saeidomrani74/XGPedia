"""D243 — قالب استودیوی مصدومیت برای دادهٔ نبوده، پیش‌فرض ساختگی نمی‌کشد (سیاهه §۲۱)."""
import re
from pathlib import Path

import pytest

SRC = Path(__file__).resolve().parent.parent / "studio_templates" / "injury_lab.html"

PROB = "شانس بازی بعد"
STAGE = "نقشه راه ریکاوری"
RISK = "ریسک عود مجدد"
FIT = "تطابق "
PIP = 'title="درجه سختی"'
AVG = "سختی "
SCAN = 'id="injGlow"'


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
    """قالب را (با حذف یا جایگزینی بخشی از دادهٔ پریست‌ها) آفلاین باز می‌کند."""
    pages = []

    def _open(pattern: str = "", repl: str = ""):
        html = SRC.read_text(encoding="utf-8")
        if pattern:
            html, n = re.subn(pattern, repl, html)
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


def _all_slides(page) -> str:
    return page.evaluate(
        "() => [...document.querySelectorAll('.sb')].map(b => b.dataset.s).map(s => {"
        " document.querySelector(`.sb[data-s=${s}]`).click();"
        " return document.getElementById('ea').innerHTML; }).join('')"
    )


def test_full_preset_still_shows_everything(open_studio) -> None:
    html = _all_slides(open_studio())
    for marker in (PROB, STAGE, RISK, FIT, PIP, AVG, SCAN):
        assert marker in html, marker


@pytest.mark.parametrize(
    ("pattern", "marker"),
    [
        (r"nextProb:\d+,", PROB),
        (r"stage:\d,", STAGE),
        (r"reinjuryRisk:\d+,", RISK),
        (r"(?<![\w.])fit:\d+,", FIT),
        (r",diff:\d(?=\})", PIP),
        (r",diff:\d(?=\})", AVG),
        (r'zone:"\w+",', SCAN),
    ],
)
def test_missing_value_is_hidden(open_studio, pattern: str, marker: str) -> None:
    html = _all_slides(open_studio(pattern))
    assert marker not in html
    assert "undefined" not in html and "NaN" not in html


@pytest.mark.parametrize(
    ("pattern", "repl", "marker"),
    [
        (r"nextProb:\d+,", "nextProb:101,", PROB),
        (r"stage:\d,", "stage:6,", STAGE),
        (r"reinjuryRisk:\d+,", 'reinjuryRisk:"x",', RISK),
        (r'zone:"\w+",', 'zone:"unknown",', SCAN),
    ],
)
def test_invalid_value_is_hidden(open_studio, pattern, repl, marker) -> None:
    assert marker not in _all_slides(open_studio(pattern, repl))


def test_real_zero_is_shown(open_studio) -> None:
    html = _all_slides(open_studio(r"reinjuryRisk:\d+,", "reinjuryRisk:0,"))
    assert RISK in html and "(۰٪)" in html
