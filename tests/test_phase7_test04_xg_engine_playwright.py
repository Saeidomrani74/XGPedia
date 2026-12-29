"""TEST-04 (ب): رفتار فعلی `xg_engine_playwright` با Playwright ساختگی (بدون مرورگر و شبکه)."""
from __future__ import annotations

import json
import sys
import threading
import types

import pytest

from src.xgpedia.providers import xg_engine_common as common
from src.xgpedia.providers import xg_engine_playwright as pw

DATE = "2026-10-01"
DAY = "https://www.fotmob.com/?date=20261001"
PREV_DAY = "https://www.fotmob.com/?date=20260930"
HREF = "/matches/arsenal-vs-chelsea/abc123#1"
MATCH = f"https://www.fotmob.com{HREF}:tab=stats"
SOFA = "https://api.sofascore.com/api/v1"


def details(home_xg: str = "1.80", away_xg: str = "0.70") -> dict:
    stats = [{"stats": [{"key": "expected_goals", "stats": [home_xg, away_xg]}]}]
    return {"content": {"stats": {"Periods": {"All": {"stats": stats}}}}}


def day_payload(home: str = "Arsenal", away: str = "Chelsea", url: str = HREF) -> dict:
    return {"leagues": [{"matches": [{"home": {"name": home}, "away": {"name": away}, "pageUrl": url}]}]}


def next_data(payload: dict) -> str:
    return f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'


class Response:
    def __init__(self, path: str, payload: dict, status: int = 200) -> None:
        self.url = f"https://www.fotmob.com{path}?q=1"
        self.status = status
        self._payload = payload

    def json(self) -> dict:
        return self._payload


class Site:
    """وضعیت مرورگر ساختگی: هر دیکشنری با URL کلید می‌خورد."""

    def __init__(self) -> None:
        self.responses: dict[str, list[Response]] = {}
        self.html: dict[str, str] = {}
        self.links: dict[str, list[dict]] = {}
        self.text: dict[str, str] = {}
        self.api: dict[str, dict] = {}
        self.goto_errors: set[str] = set()
        self.visited: list[str] = []
        self.launch_error: Exception | None = None
        self.closed = 0
        self.route_handler = None


class Page:
    def __init__(self, site: Site) -> None:
        self.site, self.url, self.handlers = site, "", []

    def route(self, pattern, handler) -> None:
        self.site.route_handler = handler

    def on(self, event, handler) -> None:
        self.handlers.append(handler)

    def goto(self, url, **kwargs) -> None:
        self.site.visited.append(url)
        self.url = url
        if url in self.site.goto_errors:
            raise TimeoutError("goto")
        for response in self.site.responses.get(url, []):
            for handler in self.handlers:
                handler(response)

    def wait_for_selector(self, selector, **kwargs) -> None:
        if not self.site.links.get(self.url):
            raise TimeoutError("selector")

    def wait_for_timeout(self, ms) -> None:
        pass

    def content(self) -> str:
        return self.site.html.get(self.url, "")

    def eval_on_selector_all(self, selector, script) -> list[dict]:
        return self.site.links.get(self.url, [])

    def inner_text(self, selector) -> str:
        return self.site.text.get(self.url, "")

    def evaluate(self, script, url):
        self.site.visited.append(url)
        return self.site.api.get(url)


class Browser:
    def __init__(self, site: Site) -> None:
        self.site = site

    def new_context(self, **kwargs):
        return types.SimpleNamespace(new_page=lambda: Page(self.site))

    def close(self) -> None:
        self.site.closed += 1


@pytest.fixture()
def site(monkeypatch) -> Site:
    fake = Site()

    class Playwright:
        def __enter__(self):
            def launch(**kwargs):
                if fake.launch_error:
                    raise fake.launch_error
                return Browser(fake)

            return types.SimpleNamespace(chromium=types.SimpleNamespace(launch=launch))

        def __exit__(self, *exc):
            return False

    module = types.ModuleType("playwright.sync_api")
    module.sync_playwright = Playwright
    monkeypatch.setitem(sys.modules, "playwright.sync_api", module)
    monkeypatch.setattr(common, "_FOTMOB_DAY_CACHE", {})
    return fake


