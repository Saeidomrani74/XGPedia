"""تست‌های رگرسیون پچ `v0.96.3` (نگهداری صبحگاهی، تک‌کوئری dedup، کش DDL بدون قفل تکراری، ضدتکرار صف زمان‌بند، OAuth و CLI)."""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import match_tier as mt
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr

_TEHRAN = timezone(timedelta(hours=3, minutes=30))


def test_ddl_init_cache_handles_deleted_and_recreated_db(tmp_path: Path) -> None:
    db = tmp_path / "recreate.sqlite"
    rm.seed_default_routines(db_path=db)
    rr.record_routine_run("2026-12-01:d_otd_history:daily", "d_otd_history", "2026-12-01", db_path=db)
    ct.record_capability("endpoint", "ep:test", "live_ok", db_path=db)
    assert rr.has_run_fired("2026-12-01:d_otd_history:daily", db_path=db) is True

    # حذف فایل و بازسازی در همان مسیر باید به‌طور خودکار جداول را دوباره بسازد
    db.unlink()
    for suf in ("-wal", "-shm"):
        sf = Path(str(db) + suf)
        if sf.exists():
            sf.unlink()

    rm.seed_default_routines(db_path=db)
    assert rr.has_run_fired("2026-12-01:d_otd_history:daily", db_path=db) is False
    ct.record_capability("endpoint", "ep:test2", "live_ok", db_path=db)
    assert any(r["name"] == "ep:test2" for r in ct.load_telemetry_rows(db_path=db))


def test_d_morning_sync_triggers_sync_calendar_and_pruning(tmp_path: Path) -> None:
    db = tmp_path / "morning_maint.sqlite"
    rm.seed_default_routines(db_path=db)
    # افزودن رکوردهای خیلی قدیمی برای اطمینان از پاک‌سازی
    rr.record_routine_run("2020-01-01:d_otd_history:daily", "d_otd_history", "2020-01-01", db_path=db)

    class _FakeRes:
        ok = True
        post_id = 901

    mock_sync = MagicMock()
    mock_news_list = MagicMock(return_value=[{"id": "n1", "title": "خبر صبحگاهی"}])
    mock_news_gen = AsyncMock(return_value=_FakeRes())

    with patch("src.xgpedia.today_workflow.sync_today_matches", mock_sync), patch(
        "src.xgpedia.providers.breaking_news_free.list_breaking_news_items", mock_news_list
    ), patch("src.xgpedia.today_workflow.generate_news_post_async", mock_news_gen), patch(
        "src.xgpedia.core.routine_manager.apply_auto_calendar_mode"
    ) as mock_cal:
        _, res = asyncio.run(
            rr.generate_routine_post_async(
                "d_morning_sync",
                target_ref="daily",
                target_label="برنامه ثابت روز",
                run_key="2026-12-01:d_morning_sync:daily",
                db_path=db,
            )
        )

    assert res.ok is True
    assert mock_sync.call_count == 1
    assert mock_cal.call_count == 1
    assert rr.has_run_fired("2020-01-01:d_otd_history:daily", db_path=db) is False


def test_batch_content_dedup_single_query_behavior(tmp_path: Path) -> None:
    db = tmp_path / "batch_dedup.sqlite"
    items = [{"id": f"q{i}", "quote": f"متن {i}", "speaker": "مربی"} for i in range(5)]
    for it in items[:3]:
        fp = rr._item_content_fingerprint("quote", it)
        rr.record_content_used(fp, "quote", db_path=db)

    picked, fp_picked = rr._pick_best_item(items, card_type="quote", db_path=db, skip_used=True)
    assert picked is not None and picked["id"] == "q3"
    assert fp_picked == rr._item_content_fingerprint("quote", items[3])


def test_scheduler_inflight_guard_and_x_oauth_favicon_and_cli_redaction() -> None:
    tb_src = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "_rt_inflight_keys" in tb_src

    xo_src = Path("src/xgpedia/publishers/x_oauth.py").read_text(encoding="utf-8")
    assert '"/favicon.ico"' in xo_src

    run_src = Path("run.py").read_text(encoding="utf-8")
    assert "install_logging_redaction" in run_src


def test_match_tier_window_uses_utc_z_suffix(tmp_path: Path) -> None:
    db = tmp_path / "mt_z.sqlite"
    now = datetime(2026, 12, 1, 10, 0, 0, tzinfo=_TEHRAN)
    res = mt.detect_calendar_mode_from_fixtures(now_dt=now, db_path=db)
    assert res["month_mode"] == "fifa_break"
    assert res["week_pattern"] == "standard_1m"
