"""گزارش شبانهٔ خودکار ادمین (`Daily Ops Digest` — `v0.97.1` / پیشنهاد ۲۲).

هر شب ساعت ۲۳:۵۵ تا ۲۳:۵۹ به وقت تهران یک خلاصهٔ فشرده و عملیاتی برای ادمین می‌فرستد:
- آمار اجرای روتین‌های امروز (موفق / خطا / در حال اجرا)
- پیشرفت به سمت دروازهٔ ۱۰۰ پست تمیز بتا (`post_metrics`)
- وضعیت تله‌متری زندهٔ کارت‌ها و اندپوینت‌ها (`capability_telemetry`)
- تعداد اسلات‌ها و حالت تقویم فردا (`week_pattern` / `month_mode`)
"""
from __future__ import annotations

from datetime import datetime, timedelta
import html
from pathlib import Path
from typing import Any

from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import metrics_learner as ml
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr

DIGEST_ROUTINE_ID = "sys_daily_ops_digest"


def build_daily_ops_digest(
    *,
    now_dt: datetime | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """جمع‌آوری داده‌های گزارش شبانهٔ عملیات روزانه."""
    now = now_dt or rr.now_tehran()
    t_date = now.strftime("%Y-%m-%d")
    tomorrow = (now + timedelta(days=1)).replace(hour=0, minute=5, second=0, microsecond=0)

    today_runs = rr.list_today_runs(t_date, db_path=db_path)
    real_runs = [r for r in today_runs.values() if r.get("routine_id") != DIGEST_ROUTINE_ID]
    ok_runs = [r for r in real_runs if str(r.get("status") or "").lower() == "ok"]
    fail_runs = [r for r in real_runs if str(r.get("status") or "").lower() == "fail"]

    metrics = ml.summarize_post_metrics()
    cap = ct.build_capability_report(db_path=db_path)
    cal_mode = rm.get_calendar_mode(db_path=db_path)
    tomorrow_plan = rr.build_today_execution_plan(now_dt=tomorrow, matches=[], db_path=db_path)

    return {
        "tehran_date": t_date,
        "generated_at": now.isoformat(timespec="seconds"),
        "engine_enabled": rr.is_engine_enabled(db_path=db_path),
        "runs_total": len(real_runs),
        "runs_ok": len(ok_runs),
        "runs_failed": len(fail_runs),
        "failed_items": [
            {"routine_id": str(r.get("routine_id") or ""), "summary_fa": str(r.get("summary_fa") or "")[:120]}
            for r in fail_runs[:5]
        ],
        "beta_approved": int(metrics.get("approved") or 0),
        "beta_clean_approved": int(metrics.get("clean_approved") or 0),
        "beta_total": int(metrics.get("total") or 0),
        "telemetry_modules_ok": int((cap["summary"].get("module") or {}).get("live_ok") or 0),
        "telemetry_modules_total": int((cap["summary"].get("module") or {}).get("total") or 0),
        "telemetry_endpoints_ok": int((cap["summary"].get("endpoint") or {}).get("live_ok") or 0),
        "telemetry_endpoints_total": int((cap["summary"].get("endpoint") or {}).get("total") or 0),
        "telemetry_endpoints_failing": int((cap["summary"].get("endpoint") or {}).get("failing") or 0),
        "telemetry_endpoints_degraded": int((cap["summary"].get("endpoint") or {}).get("degraded") or 0),
        "calendar_mode": cal_mode,
        "tomorrow_date": tomorrow.strftime("%Y-%m-%d"),
        "tomorrow_fixed_slots": len(tomorrow_plan),
    }


def format_daily_ops_digest_html(digest: dict[str, Any]) -> str:
    """قالب‌بندی فارسی HTML خوانا برای ارسال در تلگرام یا چاپ در CLI."""
    eng = "🟢 روشن" if digest.get("engine_enabled") else "🔴 خاموش"
    cal = digest.get("calendar_mode") or {}
    lines = [
        f"🌙 <b>گزارش شبانهٔ عملیات XGPedia ({html.escape(str(digest['tehran_date']))})</b>",
        f"⚙️ موتور روتین: <b>{eng}</b> | تقویم: <code>{html.escape(str(cal.get('week_pattern', 'standard_1m')))}</code> / <code>{html.escape(str(cal.get('month_mode', 'normal')))}</code>",
        "",
        f"📌 <b>اجرای امروز:</b> {digest['runs_total']} روتین (✅ {digest['runs_ok']} موفق | ❌ {digest['runs_failed']} خطا)",
        f"🎯 <b>پیشرفت بتای ۱۰۰ پست:</b> <b>{min(digest['beta_approved'], 100)}/100</b> تأییدشدهٔ انسانی (بدون ویرایش: {digest['beta_clean_approved']})",
        f"📡 <b>تله‌متری زنده:</b> ماژول‌ها {digest['telemetry_modules_ok']}/{digest['telemetry_modules_total']} | "
        f"اندپوینت‌ها {digest['telemetry_endpoints_ok']}/{digest['telemetry_endpoints_total']} "
        f"(خطا: {digest['telemetry_endpoints_failing']} · افت: {digest['telemetry_endpoints_degraded']})",
        f"📅 <b>فردا ({html.escape(str(digest['tomorrow_date']))}):</b> {digest['tomorrow_fixed_slots']} اسلات ثابت برنامه‌ریزی‌شده (+ اسلات‌های مسابقه‌ای)",
    ]
    failed = digest.get("failed_items") or []
    if failed:
        lines.append("")
        lines.append("⚠️ <b>خطاهای امروز:</b>")
        for f in failed:
            lines.append(f"• <code>{html.escape(f['routine_id'])}</code>: {html.escape(f['summary_fa'])}")
    return "\n".join(lines)


def is_daily_digest_due(*, now_dt: datetime | None = None, db_path: Path | None = None) -> tuple[bool, str]:
    """بررسی اینکه آیا در پنجرهٔ شبانه (۲۳:۵۵ تا ۲۳:۵۹ تهران) هستیم و گزارش امروز هنوز ارسال نشده است."""
    now = now_dt or rr.now_tehran()
    t_date = now.strftime("%Y-%m-%d")
    rk = f"{t_date}:{DIGEST_ROUTINE_ID}:daily"
    if not (now.hour == 23 and now.minute >= 55):
        return False, rk
    if rr.has_run_fired(rk, db_path=db_path):
        return False, rk
    return True, rk
