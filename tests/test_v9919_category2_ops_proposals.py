"""تست‌های دسته ۲ پیشنهادها: نوار پیشرفت بتای ۱۰۰ پست (۳۱)، صف دایره‌المعارف (۳۷) و نگهبان دقت داده (۲) — v0.99.19."""
from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

from src.xgpedia.config import ROOT
from src.xgpedia.core import auto_publish_guard as apg
from src.xgpedia.core import data_quality_guard as dqg
from src.xgpedia.core import metrics_learner as ml
from src.xgpedia.editorial import football_encyclopedia as fe


def test_v9919_beta100_progress_bar_in_guard_and_metrics():
    """پیشنهاد ۳۱: نوار پیشرفت گرافیکی باید درصد و شمارش ۴ کارت داده‌محور را دقیق نمایش دهد."""
    fake_summary = {
        "total": 30,
        "approved": 25,
        "clean_approved": 24,
        "overall_approval_rate": 0.8333,
        "by_card": {"standings": {"total": 12, "approved": 12, "approval_rate": 1.0, "wilson_lb": 0.76, "avg_edits": 0.0}},
        "auto_publish_candidates": [],
    }
    bar = apg.format_beta100_progress_bar(fake_summary)
    assert "25/100" in bar and "25%" in bar and "standings:12/30" in bar
    rep = ml.format_metrics_report_fa(fake_summary)
    assert "25/100" in rep and "█" in rep


def test_v9919_encyclopedia_pending_list_and_dismiss(monkeypatch, tmp_path):
    """پیشنهاد ۳۷: خواندن و حذف موارد صف pending_review و وجود دکمه‌های یک‌کلیکی در /glossary."""
    tmp_json = tmp_path / "enc.json"
    tmp_json.write_text(json.dumps({"forbidden_calques": {}, "pending_review": ["بی-نقص", "ضد-پرس"]}), encoding="utf-8")
    monkeypatch.setattr(fe, "ENCYCLOPEDIA_PATH", tmp_json)
    fe.clear_encyclopedia_caches()
    try:
        assert fe.list_pending_calques() == ["بی-نقص", "ضد-پرس"]
        assert fe.dismiss_pending_calque("بی-نقص") is True
        assert fe.list_pending_calques() == ["ضد-پرس"]
    finally:
        fe.clear_encyclopedia_caches()

    ebu_src = (ROOT / "src/xgpedia/publishers/encyclopedia_bot_ui.py").read_text(encoding="utf-8")
    assert "enc:ok:" in ebu_src and "enc:rm:" in ebu_src


def test_v9919_data_quality_guard_detects_finished_matches_missing_xg(tmp_path):
    """پیشنهاد ۲: بازی‌های پایان‌یافته بیش از ۱٫۵ ساعت بدون xG باید شناسایی شوند."""
    dbp = tmp_path / "dq.sqlite"
    now = datetime(2026, 12, 2, 12, 0, 0, tzinfo=timezone.utc)
    old_ko = (now - timedelta(hours=6)).isoformat()
    con = sqlite3.connect(dbp)
    con.execute("CREATE TABLE fixtures (fixture_id TEXT, competition TEXT, home_team TEXT, away_team TEXT, kickoff_utc TEXT, status TEXT, home_goals INT, away_goals INT)")
    con.execute("CREATE TABLE fixture_statistics (fixture_id TEXT, metric TEXT, value REAL)")
    con.execute("INSERT INTO fixtures VALUES ('f_miss', 'PL', 'Arsenal', 'Chelsea', ?, 'finished', 2, 1)", (old_ko,))
    con.execute("INSERT INTO fixtures VALUES ('f_ok', 'PL', 'Liverpool', 'Everton', ?, 'finished', 3, 0)", (old_ko,))
    con.execute("INSERT INTO fixture_statistics VALUES ('f_ok', 'expected_goals', 2.4)")
    con.commit()
    con.close()

    miss = dqg.find_finished_matches_missing_xg(now_utc=now, db_path=dbp)
    assert len(miss) == 1 and miss[0]["fixture_id"] == "f_miss"
    alert = dqg.format_data_quality_alert_fa(miss)
    assert "Arsenal" in alert and "Chelsea" in alert
