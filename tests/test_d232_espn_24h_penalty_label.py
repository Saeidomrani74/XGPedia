"""D232: بازی تمام‌شده با پنالتی یا وقت اضافه برچسب «FT» نمی‌گیرد.

شکل وضعیت ESPN: ``STATUS_FINAL_PEN`` / ``STATUS_FINAL_AET`` و shortDetail
``FT-Pens`` / ``AET`` (ثبت‌شده در payloadهای واقعی scoreboard).
"""

from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.xgpedia.providers.matchday_results_free import parse_espn_finished_24h_matches


def _label(**status_type: str) -> str:
    def side(where: str, name: str) -> dict:
        return {"homeAway": where, "score": "1", "team": {"id": where, "displayName": name}}

    payload = {"events": [{
        "id": "1", "date": "2026-12-20T18:00Z",
        "competitions": [{
            "status": {"type": {"state": "post", "completed": True, **status_type}},
            "competitors": [side("home", "Arsenal"), side("away", "Chelsea")],
        }],
    }]}
    matches = parse_espn_finished_24h_matches(
        payload, slug="eng.1", league_fa="لیگ برتر انگلیس", league_en="PREMIER LEAGUE",
        now_utc=datetime(2026, 12, 20, 22, 0, tzinfo=timezone.utc),
    )
    assert len(matches) == 1
    return matches[0]["status"]


@pytest.mark.parametrize(
    ("status_type", "expected"),
    [
        ({"name": "STATUS_FINAL_PEN", "shortDetail": "FT-Pens"}, "PEN"),
        ({"shortDetail": "FT-Pens"}, "PEN"),
        ({"name": "STATUS_FINAL_PEN"}, "PEN"),
        ({"name": "STATUS_FINAL_AET", "shortDetail": "AET"}, "AET"),
        ({"name": "STATUS_FINAL_AET"}, "AET"),
        ({"name": "STATUS_FULL_TIME", "shortDetail": "FT"}, "FT"),
    ],
)
def test_finished_label_follows_espn_status(status_type: dict, expected: str) -> None:
    assert _label(**status_type) == expected
