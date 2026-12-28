"""REL-02 — تطبیق تاریخ مسابقه با تلورانس ۲ روز، در مرز ماه و سال هم روزشمار است."""
from __future__ import annotations

import pytest

from src.xgpedia.providers.shared import days_apart


@pytest.mark.parametrize(
    "a,b,expected",
    [
        ("2026-09-30", "2026-10-01", 1),
        ("2026-10-01", "2026-09-30", 1),
        ("2026-12-31", "2027-01-01", 1),
        ("2028-02-28", "2028-03-01", 2),
        ("2026-09-30", "2026-10-03", 3),
        ("2026-09-30 19:00:00", "2026-09-30", 0),
    ],
)
def test_days_apart(a, b, expected):
    assert days_apart(a, b) == expected


def test_fpl_fixture_is_found_across_month_boundary():
    from src.xgpedia.providers import fpl_free

    bootstrap = {"teams": [{"id": 1, "name": "Arsenal"}, {"id": 2, "name": "Chelsea"}], "elements": []}
    fixtures = [{"id": 9, "team_h": 1, "team_a": 2, "kickoff_time": "2026-10-01T19:00:00Z",
                 "team_h_score": 1, "team_a_score": 0, "stats": []}]
    bootstrap["elements"] = [{"id": i, "team": 1 + i % 2, "element_type": 3, "web_name": f"P{i}"} for i in range(1, 7)]
    live = {"elements": [{"id": i, "stats": {"minutes": 90, "bps": 10 + i}, "explain": [{"fixture": 9}]}
                         for i in range(1, 7)]}
    got = fpl_free.parse_fpl_match_post_details(bootstrap, fixtures, live, "Arsenal", "Chelsea", "2026-09-30")
    assert got is not None


def test_understat_match_is_found_across_month_boundary(monkeypatch):
    from src.xgpedia.providers import understat

    seen = []

    class Client:
        def __init__(self, **kw):
            pass

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def get(self, url):
            seen.append(url)
            return type("R", (), {"status_code": 200, "text": url})()

    match = {"id": "77", "isResult": True, "h": {"title": "Arsenal"}, "a": {"title": "Chelsea"},
             "datetime": "2026-10-01 19:00:00"}
    monkeypatch.setattr(understat.httpx, "Client", Client)
    monkeypatch.setattr(understat, "_decode_embedded_json", lambda text, var: [match] if var == "datesData" else {})
    understat.fetch_match_shots_understat("Arsenal", "Chelsea", "2026-09-30", season_start=2026, league="EPL")
    assert any(u.endswith("/match/77") for u in seen)
