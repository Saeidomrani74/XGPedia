"""D224: پشتیبان «متن لینک» FotMob باید تطبیق بدهد و جابه‌جایی میزبان/میهمان را بشناسد."""
from __future__ import annotations

import sys
import types

import pytest

from src.xgpedia.providers import xg_engine_common as common
from src.xgpedia.providers.xg_engine_playwright import fetch_fotmob_via_playwright


class _Page:
    def __init__(self, links):
        self._links = links

    def route(self, *a, **k): ...
    def on(self, *a, **k): ...
    def goto(self, *a, **k): ...
    def wait_for_selector(self, *a, **k): ...
    def wait_for_timeout(self, *a, **k): ...

    def content(self):
        return ""

    def eval_on_selector_all(self, *a, **k):
        return self._links

    def inner_text(self, *a, **k):
        return "1.80 Expected goals (xG) 0.70"


def _fake_playwright(monkeypatch, links):
    ns = types.SimpleNamespace
    page = _Page(links)
    ctx = ns(new_page=lambda: page)
    browser = ns(new_context=lambda **k: ctx, close=lambda: None)

    class _CM:
        def __enter__(self):
            return ns(chromium=ns(launch=lambda **k: browser))

        def __exit__(self, *a):
            return False

    mod = types.ModuleType("playwright.sync_api")
    mod.sync_playwright = _CM
    monkeypatch.setitem(sys.modules, "playwright.sync_api", mod)
    common.clear_fotmob_day_cache()


@pytest.mark.parametrize(
    "text, expected",
    [
        ("Arsenal\n21:00\nChelsea", (1.80, 0.70)),
        ("Chelsea\n21:00\nArsenal", (0.70, 1.80)),
        ("Arsenal 2 - 1 Chelsea", (1.80, 0.70)),
    ],
)
def test_link_text_fallback_finds_match(monkeypatch, text, expected):
    _fake_playwright(monkeypatch, [{"href": "/matches/abc123#1", "text": text}])
    res = fetch_fotmob_via_playwright("Arsenal", "Chelsea", "2026-09-12")
    assert res is not None
    assert (res["home_xg"], res["away_xg"]) == expected


@pytest.mark.parametrize(
    "text",
    [
        "Inter Miami\n21:00\nAC Milan",  # تیم دیگر با پیشوند مشترک
        "Inter\n21:00\nMilan U21",  # تیم جوانان
        "Inter\n21:00\nRoma",  # فقط یک تیم
    ],
)
def test_link_text_fallback_rejects_other_teams(monkeypatch, text):
    _fake_playwright(monkeypatch, [{"href": "/matches/abc123#1", "text": text}])
    assert fetch_fotmob_via_playwright("Inter", "Milan", "2026-09-12") is None
