"""D237: ۱۱ نفر اول FPL از `stats.starts` می‌آید، نه فقط از بیشترین دقیقه."""
from __future__ import annotations

from src.xgpedia.providers import fpl_free
from src.xgpedia.providers import players_rating_free as pr

IDS = range(1, 14)  # ۱۳ بازیکن میزبان در بازی ۵۰


def _explain(fixture: int, minutes: int) -> dict:
    return {"fixture": fixture, "stats": [{"identifier": "minutes", "value": minutes, "points": 0}]}


def _single(i: int, minutes: int, starts: int | None) -> dict:
    stats = {"minutes": minutes, "bps": i}
    if starts is not None:
        stats["starts"] = starts
    return {"id": i, "explain": [_explain(50, minutes)], "stats": stats}


def _double(i: int, here: int, other: int, starts: int) -> dict:
    return {"id": i, "explain": [_explain(50, here), _explain(61, other)],
            "stats": {"minutes": here + other, "bps": 40, "starts": starts}}


def _hydrate(monkeypatch, rows: list[dict]) -> tuple[set[str], set[str]]:
    boot = {"elements": [{"id": i, "team": 1, "element_type": 3, "web_name": f"P{i}"} for i in IDS]}
    bps = {"identifier": "bps", "h": [{"element": i, "value": i} for i in IDS], "a": []}
    fixtures = [{"id": 50, "team_h": 1, "team_a": 2, "team_h_score": 1, "team_a_score": 0, "stats": [bps]}]
    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda **kw: boot)
    monkeypatch.setattr(fpl_free, "fetch_fpl_live_event", lambda gw, **kw: {"elements": rows})
    monkeypatch.setattr(fpl_free, "fetch_fpl_fixtures", lambda **kw: fixtures)
    out = pr.hydrate_players_rating_match({
        "provider": "fpl", "needs_summary_fetch": True, "fpl_event": 8, "fpl_team_h": 1, "fpl_team_a": 2,
        "fpl_fixture_id": 50, "home": {"xi": []}, "away": {"xi": []},
    })
    return {p["name"] for p in out["home"]["xi"]}, {p["name"] for p in out["home"]["subs"]}


def _regulars(count: int, starts: int | None = 1) -> list[dict]:
    return [_single(i, 90, starts) for i in range(1, count + 1)]


def test_injured_starter_stays_in_xi_and_longer_substitute_does_not(monkeypatch) -> None:
    rows = [*_regulars(10), _single(11, 20, 1), _single(12, 70, 0)]
    xi, subs = _hydrate(monkeypatch, rows)
    assert "P11" in xi and "P12" not in xi and subs == {"P12"}


def test_without_starts_field_minutes_order_is_kept(monkeypatch) -> None:
    rows = [*_regulars(10, None), _single(11, 20, None), _single(12, 70, None)]
    xi, subs = _hydrate(monkeypatch, rows)
    assert "P12" in xi and subs == {"P11"}


def test_unfilled_starts_fall_back_to_minutes(monkeypatch) -> None:
    rows = [*_regulars(10, 0), _single(11, 20, 0), _single(12, 70, 0)]
    xi, subs = _hydrate(monkeypatch, rows)
    assert "P12" in xi and subs == {"P11"}


def test_double_gameweek_weekly_starts(monkeypatch) -> None:
    rows = [
        *_regulars(9),
        _double(10, here=25, other=90, starts=2),  # هر دو بازی فیکس
        _double(11, here=90, other=90, starts=0),  # هر دو بازی ذخیره
        _double(12, here=30, other=90, starts=1),  # نامعلوم؛ جای خالی با دقیقه پر می‌شود
        _double(13, here=80, other=20, starts=1),  # نامعلوم
    ]
    xi, subs = _hydrate(monkeypatch, rows)
    assert "P10" in xi and "P13" in xi
    assert subs == {"P11", "P12"}
