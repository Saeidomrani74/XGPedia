"""PERF-09: شکست دریافت لوگو برای مدتی محدود حافظه می‌شود؛ کد ESPN هرگز کد لیگ برتر نیست."""
from __future__ import annotations

import urllib.request

import pytest

from src.xgpedia.providers import dynamic_crests, shared
from src.xgpedia.providers import pl_badges_free as pl
from src.xgpedia.providers import ucl_badges_free as ucl


@pytest.fixture()
def offline(tmp_path, monkeypatch):
    fetched: list[str] = []

    def failing(req, *args, **kwargs):
        fetched.append(req.full_url)
        raise OSError("offline")

    monkeypatch.setattr(urllib.request, "urlopen", failing)
    for module in (pl, ucl):
        monkeypatch.setattr(module, "BADGE_CACHE_DIR", tmp_path / "badges")
        monkeypatch.setattr(module, "LOCAL_CRESTS_DIR", tmp_path / "crests")
    monkeypatch.setattr(dynamic_crests, "BADGE_CACHE_DIR", tmp_path / "badges")
    monkeypatch.setattr(pl, "_MEM_CACHE", {})
    monkeypatch.setattr(shared, "_FAILED_FETCHES", {})
    clock = [1000.0]
    monkeypatch.setattr(shared.time, "monotonic", lambda: clock[0])
    return fetched, clock


def test_missing_pl_badge_is_tried_once_per_period(offline) -> None:
    fetched, clock = offline
    assert [pl.get_pl_badge_data_uri("Arsenal") for _ in range(10)] == [None] * 10
    assert len(fetched) == 2  # یک تلاش: دو اندازه
    clock[0] += shared.FAILED_FETCH_TTL + 1
    pl.get_pl_badge_data_uri("Arsenal")
    assert len(fetched) == 4


def test_missing_ucl_badge_never_uses_espn_id_as_pl_code(offline) -> None:
    fetched, _ = offline
    assert [pl.get_pl_badge_data_uri("Inter Milan") for _ in range(10)] == [None] * 10
    assert len(fetched) == 1
    assert "espncdn.com" in fetched[0]


def test_wrong_disk_cache_of_espn_id_is_not_served(offline, tmp_path) -> None:
    (tmp_path / "badges").mkdir()
    (tmp_path / "badges" / "pl_t110.png").write_bytes(b"\x89PNG" + b"0" * 900)  # لوگوی استوک
    assert pl.get_pl_badge_data_uri("Inter Milan", fetch_network=False) is None


def test_missing_dynamic_crest_is_tried_once_per_period(offline, monkeypatch) -> None:
    fetched, _ = offline
    monkeypatch.setattr(dynamic_crests, "_lookup_registered_url", lambda name: "https://example.invalid/x.png")
    for _ in range(5):
        assert dynamic_crests.fetch_and_cache_crest_data_uri("Nowhere FC") is None
    assert fetched == ["https://example.invalid/x.png"]


def test_local_crest_still_wins_without_network(offline, tmp_path) -> None:
    (tmp_path / "crests").mkdir()
    (tmp_path / "crests" / "INT.svg").write_text("<svg>" + "x" * 200 + "</svg>")
    assert pl.get_pl_badge_data_uri("Inter Milan").startswith("data:image/svg+xml;base64,")
