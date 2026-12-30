"""D233: کارت نمرات بازیکنان برای بازیِ پنالتی یا وقت اضافه «FT» نمی‌نویسد.

هر دو مسیر ESPN پوشش داده می‌شود: scoreboard (فهرست) و summary (خودِ کارت).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.xgpedia.providers import opta_hub
from src.xgpedia.providers import players_rating_free as pr

CASES = [
    ({"name": "STATUS_FINAL_PEN", "shortDetail": "FT-Pens"}, "PEN"),
    ({"shortDetail": "FT-Pens"}, "PEN"),
    ({"name": "STATUS_FINAL_AET", "shortDetail": "AET"}, "AET"),
    ({"name": "STATUS_FULL_TIME", "shortDetail": "FT"}, "FT"),
]


def _sides() -> list[dict]:
    return [
        {"homeAway": where, "score": "1", "team": {"id": where, "displayName": name}}
        for where, name in (("home", "Arsenal"), ("away", "Chelsea"))
    ]


def _scoreboard_item(status_type: dict) -> dict:
    payload = {"events": [{"id": "1", "competitions": [{
        "date": "2026-12-20T18:00Z",
        "status": {"type": {"state": "post", "completed": True, **status_type}},
        "competitors": _sides(),
    }]}]}
    items = pr.parse_espn_scoreboard_finished_24h(
        payload, league_slug="eng.1", league_fa="لیگ", league_en="PREMIER LEAGUE",
        now_utc=datetime(2026, 12, 20, 22, 0, tzinfo=timezone.utc),
    )
    assert len(items) == 1
    return items[0]


def _summary(status_type: dict | None) -> dict:
    comp: dict = {"competitors": _sides()}
    if status_type is not None:
        comp["status"] = {"type": {"state": "post", "completed": True, **status_type}}
    rosters = [
        {"homeAway": where, "roster": [
            {"starter": True, "athlete": {"displayName": f"{where} {i}"}} for i in range(11)
        ]}
        for where in ("home", "away")
    ]
    return {"header": {"competitions": [comp]}, "rosters": rosters}


@pytest.mark.parametrize(("status_type", "label"), CASES)
def test_scoreboard_label_follows_espn_status(status_type: dict, label: str) -> None:
    assert _scoreboard_item(status_type)["statusTag"] == f"پایان مسابقه • {label}"


@pytest.mark.parametrize(("status_type", "label"), CASES)
def test_summary_label_follows_espn_status(status_type: dict, label: str) -> None:
    parsed = pr.parse_espn_match_summary(
        _summary(status_type), league_slug="eng.1", league_fa="لیگ",
        league_en="PREMIER LEAGUE", event_id="1",
    )
    assert parsed is not None
    assert parsed["statusTag"] == f"پایان مسابقه • {label}"


def test_hydrate_keeps_scoreboard_label_when_summary_has_no_status(monkeypatch: pytest.MonkeyPatch) -> None:
    item = _scoreboard_item({"name": "STATUS_FINAL_PEN"})
    monkeypatch.setattr(pr, "_http_get_json", lambda *a, **k: _summary(None))
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda *a, **k: None)

    hydrated = pr.hydrate_players_rating_match(item)

    assert hydrated["needs_summary_fetch"] is False
    assert hydrated["statusTag"] == "پایان مسابقه • PEN"
