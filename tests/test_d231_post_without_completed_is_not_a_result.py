"""D231: رویداد «post» ناتمام (Postponed/Canceled/Abandoned) نتیجهٔ تمام‌شده نیست."""
from datetime import datetime, timedelta, timezone

import pytest

from src.xgpedia.providers import espn_free, live_ticker_free, players_rating_free

NOW = datetime(2026, 12, 29, 20, 0, tzinfo=timezone.utc)
KICKOFF = (NOW - timedelta(hours=3)).strftime("%Y-%m-%dT%H:%MZ")


def _event(completed, name="STATUS_POSTPONED", eid="1"):
    st = {"state": "post", "name": name}
    if completed is not None:
        st["completed"] = completed
    sides = [
        {"homeAway": ha, "score": "0", "team": {"id": tid, "displayName": team}}
        for ha, tid, team in (("home", "10", "Arsenal"), ("away", "20", "Chelsea"))
    ]
    comp = {"date": KICKOFF, "status": {"type": st}, "competitors": sides}
    return {"id": eid, "date": KICKOFF, "status": {"type": st}, "competitions": [comp]}


def _results(ev):
    payload = {"events": [ev]}
    return {
        "team_stats": espn_free.parse_espn_scoreboard_finished(payload),
        "summary": espn_free.parse_espn_finished_summary({}, scoreboard_event=ev),
        "rating": players_rating_free.parse_espn_scoreboard_finished_24h(
            payload, league_slug="eng.1", league_fa="لیگ برتر", league_en="Premier League", now_utc=NOW
        ),
        "ticker": live_ticker_free.build_live_ticker_item(
            ev, None, league_slug="eng.1", competition_fa="لیگ برتر", competition_en="Premier League"
        ),
    }


@pytest.mark.parametrize("name", ["STATUS_POSTPONED", "STATUS_CANCELED", "STATUS_ABANDONED"])
@pytest.mark.parametrize("completed", [False, None])
def test_unfinished_post_is_rejected_everywhere(name, completed):
    got = _results(_event(completed, name))
    assert not any(got.values()), {k: bool(v) for k, v in got.items()}


def test_completed_match_is_still_accepted_everywhere():
    got = _results(_event(True, "STATUS_FULL_TIME"))
    assert all(got.values()), {k: bool(v) for k, v in got.items()}
    assert got["ticker"]["phase"] == "FT"


def test_postponed_match_does_not_count_in_timing_wave():
    def played(eid):
        ev = _event(True, "STATUS_FULL_TIME", eid)
        ev["competitions"][0]["details"] = [
            {"scoringPlay": True, "team": {"id": "10"}, "clock": {"value": 600}}
        ]
        return ev

    wave = espn_free.parse_espn_timing_wave(
        {"events": [played("1"), played("2"), _event(False, eid="3")]}
    )
    assert wave["Arsenal"][0] == 1.0