def fotmob(diag: list[str] | None = None) -> dict | None:
    return pw.fetch_fotmob_via_playwright("Arsenal", "Chelsea", DATE, diag=diag)


def test_worker_returns_value_and_turns_errors_into_none() -> None:
    assert pw._run_worker_with_timeout(lambda cancel, holder: 7, timeout_sec=5) == 7

    def boom(cancel, holder):
        raise ValueError("x")

    assert pw._run_worker_with_timeout(boom, timeout_sec=5) is None


def test_worker_timeout_sets_cancel_and_closes_browser() -> None:
    seen: dict[str, object] = {}
    release = threading.Event()

    def slow(cancel, holder):
        seen["cancel"] = cancel
        holder["browser"] = types.SimpleNamespace(close=lambda: seen.update(closed=True) or release.set())
        release.wait(5)

    assert pw._run_worker_with_timeout(slow, timeout_sec=0.2) is None
    assert seen["cancel"].is_set() and seen["closed"] is True


def test_fotmob_reads_match_list_and_details_from_intercepted_json(site) -> None:
    site.responses = {DAY: [Response("/api/data/matches", day_payload())],
                      MATCH: [Response("/api/data/matchDetails", details())]}
    out = fotmob()
    assert (out["home_xg"], out["away_xg"], out["provider"]) == (1.8, 0.7, "fotmob")
    assert site.visited == [DAY, MATCH]
    assert site.closed == 1


def test_fotmob_blocks_heavy_resources_only(site) -> None:
    fotmob()
    done: list[str] = []
    for kind in ("image", "media", "font", "stylesheet", "document", "xhr"):
        route = types.SimpleNamespace(
            request=types.SimpleNamespace(resource_type=kind),
            abort=lambda k=kind: done.append(f"abort:{k}"),
            continue_=lambda k=kind: done.append(f"go:{k}"),
        )
        site.route_handler(route)
    assert done == ["abort:image", "abort:media", "abort:font", "abort:stylesheet", "go:document", "go:xhr"]


def test_fotmob_swaps_sides_when_listing_is_reversed(site) -> None:
    site.responses = {DAY: [Response("/api/matches", day_payload("Chelsea", "Arsenal"))],
                      MATCH: [Response("/api/matchDetails", details())]}
    out = fotmob()
    assert (out["home_xg"], out["away_xg"]) == (0.7, 1.8)


@pytest.mark.parametrize("source", ["next_data", "slug"])
def test_fotmob_match_url_fallbacks(site, source) -> None:
    if source == "next_data":
        site.html[DAY] = next_data(day_payload())
    else:
        site.links[DAY] = [{"href": HREF, "text": ""}]
    site.responses[MATCH] = [Response("/api/matchDetails", details())]
    assert fotmob()["home_xg"] == 1.8
    assert site.visited == [DAY, MATCH]


def test_fotmob_link_text_fallback_matches(site) -> None:
    # D224: وقتی فهرست ساختاریافته و اسلاگ چیزی ندهند، متن لینک کافی است
    site.links[DAY] = [{"href": "/matches/xyz#1", "text": "Arsenal 2 - 1 Chelsea"}]
    site.responses["https://www.fotmob.com/matches/xyz#1:tab=stats"] = [Response("/api/matchDetails", details())]
    assert fotmob()["home_xg"] == 1.8
    assert site.visited == [DAY, "https://www.fotmob.com/matches/xyz#1:tab=stats"]


def test_fotmob_falls_back_to_match_page_next_data_then_body_text(site) -> None:
    site.html[DAY] = next_data(day_payload())
    site.html[MATCH] = next_data(details("2.10", "1.05"))
    assert (fotmob()["home_xg"], fotmob()["away_xg"]) == (2.1, 1.05)
    site.html.pop(MATCH)
    site.text[MATCH] = "Shots\n1.25 Expected goals (xG) 0.40\nCorners"
    assert (fotmob()["home_xg"], fotmob()["away_xg"]) == (1.25, 0.4)


