"""تست‌های پچ ۳ (`v0.96.0` — ضدتکرار content_used، قفل target_ref، Match Tier Filter و Auto Calendar-Mode Detector)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3

from src.xgpedia.core import match_tier as mt
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr

_TEHRAN = timezone(timedelta(hours=3, minutes=30))


def _seed_fixtures(db: Path, rows: list[tuple[str, str, str, str, str, str]]) -> None:
    conn = sqlite3.connect(str(db))
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fixtures (
            fixture_id TEXT PRIMARY KEY,
            competition TEXT,
            kickoff_utc TEXT,
            home_team TEXT,
            away_team TEXT,
            status TEXT
        )
        """
    )
    conn.executemany(
        "INSERT OR REPLACE INTO fixtures (fixture_id, competition, kickoff_utc, home_team, away_team, status) VALUES (?, ?, ?, ?, ?, ?)",
        rows,
    )
    conn.commit()
    conn.close()


def test_content_used_dedup_picks_next_fresh_item(tmp_path: Path) -> None:
    db = tmp_path / "dedup.sqlite"
    feed = {
        "items": [
            {"id": "q1", "quote": "نقل‌قول اول", "speaker": "آرتتا"},
            {"id": "q2", "quote": "نقل‌قول دوم", "speaker": "پپ"},
        ]
    }
    first, fp1 = rr._pick_best_item(feed, card_type="quote", db_path=db, skip_used=True)
    assert first is not None and first["id"] == "q1"

    rr.record_content_used(fp1, "quote", label_fa="نقل‌قول اول", db_path=db)
    assert rr.is_content_used(fp1, db_path=db) is True

    second, fp2 = rr._pick_best_item(feed, card_type="quote", db_path=db, skip_used=True)
    assert second is not None and second["id"] == "q2"
    assert fp2 != fp1


def test_match_bound_card_picks_exact_target_ref_fixture(tmp_path: Path) -> None:
    db = tmp_path / "target_ref.sqlite"
    _seed_fixtures(
        db,
        [
            ("fdo:100", "PL", "2026-12-01T15:00:00Z", "Arsenal", "Chelsea", "scheduled"),
            ("fdo:200", "PD", "2026-12-01T17:00:00Z", "Real Madrid", "Barcelona", "scheduled"),
        ],
    )
    items = [
        {"fixture_id": "fdo:100", "home": {"name_en": "Arsenal"}, "away": {"name_en": "Chelsea"}},
        {"fixture_id": "fdo:999", "home": {"name_en": "Real Madrid"}, "away": {"name_en": "Barcelona"}},
    ]
    # تطبیق روی تیم‌های canonical مسابقه هدف (fdo:200 = Real Madrid vs Barcelona)
    picked, _ = rr._pick_best_item(items, card_type="shotmap_xg", target_ref="fdo:200", db_path=db)
    assert picked is not None and picked["home"]["name_en"] == "Real Madrid"


def test_match_tier_filter_prioritizes_derby_and_ucl_on_busy_day() -> None:
    derby = {"fixture_id": "m1", "competition": "PL", "home_team": "Arsenal", "away_team": "Tottenham Hotspur", "kickoff_utc": "2026-12-05T17:30:00Z"}
    ucl = {"fixture_id": "m2", "competition": "CL", "home_team": "Bayern Munich", "away_team": "Inter Milan", "kickoff_utc": "2026-12-05T20:00:00Z"}
    mid_pl = {"fixture_id": "m3", "competition": "PL", "home_team": "Brentford", "away_team": "Fulham", "kickoff_utc": "2026-12-05T15:00:00Z"}
    minor = {"fixture_id": "m4", "competition": "FRIENDLY", "home_team": "Club A", "away_team": "Club B", "kickoff_utc": "2026-12-05T12:00:00Z"}

    assert mt.classify_match_tier(derby)[0] == 1
    assert mt.classify_match_tier(ucl)[0] == 1
    assert mt.classify_match_tier(mid_pl)[0] == 2
    assert mt.classify_match_tier(minor)[0] == 3

    selected = mt.select_matches_by_tier([minor, mid_pl, derby, ucl], max_matches=2)
    ids = [m["fixture_id"] for m in selected]
    assert set(ids) == {"m1", "m2"}
    assert "m4" not in ids


def test_auto_calendar_mode_detector_and_manual_override(tmp_path: Path) -> None:
    db = tmp_path / "cal_auto.sqlite"
    rm.seed_default_routines(db_path=db)
    now = datetime(2026, 12, 1, 10, 0, 0, tzinfo=_TEHRAN)

    # وجود بازی CL در ۷ روز آینده -> league_plus_euro + normal
    _seed_fixtures(
        db,
        [
            ("fdo:cl1", "CL", "2026-12-02T20:00:00Z", "Real Madrid", "Liverpool", "scheduled"),
            ("fdo:pl1", "PL", "2026-12-05T15:00:00Z", "Arsenal", "Chelsea", "scheduled"),
        ],
    )
    res1 = rm.apply_auto_calendar_mode(now_dt=now, db_path=db)
    assert res1["applied"] is True
    assert res1["current"]["week_pattern"] == "league_plus_euro"
    assert res1["current"]["month_mode"] == "normal"

    # فعال‌کردن override دستی ادمین -> detector نباید آن را بازنویسی کند
    rm.set_calendar_mode(week_pattern="standard_1m", month_mode="normal", db_path=db)
    rm.set_calendar_mode_manual_override(True, db_path=db)
    res2 = rm.apply_auto_calendar_mode(now_dt=now, db_path=db)
    assert res2["applied"] is False
    assert res2["skipped_manual_override"] is True
    assert rm.get_calendar_mode(db_path=db)["week_pattern"] == "standard_1m"
