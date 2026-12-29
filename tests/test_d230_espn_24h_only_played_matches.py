"""D230: کارت ۲۴ ساعته فقط بازی واقعاً تمام‌شده و دارای امتیاز را نشان می‌دهد (null ≠ 0)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

import pytest

from src.xgpedia.providers.matchday_results_free import parse_espn_finished_24h_matches

_NOW = datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc)


def _parse(status: dict[str, Any], home: dict[str, Any], away: dict[str, Any]) -> list[dict[str, Any]]:
    sides = [
        {"homeAway": side, "team": {"id": tid, "displayName": name}, **extra}
        for side, tid, name, extra in (("home", "1", "Arsenal", home), ("away", "2", "Chelsea", away))
    ]
    payload = {"events": [{
        "id": "e1",
        "name": "Chelsea at Arsenal",
        "date": (_NOW - timedelta(hours=5)).isoformat(),
        "competitions": [{"status": {"type": status}, "competitors": sides}],
    }]}
    return parse_espn_finished_24h_matches(
        payload, slug="eng.1", league_fa="لیگ برتر انگلیس", league_en="PREMIER LEAGUE", now_utc=_NOW,
    )


@pytest.mark.parametrize("detail", ["Postponed", "Canceled", "Abandoned"])
def test_unplayed_post_event_is_not_a_result(detail: str) -> None:
    status = {"state": "post", "completed": False, "shortDetail": detail}
    assert _parse(status, {"score": "0"}, {"score": "0"}) == []


@pytest.mark.parametrize("missing", [{}, {"score": None}, {"score": ""}])
def test_missing_score_never_becomes_zero(missing: dict[str, Any]) -> None:
    status = {"state": "post", "completed": True, "shortDetail": "FT"}
    assert _parse(status, missing, {"score": "1"}) == []
    assert _parse(status, {"score": "1"}, missing) == []


@pytest.mark.parametrize("detail", ["FT", "AET", "FT-Pens"])
def test_completed_match_stays_with_real_zero(detail: str) -> None:
    status = {"state": "post", "completed": True, "shortDetail": detail}
    found = _parse(status, {"score": "0"}, {"score": 0})
    assert [(m["home"]["score"], m["away"]["score"]) for m in found] == [(0, 0)]
