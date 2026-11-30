"""تست‌های نسخهٔ v0.85.4: بستن موارد ممیزی R25، R30/R31، R33/R38 و D-06."""
from __future__ import annotations

import time
from pathlib import Path

from src.xgpedia.core.bounded_cache import BoundedTTLCache, short_callback_id
from src.xgpedia.providers.breaking_news_free import parse_rss_football_xml
from src.xgpedia.providers.football_data_org import FootballDataOrg
from src.xgpedia.providers.transfer_radar_free import parse_transfer_rss_xml
import src.xgpedia.providers.xg_engine  # noqa: F401
from src.xgpedia.providers.xg_engine_playwright import _run_worker_with_timeout


def test_r25_worker_timeout_cancels_cleanly_without_daemon_thread():
    src = Path("src/xgpedia/providers/xg_engine_playwright.py").read_text(encoding="utf-8")
    assert "daemon=True" not in src
    assert "_run_worker_with_timeout" in src

    def _fast(cancel_ev, holder):
        return {"ok": True}

    assert _run_worker_with_timeout(_fast, timeout_sec=2.0, label="fast-test") == {"ok": True}

    closed = {"flag": False}

    class _FakeBrowser:
        def close(self):
            closed["flag"] = True

    def _slow(cancel_ev, holder):
        holder["browser"] = _FakeBrowser()
        cancel_ev.wait(timeout=2.0)
        return {"late": True}

    res = _run_worker_with_timeout(_slow, timeout_sec=0.05, label="slow-test")
    assert res is None
    assert closed["flag"] is True


def test_r30_r31_stable_rss_guid_link_id_and_tighter_transfer_filter():
    xml_v1 = b"""<rss><channel>
      <item>
        <guid>https://www.bbc.com/sport/football/articles/c12345</guid>
        <title>Arsenal sign midfielder from Real Sociedad</title>
        <description>Arsenal complete a 60m transfer deal for the midfielder.</description>
        <link>https://www.bbc.com/sport/football/articles/c12345</link>
      </item>
      <item>
        <guid>https://www.bbc.com/sport/football/articles/quiz99</guid>
        <title>Football Quiz: Can you name every transfer window winner?</title>
        <description>Test your knowledge in our weekly podcast quiz.</description>
        <link>https://www.bbc.com/sport/football/articles/quiz99</link>
      </item>
    </channel></rss>"""

    xml_v2_edited_title = b"""<rss><channel>
      <item>
        <guid>https://www.bbc.com/sport/football/articles/c12345</guid>
        <title>UPDATED: Arsenal complete midfielder transfer from Real Sociedad</title>
        <description>Arsenal complete a 60m transfer deal for the midfielder.</description>
        <link>https://www.bbc.com/sport/football/articles/c12345</link>
      </item>
    </channel></rss>"""

    # R30: Edited title with same guid produces IDENTICAL stable ID in both news & transfer parsers
    n1 = parse_rss_football_xml(xml_v1, source_name="BBC Sport")
    n2 = parse_rss_football_xml(xml_v2_edited_title, source_name="BBC Sport")
    assert n1[0]["id"] == n2[0]["id"]

    t1 = parse_transfer_rss_xml(xml_v1, source_name="BBC Sport", require_transfer_kw=True)
    t2 = parse_transfer_rss_xml(xml_v2_edited_title, source_name="BBC Sport", require_transfer_kw=True)
    assert len(t1) == 1  # R31: quiz/podcast clickbait item filtered out
    assert t1[0]["id"] == t2[0]["id"]


def test_r33_r38_bounded_ttl_cache_and_short_callback_id():
    cache = BoundedTTLCache(max_items=2, ttl_sec=0.15)
    cache["a"] = 1
    cache["b"] = 2
    cache["c"] = 3
    assert len(cache) == 2
    assert "a" not in cache and "b" in cache and "c" in cache

    time.sleep(0.18)
    assert cache.get("b") is None
    assert "c" not in cache

    # R38: short IDs unchanged, long IDs get collision-free deterministic hash suffix
    assert short_callback_id("preset_messi") == "preset_messi"
    long_a = "live_transfer_very_long_identifier_prefix_000000000001"
    long_b = "live_transfer_very_long_identifier_prefix_000000000002"
    sa = short_callback_id(long_a)
    sb = short_callback_id(long_b)
    assert len(sa) <= 36 and len(sb) <= 36
    assert sa != sb
    assert sa == short_callback_id(long_a)


def test_d06_previous_season_fallback_when_new_season_empty():
    fdo = FootballDataOrg.__new__(FootballDataOrg)
    calls: list[int] = []

    class _FakeRaw:
        def __init__(self, matches):
            self.payload = {"matches": matches}

    def _fake_get(endpoint, params):
        season = int(params["season"])
        calls.append(season)
        if season == 2026:
            return _FakeRaw([])
        return _FakeRaw([{"id": 1, "status": "FINISHED"}])

    fdo._get = _fake_get
    res = fdo.played_fixtures(days_back=10, season_start=2026, competition="PL")
    assert calls == [2026, 2025]
    assert len(res.payload["matches"]) == 1
