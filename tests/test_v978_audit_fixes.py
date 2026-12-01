"""تست‌های رگرسیون پچ `v0.97.8` (تطابق کلیدهای PGPL، رنگ واقعی باشگاه در پوستر زنده، ایمنی عددی و وضعیت EVENT:*، و غیرمسدودسازی async)."""
from __future__ import annotations

import asyncio
from pathlib import Path
from unittest.mock import patch

import httpx

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import endpoint_telemetry_hook as eth
from src.xgpedia.core import event_triggers as et
from src.xgpedia.providers import iran_pgpl
from src.xgpedia.providers.special_poster_live import build_live_special_poster_item
from src.xgpedia.providers import standings_free as sf


def test_pgpl_espn_parser_to_standings_card_end_to_end() -> None:
    """تضمین تطابق ۱۰۰٪ کلیدهای خروجی `iran_pgpl.parse_pgpl_espn_standings` با `build_pgpl_standings_card`."""
    raw_espn = {
        "children": [
            {
                "standings": {
                    "entries": [
                        {
                            "team": {"displayName": "Persepolis", "abbreviation": "PRS"},
                            "stats": [
                                {"name": "rank", "value": 1},
                                {"name": "gamesPlayed", "value": 12},
                                {"name": "wins", "value": 8},
                                {"name": "ties", "value": 3},
                                {"name": "losses", "value": 1},
                                {"name": "pointsFor", "value": 21},
                                {"name": "pointsAgainst", "value": 8},
                                {"name": "pointDifferential", "value": 13},
                                {"name": "points", "value": 27},
                            ],
                        },
                        {
                            "team": {"displayName": "Esteghlal", "abbreviation": "EST"},
                            "stats": [
                                {"name": "rank", "value": 2},
                                {"name": "gamesPlayed", "value": 12},
                                {"name": "wins", "value": 7},
                                {"name": "ties", "value": 4},
                                {"name": "losses", "value": 1},
                                {"name": "pointsFor", "value": 18},
                                {"name": "pointsAgainst", "value": 9},
                                {"name": "pointDifferential", "value": 9},
                                {"name": "points", "value": 25},
                            ],
                        },
                    ]
                }
            }
        ]
    }
    rows = iran_pgpl.parse_pgpl_espn_standings(raw_espn)
    card = sf.build_pgpl_standings_card({"competition": "لیگ برتر خلیج فارس", "season": "26/27", "rows": rows})
    assert card is not None
    assert card["teams"][0]["name"] == "پرسپولیس"
    assert card["teams"][0]["nameEn"] == "Persepolis"
    assert card["teams"][0]["abbr"] != "IRN"
    assert card["teams"][1]["name"] == "استقلال"


def test_special_poster_live_uses_real_club_primary_color() -> None:
    match = {
        "fixture_id": "fdo:pl_1",
        "competition": "PL",
        "home_team": "Arsenal",
        "away_team": "Chelsea",
        "kickoff_tehran": "20:00",
    }
    item = build_live_special_poster_item(match, mode="matchday")
    assert item["home"]["color"].upper() == "#EF0107"
    assert item["away"]["color"].upper() != "#38BDF8"


def test_event_triggers_safe_numeric_parsing_and_unknown_status_guard() -> None:
    # رشته‌های غیرعددی و درصدی نباید باعث کرش ValueError شوند
    news = [
        {"id": "n1", "title": "تمرین روزانه", "priority": "high"},
        {"id": "n2", "title": "خبر مهم", "priority": "9"},
    ]
    assert len(et.detect_breaking_news_events(news)) == 1

    inj = [
        {"id": "i1", "player": "Player A", "chance_of_playing": "unknown"},
        {"id": "i2", "player": "Player B", "chance_of_playing": "25%"},
    ]
    assert len(et.detect_major_injury_events(inj)) == 1

    tr = [
        {"id": "t1", "player": "Player C", "probability": "High"},
        {"id": "t2", "player": "Player D", "probability": "95%"},
    ]
    assert len(et.detect_transfer_confirmed_events(tr)) == 1

    # وضعیت ناشناخته (مثلاً دقیقه ۷۵ بازی زنده) نباید پوستر برد پرگل پس‌ازبازی بسازد
    matches = [
        {"fixture_id": "m_live", "home_team": "Arsenal", "away_team": "Leeds", "home_score": 4, "away_score": 0, "status": "75'"},
        {"fixture_id": "m_ft", "home_team": "Arsenal", "away_team": "Leeds", "home_score": 5, "away_score": 0, "status": "FT"},
    ]
    res = et.detect_big_win_or_record_events(matches)
    assert [m["fixture_id"] for m in res] == ["m_ft"]


def test_endpoint_telemetry_hook_async_httpx_non_blocking(tmp_path: Path) -> None:
    db = tmp_path / "async_hook.sqlite"

    async def _fake_async_send(self, request, *args, **kwargs):
        return httpx.Response(200, request=request)

    eth.uninstall_endpoint_telemetry_hook()
    try:
        with patch.object(httpx.AsyncClient, "send", _fake_async_send):
            eth.install_endpoint_telemetry_hook(db_path=db)

            async def _go():
                async with httpx.AsyncClient() as cli:
                    r = await cli.get("https://api.football-data.org/v4/competitions/PL/standings")
                    assert r.status_code == 200

            asyncio.run(_go())
    finally:
        eth.uninstall_endpoint_telemetry_hook()

    rows = ct.load_telemetry_rows(db_path=db)
    assert any(r["name"] == "api.football-data.org/v4/competitions/PL/standings" and r["live_ok_count"] == 1 for r in rows)


def test_telegram_bot_event_record_content_used_uses_to_thread() -> None:
    tb_src = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "await asyncio.to_thread(record_content_used," in tb_src
