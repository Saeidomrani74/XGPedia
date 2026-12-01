"""تست‌های آفلاین پایشگر زنده و آزمون دود ۲۶ کارت روتین‌ها (`v0.95.3` — پیشنهاد ۱۹)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.core import routine_smoke_suite as rss

_TEHRAN = timezone(timedelta(hours=3, minutes=30))


@dataclass
class _FakePostRes:
    ok: bool
    post_id: int | None = None
    image_path: Path | None = None
    failed_stage: str = ""
    error_title: str = ""
    error_detail: str = ""


def test_select_smoke_routines_covers_all_26_card_families(tmp_path: Path) -> None:
    db = tmp_path / "smoke_sel.sqlite"
    selected, missing = rss.select_smoke_routines(db_path=db)
    assert len(selected) == 26
    assert missing == []
    assert len({r["card_type"] for r in selected}) == 26

    # فیلتر زیرمجموعه + کارت ناموجود
    sub, miss_sub = rss.select_smoke_routines(cards=["standings", "news", "nonexistent_card"], db_path=db)
    assert [r["card_type"] for r in sub] == ["standings", "news"]
    assert miss_sub == ["nonexistent_card"]


def test_dry_run_smoke_suite_all_26_and_no_schedule_collision(tmp_path: Path) -> None:
    db = tmp_path / "smoke_dry.sqlite"
    seen_progress: list[tuple[int, int, str]] = []

    rep = asyncio.run(
        rss.run_routine_smoke_suite(
            dry_run=True,
            db_path=db,
            on_card_done=lambda i, n, item: seen_progress.append((i, n, item["card_type"])),
        )
    )
    assert rep["ok"] is True
    assert rep["mode"] == "dry_run"
    assert rep["total_cards"] == 26
    assert rep["counts"]["dry_ok"] == 26
    assert rep["counts"]["failed"] == 0
    assert rep["counts"]["success_rate_pct"] == 100.0
    assert len(seen_progress) == 26

    # تضمین عدم تداخل run_key آزمون دود با اجرای واقعی روزانه
    now_dt = datetime(2026, 11, 30, 10, 5, 0, tzinfo=_TEHRAN)
    due = rr.evaluate_due_routines(now_dt=now_dt, matches=[], db_path=db)
    assert any(d["routine_id"] == "d_otd_history" for d in due)

    txt = rss.format_smoke_report_text(rep)
    assert "آفلاین (Dry-Run)" in txt
    assert "26" in txt


def test_live_smoke_suite_telemetry_diff_redaction_and_timeout(tmp_path: Path) -> None:
    db = tmp_path / "smoke_live.sqlite"
    rm.seed_default_routines(db_path=db)

    fake_png = tmp_path / "standings.png"
    fake_png.write_bytes(b"\x89PNG\r\n\x1a\n" + b"0" * 128)

    async def _fake_generator(
        routine_id: str,
        *,
        target_ref: str = "smoke_test",
        target_label: str = "",
        db_path: Path | None = None,
    ):
        r = rm.get_routine(routine_id, db_path=db_path)
        assert r is not None
        card = r["card_type"]

        if card == "standings":
            ct.record_capability("endpoint", "https://api.football-data.org/v4/competitions/PL/standings", "live_ok", db_path=db_path)
            return r, _FakePostRes(ok=True, post_id=101, image_path=fake_png)

        if card == "quote":
            # شبیه‌سازی رندر موفق اما با پریست/فالبک
            ct.record_capability("module", "quote", "fallback", db_path=db_path)
            ct.record_capability("endpoint", "https://feeds.bbci.co.uk/sport/football/rss.xml", "fallback", db_path=db_path)
            return r, _FakePostRes(ok=True, post_id=102, image_path=fake_png)

        if card == "news":
            # شبیه‌سازی خطای اندپوینت با کلید محرمانه در متن خطا (بررسی قاعده A4)
            ct.record_capability(
                "endpoint",
                "https://api.example.com/news",
                "failed",
                error="401 unauthorized token=sk-secret1234567890abcdef",
                db_path=db_path,
            )
            return r, _FakePostRes(
                ok=False,
                failed_stage="facts",
                error_title="FeedError",
                error_detail="auth failed api_key=AIzaSySecretKeyValue1234567890",
            )

        if card == "top_scorers":
            await asyncio.sleep(0.25)
            return r, _FakePostRes(ok=True, post_id=104)

        raise RuntimeError("boom unexpected provider crash")

    rep = asyncio.run(
        rss.run_routine_smoke_suite(
            cards=["standings", "quote", "news", "top_scorers", "debate"],
            dry_run=False,
            per_card_timeout_s=0.05,
            db_path=db,
            generator=_fake_generator,
        )
    )

    assert rep["ok"] is False
    assert rep["mode"] == "live"
    assert rep["counts"]["live_ok"] == 1
    assert rep["counts"]["fallback"] == 1
    assert rep["counts"]["failed"] == 3

    by_card = {item["card_type"]: item for item in rep["results"]}
    assert by_card["standings"]["status"] == "live_ok"
    assert by_card["standings"]["image_bytes"] > 100
    assert by_card["quote"]["status"] == "fallback"
    assert by_card["news"]["status"] == "failed"
    assert "AIzaSySecretKeyValue1234567890" not in by_card["news"]["error"]
    assert by_card["top_scorers"]["status"] == "failed"
    assert by_card["top_scorers"]["failed_stage"] == "timeout"
    assert by_card["debate"]["status"] == "failed"
    assert by_card["debate"]["failed_stage"] == "exception"

    # بررسی تفاضل تله‌متری اندپوینت‌ها
    ep_issues = rep["endpoint_issues"]
    assert any(e["name"] == "https://api.example.com/news" for e in ep_issues["new_failures"])
    assert any(e["name"] == "https://feeds.bbci.co.uk/sport/football/rss.xml" for e in ep_issues["new_fallbacks"])

    # بررسی گزارش متنی و خروجی JSON
    txt = rss.format_smoke_report_text(rep)
    assert "اندپوینت‌هایی که در همین آزمون خطا دادند" in txt
    assert "AIzaSySecretKeyValue1234567890" not in txt

    out_json = rss.export_smoke_report_json(rep, out_path=tmp_path / "smoke.json")
    loaded = json.loads(out_json.read_text(encoding="utf-8"))
    assert loaded["total_cards"] == 5
    assert loaded["counts"]["live_ok"] == 1
