"""تست‌های رگرسیون موج ۴ (سخت‌سازی auto_publish_guard، لاگر httpx، lease/heartbeat و نسخه v0.99.9)."""
from __future__ import annotations

import json
import logging

from src.xgpedia.config import ROOT
from src.xgpedia.core import auto_publish_guard as apg
from src.xgpedia.core import redact, routine_runner
from src.xgpedia.editorial import football_encyclopedia as fe


def test_wave4_auto_publish_guard_cannot_be_weakened_by_env(monkeypatch):
    """ریویو ۱ P1: متغیرهای محیطی نباید بتوانند حدنصاب ۱۰۰ پست/۳۰ نمونه/Wilson 0.90 را تضعیف یا NaN کنند."""
    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_GATE", "on")
    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", "1")
    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_MIN_CARD_POSTS", "1")
    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_MIN_WILSON", "-5")
    assert apg._env_int("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", 100) == 100
    assert apg._env_int("XGPEDIA_AUTO_PUBLISH_MIN_CARD_POSTS", 30) == 30
    assert apg._env_float("XGPEDIA_AUTO_PUBLISH_MIN_WILSON", 0.90) == 0.90

    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_MIN_WILSON", "nan")
    assert apg._env_float("XGPEDIA_AUTO_PUBLISH_MIN_WILSON", 0.90) == 0.90

    # سخت‌تر کردن مجاز است
    monkeypatch.setenv("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", "150")
    assert apg._env_int("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", 100) == 150


def test_wave4_httpx_logger_clamped_to_warning():
    """پیشنهاد ۳۸: install_logging_redaction باید سطح لاگر httpx و httpcore را حداقل WARNING کند."""
    logging.getLogger("httpx").setLevel(logging.INFO)
    logging.getLogger("httpcore").setLevel(logging.DEBUG)
    redact.install_logging_redaction(logging.getLogger("wave4_dummy_logger"))
    assert logging.getLogger("httpx").level >= logging.WARNING
    assert logging.getLogger("httpcore").level >= logging.WARNING


def test_wave4_routine_lease_renew_and_reclaim(tmp_path):
    """ریویو ۱ P2 + G1-05: تمدید lease با heartbeat و آزادسازی اسلات‌های running منقضی‌شده."""
    dbp = tmp_path / "rt.sqlite"
    assert routine_runner.claim_routine_run("2026-12-01:r1:daily", "r1", "2026-12-01", db_path=dbp) is True
    assert routine_runner.renew_routine_lease("2026-12-01:r1:daily", db_path=dbp) is True
    # شبیه‌سازی کرش قدیمی در دیتابیس
    conn = routine_runner._connect(dbp)
    try:
        conn.execute(
            "UPDATE routine_runs SET fired_at = '2020-01-01T00:00:00+03:30' WHERE run_key = ?",
            ("2026-12-01:r1:daily",),
        )
        conn.commit()
    finally:
        conn.close()
    reclaimed = routine_runner.reclaim_stale_running_runs(lease_minutes=15, db_path=dbp)
    assert reclaimed == 1
    assert routine_runner.has_run_fired("2026-12-01:r1:daily", db_path=dbp) is False


def test_wave4_encyclopedia_optional_pending_review_mode(monkeypatch, tmp_path):
    """ریویو ۱ P1/P2: با فعال‌بودن XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING=1، کشف خودکار به pending_review می‌رود."""
    tmp_json = tmp_path / "enc.json"
    tmp_json.write_text(json.dumps({"forbidden_calques": {}, "pending_review": []}), encoding="utf-8")
    monkeypatch.setattr(fe, "ENCYCLOPEDIA_PATH", tmp_json)
    monkeypatch.setenv("XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING", "1")
    fe.clear_encyclopedia_caches()
    try:
        fe.auto_detect_and_record_calques("حرکت بی-نقص در خط میانی")
        saved = json.loads(tmp_json.read_text(encoding="utf-8"))
        assert "بی-نقص" in saved["pending_review"]
        assert "بی-نقص" not in saved["forbidden_calques"]
    finally:
        fe.clear_encyclopedia_caches()


def test_wave4_pyproject_version_and_media_deps():
    """نسخهٔ pyproject.toml باید 0.99.9 و وابستگی‌های media تعریف شده باشند."""
    txt = (ROOT / "pyproject.toml").read_text(encoding="utf-8")
    assert 'version = "0.99.9"' in txt
    assert "numpy" in txt and "edge-tts" in txt
