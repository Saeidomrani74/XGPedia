"""D214 — خلاصهٔ هفته: رتبه‌بندی G − xG فقط وقتی xG همهٔ تیم‌ها کامل است."""
from __future__ import annotations

from src.xgpedia.providers.matchweek_wrapup_free import build_fpl_matchweek_wrapup


def _build(xg_by_team: dict[int, list[str | None]]) -> dict:
    boot = {
        "teams": [{"id": i, "name": f"Team{i}", "short_name": f"T{i:02d}"} for i in range(1, 5)],
        "elements": [
            {"team": t, **({} if x is None else {"expected_goals": x})}
            for t, values in xg_by_team.items()
            for x in values
        ],
    }
    fixtures = [
        {"finished": True, "team_h": h, "team_a": a, "team_h_score": 1, "team_a_score": 0}
        for h, a in ((1, 2), (3, 4))
    ]
    item = build_fpl_matchweek_wrapup(boot, fixtures, gw_live={})
    assert item is not None
    return item


def _assert_no_ranking(item: dict) -> None:
    assert "unluckiest" not in item["awards"]
    assert item["overperformers"] == [] and item["underperformers"] == []
    assert "بدشانس" not in item["editorialVerdict"]


FULL = {1: ["0.5"], 2: ["2.5"], 3: ["1.5"], 4: ["0.4"]}


def test_team_without_xg_blocks_ranking() -> None:
    _assert_no_ranking(_build({**FULL, 4: [None]}))


def test_team_with_partial_player_xg_blocks_ranking() -> None:
    _assert_no_ranking(_build({**FULL, 4: ["0.4", None]}))


def test_full_xg_keeps_ranking() -> None:
    item = _build(FULL)
    assert item["awards"]["unluckiest"]["code"] == item["underperformers"][0]["code"]
    assert "بدشانس" in item["editorialVerdict"]