def test_fotmob_ignores_non_200_responses(site) -> None:
    site.html[DAY] = next_data(day_payload())
    site.responses[MATCH] = [Response("/api/matchDetails", details(), status=403)]
    diag: list[str] = []
    assert fotmob(diag) is None
    assert any("xG not found (captured_details=0)" in line for line in diag)
    assert site.closed == 1


def test_fotmob_no_match_tries_two_dates_and_reports(site) -> None:
    diag: list[str] = []
    assert fotmob(diag) is None
    assert site.visited == [DAY, PREV_DAY]
    assert len([line for line in diag if "no match" in line]) == 2


def test_fotmob_continues_after_navigation_errors(site) -> None:
    site.goto_errors = {DAY, MATCH}
    site.html[PREV_DAY] = next_data(day_payload())
    site.responses[PREV_DAY] = []
    site.html[MATCH] = next_data(details())
    diag: list[str] = []
    assert fotmob(diag)["home_xg"] == 1.8
    assert diag == ["fotmob-pw: goto date=20261001 err=TimeoutError",
                    "fotmob-pw: goto match warn=TimeoutError (continuing)"]


def test_fotmob_day_cache_skips_date_page_on_second_call(site) -> None:
    site.responses = {DAY: [Response("/api/matches", day_payload())],
                      MATCH: [Response("/api/matchDetails", details())]}
    fotmob()
    site.visited.clear()
    assert fotmob()["home_xg"] == 1.8
    assert site.visited == [MATCH]


@pytest.mark.parametrize("fetch", [pw.fetch_fotmob_via_playwright, pw.fetch_sofascore_via_playwright])
def test_browser_failure_or_missing_playwright_returns_none(site, monkeypatch, fetch) -> None:
    site.launch_error = RuntimeError("no browser")
    assert fetch("Arsenal", "Chelsea", DATE) is None
    monkeypatch.setitem(sys.modules, "playwright.sync_api", None)
    assert fetch("Arsenal", "Chelsea", DATE) is None


def _sofa_site(site, home: str, away: str, *, with_xg: bool = True) -> None:
    site.api[f"{SOFA}/sport/football/scheduled-events/{DATE}"] = {
        "events": [{"id": 9, "homeTeam": {"name": home}, "awayTeam": {"name": away}}]
    }
    key = "expectedGoals" if with_xg else "cornerKicks"
    items = [{"key": key, "homeValue": 1.5, "awayValue": 0.25}]
    site.api[f"{SOFA}/event/9/statistics"] = {
        "statistics": [{"period": "ALL", "groups": [{"statisticsItems": items}]}]
    }
    site.api[f"{SOFA}/event/9/shotmap"] = {"shotmap": [{"xg": 0.3, "isHome": True, "time": 12, "shotType": "goal"}]}


@pytest.mark.parametrize(
    ("home", "away", "xg", "shot_side"),
    [("Arsenal", "Chelsea", (1.5, 0.25), "home_shots"), ("Chelsea", "Arsenal", (0.25, 1.5), "away_shots")],
)
def test_sofascore_statistics_shotmap_and_side_swap(site, home, away, xg, shot_side) -> None:
    _sofa_site(site, home, away)
    out = pw.fetch_sofascore_via_playwright("Arsenal", "Chelsea", DATE)
    assert (out["home_xg"], out["away_xg"], out["provider"]) == (*xg, "sofascore")
    assert out[shot_side] == [[88.0, 50.0, 0.3, "goal", "", 12]]
    assert site.closed == 1


def test_sofascore_returns_none_without_event_or_xg(site) -> None:
    assert pw.fetch_sofascore_via_playwright("Arsenal", "Chelsea", DATE) is None
    assert sum("scheduled-events" in url for url in site.visited) == 3  # روز بازی، قبل و بعد
    _sofa_site(site, "Arsenal", "Chelsea", with_xg=False)
    assert pw.fetch_sofascore_via_playwright("Arsenal", "Chelsea", DATE) is None
    assert f"{SOFA}/event/9/shotmap" not in site.visited
