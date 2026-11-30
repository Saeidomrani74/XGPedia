"""تست‌های آفلاین موتور اجرای زندهٔ روتین‌ها (`v0.95.0`)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.publishers import routine_bot_ui as ui

_TEHRAN = timezone(timedelta(hours=3, minutes=30))


def test_fixed_and_match_relative_evaluation_and_dedup(tmp_path: Path) -> None:
    db = tmp_path / "runner.sqlite"
    rm.seed_default_routines(db_path=db)

    # دوشنبه ساعت 10:05 تهران — d_otd_history (10:00) باید due باشد
    # و یک بازی ساعت 13:00 تهران — d_pre_match_card (T-180m -> 10:00) هم باید due باشد!
    now_dt = datetime(2026, 11, 30, 10, 5, 0, tzinfo=_TEHRAN)
    matches = [
        {
            "fixture_id": "fdo:999001",
            "home_team": "Arsenal",
            "away_team": "Chelsea",
            "kickoff_tehran": datetime(2026, 11, 30, 13, 0, 0, tzinfo=_TEHRAN).isoformat(),
        }
    ]

    due_before = rr.evaluate_due_routines(now_dt=now_dt, matches=matches, db_path=db)
    due_ids = {d["routine_id"] for d in due_before}
    assert "d_otd_history" in due_ids
    assert "d_pre_match_card" in due_ids

    # اجرای تیک اول -> باید اجرا و ثبت شود
    fired = rr.run_due_routine_tick(now_dt=now_dt, matches=matches, dry_run=True, db_path=db)
    assert len(fired) >= 2

    # اجرای تیک دوم در همان دقیقه -> نباید هیچ روتینی دوباره اجرا شود (یکتاسازی کامل)
    fired_again = rr.run_due_routine_tick(now_dt=now_dt, matches=matches, dry_run=True, db_path=db)
    assert fired_again == []


def test_engine_toggle_and_telegram_live_controls(tmp_path: Path) -> None:
    db = tmp_path / "runner_ui.sqlite"
    uid = 42001

    assert rr.is_engine_enabled(db_path=db) is True
    _, _, toast_off = ui.handle_routine_callback("rt:eng", uid, db_path=db)
    assert rr.is_engine_enabled(db_path=db) is False
    assert toast_off and "خاموش" in toast_off

    # وقتی موتور خاموش است، تیک نباید چیزی اجرا کند
    now_dt = datetime(2026, 11, 30, 10, 5, 0, tzinfo=_TEHRAN)
    assert rr.run_due_routine_tick(now_dt=now_dt, matches=[], dry_run=True, db_path=db) == []

    # روشن کردن دوباره و تست برنامه امروز + اجرای دستی یک روتین
    ui.handle_routine_callback("rt:eng", uid, db_path=db)
    assert rr.is_engine_enabled(db_path=db) is True

    t_today, rows_today, _ = ui.handle_routine_callback("rt:today", uid, db_path=db)
    assert "برنامه اجرای امروز" in t_today
    assert all(len(b["callback_data"].encode("utf-8")) <= 64 for row in rows_today for b in row)

    t_run, rows_run, toast_run = ui.handle_routine_callback("rt:run:d_otd_history", uid, db_path=db)
    assert "اجرای روتین خودکار" in t_run
    assert toast_run and "اجرا شد" in toast_run
    assert all(len(b["callback_data"].encode("utf-8")) <= 64 for row in rows_run for b in row)


def test_dataclass_match_object_supported(tmp_path: Path) -> None:
    from dataclasses import dataclass

    @dataclass
    class _FakeMatch:
        fixture_id: str
        home_fa: str
        away_fa: str
        kickoff_utc: str
        kickoff_tehran: str

    db = tmp_path / "runner_dc.sqlite"
    rm.seed_default_routines(db_path=db)
    now_dt = datetime(2026, 11, 30, 14, 5, 0, tzinfo=_TEHRAN)
    m = _FakeMatch(
        fixture_id="fdo:777",
        home_fa="آرسنال",
        away_fa="چلسی",
        kickoff_utc="2026-11-30T13:30:00Z",
        kickoff_tehran="17:00",
    )
    due = rr.evaluate_due_routines(now_dt=now_dt, matches=[m], db_path=db)
    assert any(d["routine_id"] == "d_pre_match_card" and d["target_label"] == "آرسنال - چلسی" for d in due)
