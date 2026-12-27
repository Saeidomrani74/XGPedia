"""تست‌های رگرسیون `v0.97.3` (پوستر ویژهٔ زنده Tier-1 + پخش صداوسیما، لیگ برتر ایران در /standings و پاس‌دادن tone/leagues)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3
from unittest.mock import AsyncMock, patch

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.providers.irib_conductor import ConductorProgram
from src.xgpedia.providers.special_poster_live import build_live_special_poster_item
from src.xgpedia.providers import standings_free as sf
from src.xgpedia.render.card_kit.special_poster_card import render_special_poster_html
from src.xgpedia.render.card_kit.standings_card import render_standings_html


def test_live_special_poster_from_tier1_match_with_irib_broadcast() -> None:
    match = {
        "fixture_id": "fdo:cl_999",
        "competition": "CL",
        "home_team": "Real Madrid",
        "away_team": "Bayern Munich",
        "kickoff_tehran": "22:30",
    }
    progs = [
        ConductorProgram(
            channel_key="tv3",
            channel_label="شبکه سه",
            start_time="22:30",
            title="پخش زنده فوتبال رئال مادرید و بایرن مونیخ",
            is_live=True,
        )
    ]
    item = build_live_special_poster_item(match, mode="matchday", irib_programs=progs)
    assert item["is_sample"] is False
    assert "شبکه سه" in item["broadcast"]
    assert "22:30" in item["broadcast"]
    html = render_special_poster_html(item, mode=item["mode"], fmt="4:5")
    assert "رئال مادرید" in html and "بایرن مونیخ" in html


def test_pgpl_standings_registered_and_builds_valid_card() -> None:
    assert any(s.get("fd_code") == "PGPL" and s.get("espn_slug") == "irn.1" for s in sf.STANDINGS_LEAGUE_SPECS)

    cfg = json.loads(Path("config/automation_routines.json").read_text(encoding="utf-8"))
    routines = cfg.get("routines", cfg) if isinstance(cfg, dict) else cfg
    w_st = next(r for r in routines if r["id"] == "w_standings_update")
    assert "PGPL" in w_st["leagues"]

    pgpl_payload = {
        "competition": "لیگ برتر خلیج فارس",
        "season": "26/27",
        "rows": [
            {"rank": 1, "team_fa": "پرسپولیس", "team_en": "Persepolis", "code": "PRS", "played": 12, "won": 8, "drawn": 3, "lost": 1, "gf": 21, "ga": 8, "gd": 13, "points": 27},
            {"rank": 2, "team_fa": "استقلال", "team_en": "Esteghlal", "code": "EST", "played": 12, "won": 7, "drawn": 4, "lost": 1, "gf": 18, "ga": 9, "gd": 9, "points": 25},
        ],
    }
    card = sf.build_pgpl_standings_card(pgpl_payload)
    assert card is not None
    assert card["fd_code"] == "PGPL"
    assert card["subbrand"] == "iran"
    assert card["is_opta_xg"] is False
    assert card["teams"][0]["xgf"] is None  # null != 0
    assert "غیراپتا" in card["source"]
    html = render_standings_html(card, fmt="4:5")
    assert "پرسپولیس" in html and "استقلال" in html


def test_routine_forwards_tone_and_filters_leagues(tmp_path: Path) -> None:
    # ۱) فیلتر لیگ‌ها با نگاشت alias (UCL -> CL، PGPL -> PGPL)
    items = [
        {"id": "live_epl", "fd_code": "PL", "name": "لیگ برتر انگلیس"},
        {"id": "live_ucl", "fd_code": "CL", "name": "لیگ قهرمانان اروپا"},
        {"id": "live_pgpl", "fd_code": "PGPL", "name": "لیگ برتر خلیج فارس"},
    ]
    picked_pgpl, _ = rr._pick_best_item(items, card_type="standings", leagues=["PGPL"], db_path=tmp_path / "l1.sqlite")
    assert picked_pgpl is not None and picked_pgpl["fd_code"] == "PGPL"

    picked_ucl, _ = rr._pick_best_item(items, card_type="standings", leagues=["UCL"], db_path=tmp_path / "l2.sqlite")
    assert picked_ucl is not None and picked_ucl["fd_code"] == "CL"

    # ۲) پاس‌دادن خودکار tone به generate_match_post_async
    db = tmp_path / "tone.sqlite"
    rm.seed_default_routines(db_path=db)
    rm.update_routine("d_pre_match_card", {"tone": "fan_light"}, db_path=db)

    class _FakeRes:
        ok = True
        post_id = 321

    mock_gen = AsyncMock(return_value=_FakeRes())
    with patch("src.xgpedia.today_workflow.generate_match_post_async", mock_gen):
        asyncio.run(
            rr.generate_routine_post_async(
                "d_pre_match_card",
                target_ref="fdo:12345",
                target_label="آرسنال - چلسی",
                db_path=db,
            )
        )
    assert mock_gen.await_count == 1
    assert mock_gen.await_args.kwargs.get("tone") == "fan_light"

    # ۳) ساخت زنده پوستر ویژه از جدول fixtures در d_matchday_poster
    conn = sqlite3.connect(str(db))
    conn.execute(
        "CREATE TABLE IF NOT EXISTS fixtures (fixture_id TEXT PRIMARY KEY, competition TEXT, kickoff_utc TEXT, home_team TEXT, away_team TEXT, status TEXT)"
    )
    # ساعت ثابت (ظهر تهران): «اکنون + ۲ ساعت» بین ۲۲ تا ۲۴ به روز بعد می‌افتاد
    noon = datetime(2026, 5, 10, 12, 0, tzinfo=rr.now_tehran().tzinfo)
    ko_utc = (noon + timedelta(hours=2)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    conn.execute(
        "INSERT OR REPLACE INTO fixtures VALUES (?, ?, ?, ?, ?, ?)",
        ("fdo:derby1", "PL", ko_utc, "Arsenal", "Tottenham Hotspur", "scheduled"),
    )
    conn.commit()
    conn.close()

    mock_sp = AsyncMock(return_value=_FakeRes())
    with patch("src.xgpedia.today_workflow.generate_special_poster_post_async", mock_sp), patch.object(
        rr, "now_tehran", return_value=noon
    ):
        asyncio.run(
            rr.generate_routine_post_async(
                "d_matchday_poster",
                target_ref="smoke_test",
                target_label="پوستر زنده",
                db_path=db,
            )
        )
    assert mock_sp.await_count == 1
    sp_item = mock_sp.await_args.args[0]
    assert sp_item["is_sample"] is False
    assert sp_item["home"]["name"] == "Arsenal"
