"""D195: رادار مناظرهٔ زنده؛ `null ≠ 0` و بدون عدد ساختگی."""
from __future__ import annotations

import copy
import json
import re

from src.xgpedia.providers.debate_free import build_fpl_live_debates
from src.xgpedia.render.card_kit.debate_card import render_debate_html

_BOOT = {
    "events": [{"id": 12, "is_current": True}],
    "teams": [{"id": i, "name": n, "short_name": s} for i, n, s in (
        (1, "Arsenal", "ARS"), (2, "Liverpool", "LIV"), (3, "Man City", "MCI"))],
    "elements": [
        {"id": 10, "team": 3, "first_name": "Erling", "second_name": "Haaland", "goals_scored": 12, "assists": 1,
         "expected_goals": "9.4", "expected_assists": "1.2", "threat": "610", "creativity": "120",
         "influence": "490", "bps": 340, "minutes": 990},
        {"id": 20, "team": 2, "first_name": "Mohamed", "second_name": "Salah", "goals_scored": 6, "assists": 6,
         "expected_goals": "7.8", "expected_assists": "4.9", "threat": "520", "creativity": "410",
         "influence": "470", "bps": 330, "minutes": 980},
        {"id": 30, "team": 1, "first_name": "Bukayo", "second_name": "Saka", "goals_scored": 5, "assists": 7,
         "expected_goals": "4.6", "expected_assists": "5.4", "threat": "400", "creativity": "460",
         "influence": "420", "bps": 310, "minutes": 940},
    ],
}
_FX = [
    {"finished": True, "team_h": 1, "team_a": 2, "team_h_score": 2, "team_a_score": 1},
    {"finished": True, "team_h": 2, "team_a": 3, "team_h_score": 2, "team_a_score": 0},
    {"finished": True, "team_h": 1, "team_a": 3, "team_h_score": 1, "team_a_score": 1},
]


def _build(drop: tuple[str, ...] = (), boot: dict | None = None) -> dict[str, dict]:
    b = copy.deepcopy(boot or _BOOT)
    for e in b["elements"]:
        for k in drop:
            e.pop(k, None)
    return {d["id"].split("_")[2]: d for d in build_fpl_live_debates(boot=b, fixtures=_FX)}


def _text(d: dict) -> str:
    keys = ("hotTake", "verdict", "sideA", "sideB", "metrics")
    return json.dumps({k: d[k] for k in keys}, ensure_ascii=False)


def test_scale_has_no_floor_and_metrics_show_real_values():
    gb = _build()["goldenboot"]
    assert (gb["radarA"][0], gb["radarB"][0]) == (100, 50)
    m = gb["metrics"][0]
    assert (m["aText"], m["bText"]) == ("12", "6")
    html = render_debate_html(gb, slide="slide5")
    assert re.search(r">۱۲</span>.{0,200}>۶</span>", html, re.S)


def test_no_invented_vote_or_heat():
    for d in _build().values():
        assert d["voteA"] is None and d["heat"] is None


def test_missing_stats_are_not_zero():
    ds = _build(drop=("expected_goals", "threat", "bps", "influence"))
    gb = ds["goldenboot"]
    for i in (1, 2, 4):
        assert gb["radarA"][i] is None and gb["radarB"][i] is None
    assert not any("xG" in m["label"] or "Threat" in m["label"] for m in gb["metrics"])
    for d in ds.values():
        t = _text(d)
        assert "0.00" not in t and "None" not in t and "امید گل تجمعی" not in t and "BPS" not in t


def test_playmaker_needs_real_xa():
    assert "playmaker" not in _build(drop=("expected_assists",))


def test_unknown_gameweek_is_not_week_one():
    boot = {**_BOOT, "events": []}
    for d in _build(boot=boot).values():
        assert "هفته 1" not in json.dumps(d, ensure_ascii=False) and "W1 " not in d["tag"]


def test_renderer_does_not_pad_radar_with_80():
    item = {"title": "x", "sideA": {"name": "a"}, "sideB": {"name": "b"},
            "radarLabels": ["p", "q", "r", "s"], "radarA": [10, 20, 30, None], "radarB": [40, 50, 60, None]}
    html = render_debate_html(item, slide="slide2")
    svg = re.search(r'viewBox="0 0 900 445".*?</svg>', html, re.S)
    assert svg, "slide2 must hold the radar"
    assert "۸۰" not in svg.group(0) and "—" in svg.group(0)
