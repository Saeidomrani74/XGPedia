"""D196: نمرهٔ مشتق‌شده (ESPN/FPL) باید «برآورد XGPedia» برچسب بخورد؛ نمرهٔ Opta یا دستی نه."""

from __future__ import annotations

from src.xgpedia.providers import fpl_free, opta_hub
from src.xgpedia.providers import players_rating_free as pr
from src.xgpedia.render.card_kit.players_rating_card import (
    build_players_rating_caption,
    render_players_rating_html,
)
from tests.test_phase7_test04_players_rating_free import fpl_boot, fpl_live, match, summary

LABEL = "برآورد XGPedia"


def _players(item):
    return [p for s in ("home", "away") for p in item[s]["xi"] + item[s]["subs"]]


def test_espn_ratings_are_labelled_on_card_and_caption() -> None:
    item = match()
    assert all(p["rating_estimated"] for p in _players(item))
    assert f"نمرات: {LABEL}" in render_players_rating_html(item)
    assert LABEL in build_players_rating_caption(item)


def test_opta_merge_clears_the_flag(monkeypatch) -> None:
    name = match()["home"]["xi"][0]["name"]
    monkeypatch.setattr(pr, "_http_get_json", lambda url, **kw: summary())
    monkeypatch.setattr(opta_hub, "lookup_db_match_opta", lambda h, a: {"top_players": [{"name": name, "rating": 9.9}]})
    out = pr.hydrate_players_rating_match({"needs_summary_fetch": True, "espn_slug": "eng.1", "espn_event_id": "5"})
    assert out["home"]["xi"][0]["rating_estimated"] is False
    assert f"بخشی از نمرات: {LABEL}" in render_players_rating_html(out)
    assert LABEL not in build_players_rating_caption(out)  # ستاره زمین نمرهٔ Opta دارد


def test_fpl_ratings_are_marked_estimated(monkeypatch) -> None:
    monkeypatch.setattr(fpl_free, "fetch_fpl_bootstrap", lambda **kw: fpl_boot())
    monkeypatch.setattr(fpl_free, "fetch_fpl_live_event", lambda gw, **kw: fpl_live())
    out = pr.hydrate_players_rating_match(
        {"provider": "fpl", "needs_summary_fetch": True, "fpl_event": 8, "fpl_team_h": 1, "fpl_team_a": 2,
         "fpl_fixture_id": 50, "home": {"xi": []}, "away": {"xi": []}}
    )
    assert all(p["rating_estimated"] for p in out["home"]["xi"] + out["home"]["subs"])
    assert f"نمرات: {LABEL}" in render_players_rating_html(out)


def test_presets_are_not_labelled() -> None:
    item = pr.load_players_rating_presets()[0]
    assert LABEL not in render_players_rating_html(item) + build_players_rating_caption(item)
