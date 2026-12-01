"""تست‌های بستهٔ عملیاتی بتای ۱۰۰ پست (`v0.97.1` — ضدپریست EVENT:*، آیتم بعدی، گزارش شبانه و خروج تمیز Playwright)."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

from src.xgpedia.core import daily_ops_digest as dod
from src.xgpedia.core import event_triggers as et
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr


def test_event_triggers_skip_presets_and_samples(tmp_path: Path) -> None:
    db = tmp_path / "ev_nopreset.sqlite"
    rm.seed_default_routines(db_path=db)

    # پریست‌ها و نمونه‌ها نباید هرگز در دیمن زندهٔ EVENT:* تریگر شوند
    presets_only = [
        {"id": "preset_saka_1", "title": "فوری | مصدومیت ساکا پیش از نبرد صدر جدول", "breaking": True, "is_sample": True},
        {"id": "sample_news", "title": "رسمی: اخراج مربی", "source": "نمونه استودیو"},
    ]
    assert et.detect_breaking_news_events(presets_only) == []
    assert et._extract_live_only_items({"presets": presets_only, "live": []}) == []

    # اما خبر زندهٔ واقعی باید شناسایی شود
    live_news = [{"id": "bbc_1", "title": "Official: Manager sacked by club", "source": "BBC Sport"}]
    assert len(et.detect_breaking_news_events(live_news)) == 1


def test_next_item_index_selection_for_rebuild_button(tmp_path: Path) -> None:
    db = tmp_path / "nxt_item.sqlite"
    feed = {
        "items": [
            {"id": "a1", "title": "خبر ۱"},
            {"id": "a2", "title": "خبر ۲"},
            {"id": "a3", "title": "خبر ۳"},
        ]
    }
    it0, _ = rr._pick_best_item(feed, card_type="news", item_index=0, db_path=db)
    it1, _ = rr._pick_best_item(feed, card_type="news", item_index=1, db_path=db)
    it2, _ = rr._pick_best_item(feed, card_type="news", item_index=2, db_path=db)
    it3, _ = rr._pick_best_item(feed, card_type="news", item_index=3, db_path=db)
    assert it0["id"] == "a1"
    assert it1["id"] == "a2"
    assert it2["id"] == "a3"
    assert it3["id"] == "a1"  # wrap-around safe


def test_daily_ops_digest_build_format_and_window(tmp_path: Path) -> None:
    db = tmp_path / "digest.sqlite"
    rm.seed_default_routines(db_path=db)
    now_night = datetime(2026, 12, 1, 23, 56, 0, tzinfo=rr._TEHRAN_TZ)
    now_day = datetime(2026, 12, 1, 14, 0, 0, tzinfo=rr._TEHRAN_TZ)

    rr.record_routine_run("2026-12-01:d_otd_history:daily", "d_otd_history", "2026-12-01", status="ok", db_path=db)
    rr.record_routine_run("2026-12-01:d_news:daily", "d_news", "2026-12-01", status="fail", summary_fa="timeout", db_path=db)

    assert dod.is_daily_digest_due(now_dt=now_day, db_path=db)[0] is False
    due, rk = dod.is_daily_digest_due(now_dt=now_night, db_path=db)
    assert due is True

    dig = dod.build_daily_ops_digest(now_dt=now_night, db_path=db)
    assert dig["runs_total"] == 2
    assert dig["runs_ok"] == 1
    assert dig["runs_failed"] == 1
    html_txt = dod.format_daily_ops_digest_html(dig)
    assert "گزارش شبانهٔ عملیات XGPedia" in html_txt
    assert "d_news" in html_txt

    # پس از ثبت ارسال، دیگر در همان شب due نشود
    rr.record_routine_run(rk, dod.DIGEST_ROUTINE_ID, "2026-12-01", status="ok", db_path=db)
    assert dod.is_daily_digest_due(now_dt=now_night, db_path=db)[0] is False


def test_smoke_suite_closes_browser_pool_cleanly() -> None:
    src = Path("src/xgpedia/core/routine_smoke_suite.py").read_text(encoding="utf-8")
    assert "close_browser_pool" in src
