"""تست‌های رگرسیون پیشنهاد ۸ (v0.99.23): تقویت پوشش لیگ اروپا و باشگاه‌های غیر ۵ لیگ برتر (UEFA Coverage Hardening)."""
from __future__ import annotations

import sqlite3
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch


def test_v9923_non_big5_uefa_team_matching_aliases_and_diacritics() -> None:
    """تطبیق نام باشگاه‌های غیر ۵ لیگ برتر بین ESPN و FotMob باید هم‌ارزها و اعراب اروپایی را دقیق بشناسد."""
    from src.xgpedia.providers.xg_engine_common import _teams_match

    pairs = [
        ("Sparta Prague", "AC Sparta Praha"),
        ("AZ Alkmaar", "AZ"),
        ("AC Omonia", "Omonia Nicosia"),
        ("NEC Nijmegen", "NEC"),
        ("OFI Crete", "OFI"),
        ("Stade Rennais", "Rennes"),
        ("SCU Torreense", "Torreense"),
        ("Lillestrom SK", "Lillestrøm"),
        ("SK Sturm Graz", "Sturm Graz"),
        ("Jagiellonia Bialystok", "Jagiellonia"),
        ("Fenerbahçe", "Fenerbahce"),
        ("Red Star Belgrade", "FK Crvena Zvezda"),
    ]
    for a, b in pairs:
        assert _teams_match(a, b), f"Expected _teams_match({a!r}, {b!r}) == True"

    assert not _teams_match("Sparta Prague", "Slavia Prague")
    assert not _teams_match("AZ Alkmaar", "NEC Nijmegen")


def test_v9923_fetch_espn_uefa_match_xg_real_only_and_null_safe() -> None:
    """fetch_espn_uefa_match_xg فقط باید xG واقعی ESPN /summary را برگرداند و در نبود آن None (null ≠ 0)."""
    from src.xgpedia.providers import xg_engine

    sb_payload = {
        "events": [
            {
                "id": "999001",
                "competitions": [
                    {
                        "competitors": [
                            {"homeAway": "home", "team": {"id": "1", "displayName": "AC Sparta Praha"}},
                            {"homeAway": "away", "team": {"id": "2", "displayName": "AZ Alkmaar"}},
                        ]
                    }
                ],
            }
        ]
    }
    summ_with_xg = {
        "header": {
            "competitions": [
                {
                    "date": "2026-11-27T20:00Z",
                    "competitors": [
                        {"homeAway": "home", "score": "2", "team": {"id": "1", "displayName": "AC Sparta Praha"}},
                        {"homeAway": "away", "score": "1", "team": {"id": "2", "displayName": "AZ Alkmaar"}},
                    ],
                }
            ]
        },
        "boxscore": {
            "teams": [
                {"team": {"id": "1", "displayName": "AC Sparta Praha"}, "statistics": [{"name": "expectedGoals", "displayValue": "1.92"}]},
                {"team": {"id": "2", "displayName": "AZ Alkmaar"}, "statistics": [{"name": "expectedGoals", "displayValue": "0.74"}]},
            ]
        },
    }

    def fake_get_json(url: str, timeout: float = 8.0):
        if "scoreboard" in url:
            return 200, sb_payload
        return 200, summ_with_xg

    with patch.object(xg_engine, "_http_get_json", side_effect=fake_get_json):
        res = xg_engine.fetch_espn_uefa_match_xg(
            "Sparta Prague", "AZ", "2026-11-27", competition="UEFA Europa League"
        )
        assert res is not None
        assert res["provider"] == "espn-summary"
        assert res["home_xg"] == 1.92
        assert res["away_xg"] == 0.74

    # نبود expectedGoals در ESPN باید دقیقاً None برگرداند (هرگز عدد ساختگی نسازد)
    summ_no_xg = {
        "header": summ_with_xg["header"],
        "boxscore": {
            "teams": [
                {"team": {"id": "1", "displayName": "AC Sparta Praha"}, "statistics": [{"name": "totalShots", "displayValue": "14"}]},
                {"team": {"id": "2", "displayName": "AZ Alkmaar"}, "statistics": [{"name": "totalShots", "displayValue": "9"}]},
            ]
        },
    }
    with patch.object(
        xg_engine,
        "_http_get_json",
        side_effect=lambda u, timeout=8.0: (200, sb_payload if "scoreboard" in u else summ_no_xg),
    ):
        assert xg_engine.fetch_espn_uefa_match_xg("Sparta Prague", "AZ", "2026-11-27", competition="UEFA Europa League") is None


def test_v9923_backfill_missing_uefa_xg_filters_uefa_and_reports() -> None:
    """backfill_missing_uefa_xg باید فقط بازی‌های یوفای بدون xG را هدف بگیرد و گزارش دقیق فارسی بدهد."""
    from src.xgpedia.core.data_quality_guard import format_data_quality_alert_fa
    from src.xgpedia.core.uefa_coverage import backfill_missing_uefa_xg, format_uefa_xg_backfill_report_fa

    now = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)
    old_ko = (now - timedelta(hours=10)).isoformat()

    with tempfile.TemporaryDirectory() as td:
        dbp = Path(td) / "uefa.sqlite"
        conn = sqlite3.connect(str(dbp))
        conn.execute(
            """
            CREATE TABLE fixtures (
                fixture_id TEXT PRIMARY KEY,
                competition TEXT,
                kickoff_utc TEXT,
                home_team TEXT,
                away_team TEXT,
                status TEXT
            )
            """
        )
        conn.execute(
            "CREATE TABLE fixture_statistics (fixture_id TEXT, team TEXT, metric TEXT, value REAL, provider TEXT)"
        )
        conn.execute("INSERT INTO fixtures VALUES ('uel_1', 'UEFA Europa League', ?, 'Sparta Prague', 'AZ Alkmaar', 'finished')", (old_ko,))
        conn.execute("INSERT INTO fixtures VALUES ('epl_1', 'Premier League', ?, 'Arsenal', 'Chelsea', 'finished')", (old_ko,))
        conn.commit()
        conn.close()

        called: list[str] = []

        def fake_enrich(fid: str, allow_playwright: bool = False):
            called.append(fid)
            return {"fixture_id": fid, "xg_ok": True}

        prog_lines: list[str] = []
        rep = backfill_missing_uefa_xg(now_utc=now, db_path=dbp, enrich_fn=fake_enrich, progress_cb=prog_lines.append)
        assert len(prog_lines) == 1 and "[1/1] ✅" in prog_lines[0]
        assert called == ["uel_1"]
        assert rep["checked"] == 1
        assert rep["enriched_count"] == 1
        assert rep["still_missing_count"] == 0
        txt = format_uefa_xg_backfill_report_fa(rep)
        assert "تکمیل‌شده: 1" in txt

        alert = format_data_quality_alert_fa([
            {"competition": "UEFA Europa League", "home_team": "Lyon", "away_team": "OFI Crete", "score": "—", "hours_since_ft": 5.0}
        ])
        assert "sync-uefa-xg" in alert
