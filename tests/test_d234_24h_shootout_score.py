"""D234: کارت ۲۴ ساعته برندهٔ پنالتی را نشان می‌دهد؛ عدد نبوده ساخته نمی‌شود."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.xgpedia.providers.matchday_results_free import parse_espn_finished_24h_matches
from src.xgpedia.render.card_kit.matchday_results_card import render_matchday_results_html

_MISSING = object()


def _match(home_so=_MISSING, away_so=_MISSING, status: str = "STATUS_FINAL_PEN") -> dict:
    def side(where: str, name: str, so) -> dict:
        d = {"homeAway": where, "score": "1", "team": {"id": where, "displayName": name}}
        if so is not _MISSING:
            d["shootoutScore"] = so
        return d

    payload = {"events": [{"id": "1", "competitions": [{
        "date": "2026-12-29T18:00:00Z",
        "status": {"type": {"completed": True, "name": status}},
        "competitors": [side("home", "Arsenal", home_so), side("away", "Chelsea", away_so)],
    }]}]}
    return parse_espn_finished_24h_matches(
        payload, slug="eng.league_cup", league_fa="جام", league_en="CUP",
        now_utc=datetime(2026, 12, 29, 22, 0, tzinfo=timezone.utc),
    )[0]


@pytest.mark.parametrize("raw", [(4, 3), (4.0, 3.0), ("4", "3")])
def test_shootout_scores_are_read(raw: tuple) -> None:
    m = _match(*raw)
    assert (m["home"]["shootout"], m["away"]["shootout"]) == (4, 3)


@pytest.mark.parametrize("raw", [
    (_MISSING, _MISSING), (4, _MISSING), (None, 3), ("x", 3), (True, 3), (-1, 3), (4.5, 3), (0, 0),
])
def test_incomplete_or_junk_shootout_is_not_invented(raw: tuple) -> None:
    m = _match(*raw)
    assert "shootout" not in m["home"] and "shootout" not in m["away"]


def test_shootout_ignored_when_status_is_not_penalties() -> None:
    assert "shootout" not in _match(4, 3, status="STATUS_FULL_TIME")["home"]


@pytest.mark.parametrize("slide_modules", ["featured", "bento_grid", "scoreboard"])
def test_card_shows_shootout_line_only_for_penalty_match(slide_modules: str) -> None:
    def html(m: dict) -> str:
        # bento فقط بازی‌های غیر از بازی شاخص را می‌کشد
        matches = [m, m] if slide_modules == "bento_grid" else [m]
        item = {"matches": matches, "featuredIdx": 0, "day": "۸ دی ۱۴۰۵"}
        return render_matchday_results_html(item, modules=[{"id": slide_modules, "enabled": True}])

    shown = html(_match(4, 3))
    assert 'data-shootout="4-3"' in shown
    assert "پنالتی" in shown
    assert "data-shootout" not in html(_match())
