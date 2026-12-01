"""تست‌های رگرسیون برای تکمیل ۲۶/۲۶ زنده در Smoke Test (`v0.95.5`)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from unittest.mock import patch

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.providers import form_power_free as fpf


def test_form_power_uses_real_fetch_live_standings() -> None:
    fake_standings = [
        {
            "id": "live_pl",
            "code": "PL",
            "name": "لیگ برتر انگلیس",
            "leagueEn": "PREMIER LEAGUE",
            "season": "26/27",
            "is_preset": False,
            "teams": [
                {"name": "آرسنال", "name_en": "Arsenal", "code": "ARS", "rank": 1, "mp": 12, "pts": 30, "gd": 18, "form": ["W", "W", "D", "W", "W"]},
                {"name": "لیورپول", "name_en": "Liverpool", "code": "LIV", "rank": 2, "mp": 12, "pts": 28, "gd": 15, "form": ["W", "D", "W", "W", "L"]},
                {"name": "چلسی", "name_en": "Chelsea", "code": "CHE", "rank": 3, "mp": 12, "pts": 24, "gd": 10, "form": ["W", "W", "W", "W", "W"]},
                {"name": "منچستر سیتی", "name_en": "Manchester City", "code": "MCI", "rank": 4, "mp": 12, "pts": 23, "gd": 9, "form": ["L", "D", "W", "L", "D"]},
            ],
        }
    ]
    with patch("src.xgpedia.providers.standings_free.fetch_live_standings", return_value=fake_standings):
        items = fpf.fetch_live_form_power_items()
    assert len(items) == 1
    assert items[0]["is_preset"] is False
    assert items[0]["league_code"] == "PL"
    assert items[0]["teams"][0]["code"] == "CHE"


def test_post_match_routine_widens_lookback_window(tmp_path: Path) -> None:
    @dataclass
    class _Fin:
        fixture_id: str

    @dataclass
    class _Res:
        ok: bool = True
        post_id: int = 55

    db = tmp_path / "pm_widen.sqlite"
    rm.seed_default_routines(db_path=db)

    seen_hours: list[float] = []

    def _fake_finished(*, hours: float = 24.0):
        seen_hours.append(hours)
        if hours >= 168.0:
            return [_Fin(fixture_id="fdo:888999")]
        return []

    called_fid: list[str] = []
    called_pt: list[str] = []

    async def _fake_gen(fid: str, **kw):
        called_fid.append(fid)
        called_pt.append(str(kw.get("post_type") or ""))
        return _Res()

    with patch("src.xgpedia.today_workflow.list_recent_finished_fixtures", side_effect=_fake_finished), patch(
        "src.xgpedia.today_workflow.generate_match_post_async", side_effect=_fake_gen
    ):
        _, res = asyncio.run(
            rr.generate_routine_post_async("d_post_match_recap", target_ref="smoke_test", db_path=db)
        )

    assert res.ok is True
    assert seen_hours == [24.0, 168.0]
    assert called_fid == ["fdo:888999"]
    assert called_pt == ["post_match"]
