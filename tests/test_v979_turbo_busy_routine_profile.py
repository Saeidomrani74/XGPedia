"""تست‌های رگرسیون پچ `v0.97.9` (پروفایل فوق‌فشرده ۵۰روتینی `turbo_busy` و جابه‌جایی از ربات و CLI)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.publishers import routine_bot_ui as ui


def test_turbo_busy_catalog_covers_all_26_cards_4_tones_3_formats() -> None:
    cfg = json.loads((rm._TURBO_CONFIG_PATH).read_text(encoding="utf-8"))
    routines = cfg["routines"]
    assert len(routines) == 50
    ids = [r["id"] for r in routines]
    assert len(ids) == len(set(ids))
    assert len({r["card_type"] for r in routines}) == 26
    assert {r["tone"] for r in routines} == {"analytical", "fan_light", "x_thread", "reels_script"}
    assert {r["fmt"] for r in routines} == {"4:5", "9:16", "16:9"}
    assert all(r["auto_publish"] is False for r in routines)


def test_profile_switching_preserves_calendar_mode_and_engine(tmp_path: Path) -> None:
    db = tmp_path / "routines_prof.sqlite"
    assert rm.get_routine_profile(db_path=db) == "standard"
    assert len(rm.list_routines(db_path=db)) == 32

    rm.set_calendar_mode(week_pattern="league_plus_euro", month_mode="normal", db_path=db)
    rr.set_engine_enabled(True, db_path=db)

    res = rm.apply_routine_profile("turbo_busy", db_path=db)
    assert res["profile"] == "turbo_busy"
    assert res["count"] == 50
    assert rm.get_routine_profile(db_path=db) == "turbo_busy"
    assert len(rm.list_routines(db_path=db)) == 50
    assert rm.get_calendar_mode(db_path=db)["week_pattern"] == "league_plus_euro"
    assert rr.is_engine_enabled(db_path=db) is True

    # Reset stays on active profile
    assert rm.reset_routines(db_path=db) == 50

    # Switch back to standard
    res2 = rm.apply_routine_profile("standard", db_path=db)
    assert res2["count"] == 32
    assert rm.get_routine_profile(db_path=db) == "standard"
    assert len(rm.list_routines(db_path=db)) == 32


def test_bot_ui_profile_toggle_callback(tmp_path: Path) -> None:
    db = tmp_path / "ui_prof.sqlite"
    txt0, kb0 = ui.render_routines_home(db_path=db)
    assert "پروفایل فعال" in txt0
    assert any(btn["callback_data"] == "rt:prof" for row in kb0 for btn in row)

    txt1, kb1, toast1 = ui.handle_routine_callback("rt:prof", 1001, db_path=db)
    assert "فوق‌فشرده" in txt1
    assert toast1 and "50" in toast1
    assert rm.get_routine_profile(db_path=db) == "turbo_busy"

    txt2, kb2, toast2 = ui.handle_routine_callback("rt:prof", 1001, db_path=db)
    assert "استاندارد" in txt2
    assert toast2 and "32" in toast2
    assert rm.get_routine_profile(db_path=db) == "standard"


def test_turbo_busy_daily_plan_has_high_cadence_slots(tmp_path: Path) -> None:
    db = tmp_path / "plan_turbo.sqlite"
    rm.apply_routine_profile("turbo_busy", db_path=db)
    now_tehran = datetime(2026, 12, 1, 14, 0, tzinfo=timezone(timedelta(hours=3, minutes=30)))
    slots = rr.build_today_execution_plan(now_dt=now_tehran, matches=[], db_path=db)
    # Even on a non-matchday, turbo_busy fires 34+ distinct real fixed-clock slots
    assert len(slots) >= 34

def test_rt_today_truncates_safely_without_unclosed_html_tags(tmp_path: Path) -> None:
    db = tmp_path / "html_safe.sqlite"
    rm.apply_routine_profile("turbo_busy", db_path=db)
    txt, kb, _ = ui.handle_routine_callback("rt:today", 1001, db_path=db)
    assert len(txt) <= 3900
    for tag in ("b", "code", "i"):
        assert txt.count(f"<{tag}>") == txt.count(f"</{tag}>"), f"Unbalanced <{tag}> tag!"
