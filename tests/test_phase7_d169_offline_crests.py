"""D169: رندر نشان دانلود نمی‌کند؛ دانلود فقط در مرحلهٔ دریافت داده (sync) است."""
from __future__ import annotations

import base64
import urllib.request

import pytest

from src.xgpedia import sync
from src.xgpedia.providers import dynamic_crests as dyn
from src.xgpedia.providers import pl_badges_free as pl
from src.xgpedia.providers import shared
from src.xgpedia.providers import ucl_badges_free as ucl
from src.xgpedia.render import cards

PNG = b"\x89PNG\r\n\x1a\n" + b"X" * 900 + b"IEND\xaeB`\x82"
PNG_URI = "data:image/png;base64," + base64.b64encode(PNG).decode("ascii")


class _Response:
    def __enter__(self):
        return self

    def __exit__(self, *exc):
        return False

    def read(self, *args):
        return PNG


@pytest.fixture()
def net(tmp_path, monkeypatch):
    """شبکهٔ ساختگی + کش و پوشهٔ نشان خالی (مستقل از دارایی‌های مالک)."""
    calls: list[str] = []
    state = {"online": True}

    def urlopen(req, *args, **kwargs):
        calls.append(getattr(req, "full_url", req))
        if not state["online"]:
            raise OSError("offline")
        return _Response()

    monkeypatch.setattr(urllib.request, "urlopen", urlopen)
    for module in (pl, ucl):
        monkeypatch.setattr(module, "LOCAL_CRESTS_DIR", tmp_path / "crests")
    for module in (pl, ucl, dyn):
        monkeypatch.setattr(module, "BADGE_CACHE_DIR", tmp_path / "badges")
    monkeypatch.setattr(dyn, "LOGO_REGISTRY_FILE", tmp_path / "team_logos.json")
    monkeypatch.setattr(dyn, "_UCL_DIRECTORY_FETCHED", False)
    monkeypatch.setattr(pl, "_MEM_CACHE", {})
    monkeypatch.setattr(shared, "_FAILED_FETCHES", {})
    for module in (cards, dyn):
        monkeypatch.setattr(module, "team_crest_path", lambda name: None)
    return calls, state, tmp_path


@pytest.mark.parametrize("team", ["Arsenal", "Inter Milan", "Sabah FK"])
def test_render_never_downloads(net, team) -> None:
    calls, _, _ = net
    dyn.register_team_logo("Sabah FK", "https://example.invalid/sabah.png")
    assert cards._crest_data_uri(team) is None
    assert calls == []


@pytest.mark.parametrize("team", ["Arsenal", "Inter Milan", "Sabah FK"])
def test_prefetch_downloads_then_render_reads_cache(net, team) -> None:
    calls, state, _ = net
    dyn.register_team_logo("Sabah FK", "https://example.invalid/sabah.png")
    assert dyn.prefetch_crests([team]) == 1
    assert calls
    state["online"] = False
    calls.clear()
    assert cards._crest_data_uri(team) == PNG_URI
    assert calls == []


def test_crest_downloaded_later_is_seen_without_restart(net) -> None:
    _, _, tmp_path = net
    (tmp_path / "crests").mkdir()
    (tmp_path / "crests" / "ARS.svg").write_text("<svg>" + "x" * 200 + "</svg>", encoding="utf-8")
    assert cards._crest_data_uri("Arsenal").startswith("data:image/svg+xml;")
    (tmp_path / "badges").mkdir(exist_ok=True)
    (tmp_path / "badges" / "pl_t3.png").write_bytes(PNG)  # sync در پردازش دیگر
    assert cards._crest_data_uri("Arsenal") == PNG_URI


def test_prefetch_skips_real_local_crest(net, monkeypatch) -> None:
    calls, _, tmp_path = net
    real = tmp_path / "REAL.svg"
    real.write_text("<svg>" + "x" * 3000 + "</svg>", encoding="utf-8")
    monkeypatch.setattr(dyn, "team_crest_path", lambda name: real)
    assert dyn.prefetch_crests(["Arsenal"]) == 1
    assert calls == []


def test_prefetch_stops_at_time_budget(net, monkeypatch) -> None:
    calls, _, _ = net
    ticks = iter([0.0, 1.0, 50.0])
    monkeypatch.setattr(dyn.time, "monotonic", lambda: next(ticks, 50.0))
    monkeypatch.setattr(dyn, "prefetch_crest", lambda name: calls.append(name) or True)
    assert dyn.prefetch_crests(["A", "B", "C"], budget_s=45.0) == 1
    assert calls == ["A"]


def test_sync_prefetches_fixture_teams_and_never_raises(net, monkeypatch) -> None:
    from src.xgpedia.db import db, init_db

    init_db()
    with db() as conn:
        conn.execute(
            "INSERT OR REPLACE INTO fixtures (fixture_id, provider, competition, season, kickoff_utc,"
            " home_team, away_team, collected_at) VALUES ('t:d169', 't', 'x', 'x', '2099-01-01T00:00:00Z',"
            " 'D169 Home', 'D169 Away', '2026-01-01')"
        )
    seen: list[str] = []
    monkeypatch.setattr(dyn, "prefetch_crests", lambda names, **kw: seen.extend(names) or len(seen))
    try:
        sync.prefetch_fixture_crests()
        assert seen[:2] == ["D169 Home", "D169 Away"]

        def boom(*args, **kwargs):
            raise RuntimeError("x")

        monkeypatch.setattr(dyn, "prefetch_crests", boom)
        assert sync.prefetch_fixture_crests() == 0
    finally:
        with db() as conn:
            conn.execute("DELETE FROM fixtures WHERE fixture_id = 't:d169'")
