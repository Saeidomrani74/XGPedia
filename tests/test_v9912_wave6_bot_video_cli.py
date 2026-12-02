"""تست‌های رگرسیون موج ۶ (ثبات CLI، shutdown ربات، is_sample ویدیو و حذف جعل motion_reel)."""
from __future__ import annotations

import inspect

from src.xgpedia.config import ROOT
from src.xgpedia.media import beat_sync_engine, motion_reel, video_studio


def test_wave6_run_py_cmd_publish_does_not_swallow_zero_exit():
    """G2-03: cmd_publish نباید sys.exit(0) را در except SystemExit بگیرد و کد خروج ۲ بدهد."""
    run_src = (ROOT / "run.py").read_text(encoding="utf-8")
    assert "rc = asyncio.run(publish_cli(args.post_id, dry_run=args.dry_run))" in run_src
    assert "if isinstance(e.code, int):" in run_src


def test_wave6_telegram_bot_awaits_cancelled_tasks_and_reclaims_stale():
    """G7-04 & G1-05: ربات باید هنگام shutdown تسک‌های لغوشده را await کند و در شروع اسلات‌های کهنه را بازیابی کند."""
    tb_src = (ROOT / "src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "await asyncio.gather(sched_task, warmer_task, return_exceptions=True)" in tb_src
    assert "reclaim_stale_running_runs" in tb_src


def test_wave6_video_studio_marks_default_storyboards_as_sample():
    """G8-05: استوری‌بوردهای پیش‌فرض بدون دیتای زنده باید is_sample=True داشته باشند."""
    sb_default = video_studio.build_storyboard_for_template("derby_beat_hype")
    assert sb_default.is_sample is True
    sb_live = video_studio.build_storyboard_for_template(
        "derby_beat_hype",
        payload={"home_fa": "آرسنال", "away_fa": "چلسی"},
    )
    assert sb_live.is_sample is False


def test_wave6_motion_reel_no_fake_85_or_433():
    """G8-08: ریل کینتیک نباید در نبود داده، آمادگی ۸۵٪ یا چیدمان ۴-۳-۳ جعل کند."""
    story = motion_reel.extract_motion_story(
        "lineup_injuries",
        {"home": {"name": "آرسنال"}, "away": {"name": "چلسی"}},
    )
    assert story["subline"] == ""
    assert story["metrics"] == []


def test_wave6_beat_sync_engine_cleans_partial_output_on_failure():
    """G8-03: در صورت شکست FFmpeg فایل ناقص/فقط‌صدا باید از خروجی حذف شود."""
    src = inspect.getsource(beat_sync_engine)
    assert "out_p.unlink(missing_ok=True)" in src
