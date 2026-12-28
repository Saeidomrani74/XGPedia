"""فاز ۷ / TEST-02 (ب) — HTML کارت‌های مرجع بایت‌به‌بایت پین شده است.

اگر ظاهر کارتی عمداً عوض شد: ``python tools/card_html_pins.py --write``.
برای دیدن اختلاف: ``--dump <dir>`` را پیش و پس از تغییر اجرا و دو پوشه را مقایسه کنید.
"""
from __future__ import annotations

import json
import subprocess
import sys

import pytest

from tools.card_html_pins import _HERMETIC, PINS_FILE, digest, render_pages


@pytest.fixture(scope="module")
def pages() -> dict[str, str]:
    return render_pages()


def _pins() -> dict[str, str]:
    return json.loads(PINS_FILE.read_text(encoding="utf-8"))


def test_every_reference_card_and_format_is_pinned(pages: dict[str, str]) -> None:
    from src.xgpedia.design_masters import MASTER_EXPORTERS
    from src.xgpedia.render.card_kit.design_tokens import FORMATS

    expected = {f"{card}|{fmt}" for card in MASTER_EXPORTERS for fmt in FORMATS}
    assert set(pages) == expected
    assert set(_pins()) == expected


def test_reference_card_html_matches_pins(pages: dict[str, str]) -> None:
    pins = _pins()
    changed = sorted(key for key, html in pages.items() if digest(html) != pins.get(key))
    assert not changed, f"HTML این کارت‌ها عوض شده: {changed}"


def test_pin_render_has_no_network() -> None:
    """سیستم دارای اینترنت نشان‌ها را دانلود می‌کرد و پین ۱۵ کارت قرمز می‌شد."""
    probe = """
import urllib.request
try:
    urllib.request.urlopen("http://127.0.0.1:9/", timeout=3)
except OSError as exc:
    print(exc)
"""
    res = subprocess.run([sys.executable, "-c", _HERMETIC + probe], capture_output=True, text=True, timeout=30)
    assert "network disabled" in res.stdout, res.stdout + res.stderr
