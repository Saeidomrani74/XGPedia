"""D235: کارت نمرات بازیکنان برندهٔ پنالتی را نشان می‌دهد؛ عدد نبوده ساخته نمی‌شود."""
from __future__ import annotations

from datetime import datetime, timezone

import pytest

from src.xgpedia.providers import opta_hub
from src.xgpedia.providers import players_rating_free as pr
from src.xgpedia.render.card_kit.players_rating_card import (
    build_players_rating_caption,
    render_players_rating_html,
)

_MISSING = object()


def _sides(home_so, away_so) -> list[dict]:
    out = []
    for where, name, so in (("home", "Arsenal", home_so), ("away", "Chelsea", away_so)):
        d = {"homeAway": where, "score": "1", "team": {"id": where, "displayName": name}}
        if so is not _MISSING:
            d["shootoutScore"] = so
        out.append(d)
    return out


def _scoreboard(home_so=_MISSING, away_so=_MISSING, status: str = "STATUS_FINAL_PEN") -> dict:
    payload = {"events": [{"id": "1", "competitions": [{
        "date": "2026-12-29T18:00Z",
        "status": {"type": {"completed": True, "name": status}},
        "competitors": _sides(home_so, away_so),
    }]}]}
    return pr.parse_espn_scoreboard_finished_24h(
        payload, league_slug="eng.league_cup", league_fa="جام", league_en="CUP",
        now_utc=datetime(2026, 12, 29, 22, 0, tzinfo=timezone.utc),
    )[0]


def _summary_payload(home_so=_MISSING, away_so=_MISSING, status: str | None = "STATUS_FINAL_PEN") -> dict:
    comp: dict = {"competitors": _sides(home_so, away_so)}
    if status is not None:
        comp["status"] = {"type": {"completed": True, "name": status}}
    rosters = [
        {"homeAway": w, "roster": [{"starter": True, "athlete": {"displayName": f"{w} {i}"}} for i in range(11)]}
        for w in ("home", "away")
    ]
    return {"header": {"competitions": [comp]}, "rosters": rosters}


def _summary(*args, **kwargs) -> dict:
    parsed = pr.parse_espn_match_summary(
        _summary_payload(*args, **kwargs), league_slug="eng.league_cup",
        league_fa="جام", league_en="CUP", event_id="1",
    )
    assert parsed is not None
    return parsed


def _pair(item: dict) -> tuple:
    return item["home"].get("shootout"), item["away"].get("shootout")


@pytest.mark.parametrize("build", [_scoreboard, _summary])
@pytest.mark.parametrize("raw", [(4, 3), (4.0, 3.0), ("4", "3")])
def test_shootout_scores_are_read(build, raw: tuple) -> None:
    assert _pair(build(*raw)) == (4, 3)


@pytest.mark.parametrize("build", [_scoreboard, _summary])
@pytest.mark.parametrize("raw", [(_MISSING, _MISSING), (4, _MISSING), (None, 3), ("x", 3), (True, 3), (0, 0)])
def test_junk_shootout_is_not_invented(build, raw: tuple) -> None:
    assert _pair(build(*raw)) == (None, None)


@pytest.mark.parametrize("build", [_scoreboard, _summary])
def test_shootout_ignored_without_penalty_status(build) -> None:
    assert _pair(build(4, 3, status="STATUS_FULL_TIME")) == (None, None)


@pytest.mark.parametrize(("summary_status", "expected"), [(None, (4, 3)), ("STATUS_FINAL_PEN", (4, 3)),
                                                          ("STATUS_FULL_TIME", (None, None))])
def test_hydrate_keeps_scoreboard_shootout(monkeypatch: pytest.MonkeyPatch, summary_status, expected) -> None:
    monkeypatch.setattr(pr, "_http_get_json", lambda *a, **k: _summary_payload(status=summary_status))
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda *a, **k: None)
    assert _pair(pr.hydrate_players_rating_match(_scoreboard(4, 3))) == expected


@pytest.mark.parametrize("header_mode", ["full", "compact"])
def test_card_shows_shootout_line_only_for_penalty_match(header_mode: str) -> None:
    def html(item: dict) -> str:
        return render_players_rating_html(item, header_mode=header_mode)

    shown = html(_summary(4, 3))
    assert 'data-shootout="4-3"' in shown
    assert "پنالتی" in shown
    assert 'data-shootout="' not in html(_summary())


def test_caption_shows_shootout_only_when_known() -> None:
    assert "پنالتی: ۴ — ۳" in build_players_rating_caption(_summary(4, 3))
    assert "پنالتی:" not in build_players_rating_caption(_summary())
