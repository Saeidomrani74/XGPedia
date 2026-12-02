"""تست‌های رگرسیون پچ ۱ ممیزی Review5 (`v0.95.8` — زمان‌بند HT/FT، ضدطوفان خطا، گیت انتشار خودکار و ایمنی)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
import sqlite3
from unittest.mock import patch

from src.xgpedia.core import auto_publish_guard as apg
from src.xgpedia.core import metrics_learner as ml
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.publishers import routine_bot_ui as ui

_TEHRAN = timezone(timedelta(hours=3, minutes=30))


def _seed_fixtures_table(db: Path, rows: list[tuple[str, str, str, str, str, str]]) -> None:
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


def test_ht_and_midnight_ft_slots_fire_from_db(tmp_path: Path) -> None:
    db = tmp_path / "ht_ft.sqlite"
    rm.seed_default_routines(db_path=db)

    # بازی ۱: ۵۰ دقیقه پیش شروع شده -> اسلات HT (KO+48m) الان ۲ دقیقه است که سررسید شده
    now_ht = datetime(2026, 11, 30, 18, 50, 0, tzinfo=_TEHRAN)
    ko1_utc = (now_ht - timedelta(minutes=50)).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _seed_fixtures_table(db, [("fdo:ht1", "PL", ko1_utc, "Arsenal", "Chelsea", "in_play")])

    due_ht = rr.evaluate_due_routines(now_dt=now_ht, db_path=db)
    assert any(d["routine_id"] == "d_live_halftime" and d["target_ref"] == "fdo:ht1" for d in due_ht)

    # بازی ۲: دیشب ساعت ۲۳:۳۰ تهران شروع شده -> FT+15m می‌شود ۰۱:۳۵ بامداد امروز
    now_ft = datetime(2026, 12, 1, 1, 45, 0, tzinfo=_TEHRAN)
    ko2_utc = datetime(2026, 11, 30, 23, 30, 0, tzinfo=_TEHRAN).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _seed_fixtures_table(db, [("fdo:late1", "CL", ko2_utc, "Real Madrid", "Bayern Munich", "finished")])

    due_ft = rr.evaluate_due_routines(now_dt=now_ft, db_path=db)
    assert any(d["routine_id"] == "d_post_match_recap" and d["target_ref"] == "fdo:late1" for d in due_ft)


def test_post_match_defers_when_fixture_not_finished(tmp_path: Path) -> None:
    db = tmp_path / "defer.sqlite"
    rm.seed_default_routines(db_path=db)
    ko_utc = datetime(2026, 11, 30, 16, 0, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    _seed_fixtures_table(db, [("fdo:live99", "PL", ko_utc, "Arsenal", "Liverpool", "in_play")])

    rk = "2026-11-30:d_post_match_recap:fdo:live99"
    deferred = False
    try:
        asyncio.run(
            rr.generate_routine_post_async(
                "d_post_match_recap",
                target_ref="fdo:live99",
                target_label="آرسنال - لیورپول",
                run_key=rk,
                db_path=db,
            )
        )
    except rr.RoutineDeferred:
        deferred = True

    assert deferred is True
    # وقتی به تعویق می‌افتد نباید run_key مصرف شود
    assert rr.has_run_fired(rk, db_path=db) is False


def test_failure_records_fail_and_stops_retry_storm(tmp_path: Path) -> None:
    db = tmp_path / "fail_storm.sqlite"
    rm.seed_default_routines(db_path=db)
    now_dt = datetime(2026, 11, 30, 10, 5, 0, tzinfo=_TEHRAN)
    rk = "2026-11-30:d_otd_history:daily"

    async def _boom(*args, **kwargs):
        raise RuntimeError("upstream error api_key=SUPERSECRET999999")

    with patch("src.xgpedia.core.routine_runner._build_routine_post_inner", side_effect=_boom):
        raised = False
        try:
            asyncio.run(
                rr.generate_routine_post_async(
                    "d_otd_history",
                    target_ref="daily",
                    target_label="برنامه ثابت روز",
                    run_key=rk,
                    db_path=db,
                )
            )
        except RuntimeError:
            raised = True

    assert raised is True
    assert rr.has_run_fired(rk, db_path=db) is True
    runs = rr.list_today_runs("2026-11-30", db_path=db)
    assert runs[rk]["status"] == "fail"
    assert "SUPERSECRET999999" not in runs[rk]["summary_fa"]

    # در تیک بعدی نباید دوباره due شود و در پلان باید failed (❌) باشد نه done (✅)
    due_after = rr.evaluate_due_routines(now_dt=now_dt, matches=[], db_path=db)
    assert "d_otd_history" not in {d["routine_id"] for d in due_after}

    plan = rr.build_today_execution_plan(now_dt=now_dt, matches=[], db_path=db)
    otd_row = next(p for p in plan if p["routine_id"] == "d_otd_history")
    assert otd_row["state"] == "failed"
    plan_txt = rr.format_today_plan_text(now_dt=now_dt, matches=[], db_path=db)
    assert "❌" in plan_txt


def test_weekly_multiday_and_fail_closed_repeat_rule(tmp_path: Path) -> None:
    db = tmp_path / "wk_multi.sqlite"
    rm.seed_default_routines(db_path=db)
    rm.set_calendar_mode(week_pattern="league_plus_euro", month_mode="normal", db_path=db)

    # سه‌شنبه، چهارشنبه و پنج‌شنبه ساعت 16:05 تهران -> w_euro_midweek_pack باید اجرا شود
    for day in (1, 2, 3):  # 2026-12-01 Tue, 02 Wed, 03 Thu
        dt = datetime(2026, 12, day, 16, 5, 0, tzinfo=_TEHRAN)
        due = rr.evaluate_due_routines(now_dt=dt, matches=[], db_path=db)
        assert "w_euro_midweek_pack" in {d["routine_id"] for d in due}

    # جمعه نباید اجرا شود
    fri = datetime(2026, 12, 4, 16, 5, 0, tzinfo=_TEHRAN)
    assert "w_euro_midweek_pack" not in {d["routine_id"] for d in rr.evaluate_due_routines(now_dt=fri, matches=[], db_path=db)}

    # قانون تکرار ناشناخته باید fail-closed باشد (False)
    assert rr._repeat_matches_day("unknown_rule_xyz", fri, has_matches=True) is False


def test_auto_publish_guard_and_wilson_no_self_approval(tmp_path: Path) -> None:
    assert ml.wilson_lower_bound(0, 0) == 0.0
    assert ml.wilson_lower_bound(30, 30) < 0.90  # با ۳۰ نمونه ۱۰۰٪، Wilson 95% حدود 0.886 است
    assert ml.wilson_lower_bound(40, 40) >= 0.90  # با ۴۰ نمونه ۱۰۰٪، Wilson 95% حدود 0.912 است

    # شبیه‌سازی خلاصهٔ زیر حدنصاب (۹۹ پست یا کارت متنی)
    summary_low = {
        "total": 99,
        "approved": 99,
        "by_card": {
            "standings": {"total": 40, "approved": 40, "approval_rate": 1.0, "avg_edits": 0.0, "wilson_lb": 0.912},
            "news": {"total": 59, "approved": 59, "approval_rate": 1.0, "avg_edits": 0.0, "wilson_lb": 0.939},
        },
    }
    assert apg.evaluate_auto_publish_gate("standings", summary=summary_low)["allowed"] is False
    assert apg.evaluate_auto_publish_gate("news", summary=summary_low)["allowed"] is False

    # شبیه‌سازی عبور کامل از حدنصاب: standings مجاز است ولی news (متنی) همچنان قفل است
    summary_ok = {
        "total": 110,
        "approved": 110,
        "by_card": {
            "standings": {"total": 40, "approved": 40, "approval_rate": 1.0, "avg_edits": 0.05, "wilson_lb": 0.912},
            "news": {"total": 70, "approved": 70, "approval_rate": 1.0, "avg_edits": 0.0, "wilson_lb": 0.948},
        },
    }
    assert apg.evaluate_auto_publish_gate("standings", summary=summary_ok)["allowed"] is True
    assert apg.evaluate_auto_publish_gate("news", summary=summary_ok)["allowed"] is False

    # دکمهٔ rt:ap در رابط تلگرام هنگام قفل بودن گیت نباید auto_publish را روشن کند
    db = tmp_path / "ap_ui.sqlite"
    rm.seed_default_routines(db_path=db)
    with patch("src.xgpedia.core.auto_publish_guard.summarize_post_metrics", return_value=summary_low):
        txt, _, toast = ui.handle_routine_callback("rt:ap:w_standings_update", 42001, db_path=db)
        assert "قفل" in txt
        assert toast and "قفل" in toast
        assert rm.get_routine("w_standings_update", db_path=db)["auto_publish"] is False


def test_html_escaping_and_prune_old_routine_runs(tmp_path: Path) -> None:
    db = tmp_path / "esc_prune.sqlite"
    rm.seed_default_routines(db_path=db)
    created = rm.add_routine(
        {
            "id": "u_esc_test",
            "horizon": "daily",
            "title_fa": "بررسی xG < 1.5 & آرسنال > چلسی",
            "card_type": "news",
            "schedule_spec": "10:00",
            "fmt": "4:5",
            "tone": "analytical",
        },
        db_path=db,
    )
    out = rr.execute_routine_slot(
        created["id"],
        target_ref="manual",
        target_label="تست <برچسب> & نمونه",
        dry_run=True,
        record_run=False,
        db_path=db,
    )
    assert "&lt; 1.5 &amp;" in out["message_html"]
    assert "&lt;برچسب&gt;" in out["message_html"]
    assert rr.has_run_fired(out["run_key"], db_path=db) is False

    rr.record_routine_run("2020-01-01:d_otd_history:daily", "d_otd_history", "2020-01-01", db_path=db)
    today = rr.now_tehran().strftime("%Y-%m-%d")
    rr.record_routine_run(f"{today}:d_otd_history:daily", "d_otd_history", today, db_path=db)
    removed = rr.prune_old_routine_runs(keep_days=90, db_path=db)
    assert removed == 1
    assert rr.has_run_fired("2020-01-01:d_otd_history:daily", db_path=db) is False
    assert rr.has_run_fired(f"{today}:d_otd_history:daily", db_path=db) is True


def test_build_handoff_zip_excludes_ide_and_sessions() -> None:
    bat = Path("build_handoff_zip.bat").read_text(encoding="utf-8") + "\n" + (Path("tools/build_handoff_zip.py").read_text(encoding="utf-8") if Path("tools/build_handoff_zip.py").exists() else "")
    for token in (".idea", ".zcode", ".egg-info", "ig_session.json", "x_tokens.json"):
        assert token in bat
