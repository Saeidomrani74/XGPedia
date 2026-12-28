"""پایشگر زنده و آزمون دود (Smoke Suite) برای ۲۶ خانوادهٔ کارت روتین‌ها (`v0.95.3`).

این ماژول برای هر ۲۶ خانوادهٔ کارت یک روتین نماینده انتخاب می‌کند، آن‌ها را به‌صورت زنده
(یا در حالت سریع آفلاین `dry_run`) با سقف زمان کنترل‌شده اجرا می‌کند، وضعیت هر کارت را
مستقیم در `capability_telemetry` ثبت می‌کند و دقیقاً گزارش می‌دهد کدام کارت‌ها سالم رندر شدند
و کدام اندپوینت‌ها در طول اجرا دچار `failed` یا `fallback` شده‌اند.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timezone
import json
from pathlib import Path
import time
from typing import Any, Callable

from src.xgpedia.config import ROOT
from src.xgpedia.core import capability_telemetry as ct
from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr
from src.xgpedia.core.redact import redact_secrets
from src.xgpedia.core.atomic_io import write_text_atomic


def select_smoke_routines(
    *,
    cards: list[str] | None = None,
    db_path: Path | None = None,
) -> tuple[list[dict[str, Any]], list[str]]:
    """انتخاب دقیقاً یک روتین نماینده برای هر خانوادهٔ کارت (پیش‌فرض: هر ۲۶ کارت دیزاین‌سیستم)."""
    from src.xgpedia.render.visual_qa import ALL_DESIGN_SYSTEM_CARDS

    rm.seed_default_routines(db_path=db_path, force=False)
    all_routines = rm.list_routines(db_path=db_path)

    if cards:
        requested = [c.strip().lower() for c in cards if str(c).strip()]
        target_cards: list[str] = []
        seen_req: set[str] = set()
        for c in requested:
            if c not in seen_req:
                seen_req.add(c)
                target_cards.append(c)
    else:
        target_cards = sorted(ALL_DESIGN_SYSTEM_CARDS)

    # اولویت با روتین فعال، سپس اولویت عددی کمتر، سپس شناسهٔ الفبایی
    ranked = sorted(
        all_routines,
        key=lambda r: (0 if r.get("enabled") else 1, int(r.get("priority", 50)), str(r.get("id", ""))),
    )
    by_card: dict[str, dict[str, Any]] = {}
    for r in ranked:
        ct_name = str(r.get("card_type") or "").strip().lower()
        if ct_name and ct_name not in by_card:
            by_card[ct_name] = r

    selected: list[dict[str, Any]] = []
    missing: list[str] = []
    for card_type in target_cards:
        rep = by_card.get(card_type)
        if rep is not None:
            selected.append(rep)
        else:
            missing.append(card_type)
    return selected, missing


def _snapshot_telemetry(db_path: Path | None = None) -> dict[tuple[str, str], dict[str, Any]]:
    rows = ct.load_telemetry_rows(db_path=db_path)
    return {(str(r["kind"]), str(r["name"])): dict(r) for r in rows}


def _diff_endpoint_issues(
    before: dict[tuple[str, str], dict[str, Any]],
    after: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, list[dict[str, Any]]]:
    new_failures: list[dict[str, Any]] = []
    new_fallbacks: list[dict[str, Any]] = []
    all_failing: list[dict[str, Any]] = []

    for (kind, name), row in sorted(after.items()):
        if kind != "endpoint":
            continue
        prev = before.get((kind, name)) or {}
        prev_fail = int(prev.get("fail_count") or 0)
        prev_fb = int(prev.get("fallback_count") or 0)
        prev_ok = int(prev.get("live_ok_count") or 0)

        cur_fail = int(row.get("fail_count") or 0)
        cur_fb = int(row.get("fallback_count") or 0)
        cur_ok = int(row.get("live_ok_count") or 0)

        if cur_fail > prev_fail:
            new_failures.append(
                {
                    "name": name,
                    "delta_fail": cur_fail - prev_fail,
                    "fail_count": cur_fail,
                    "live_ok_count": cur_ok,
                    "last_error": str(row.get("last_error") or ""),
                }
            )
        elif cur_fb > prev_fb and cur_ok == prev_ok:
            new_fallbacks.append(
                {
                    "name": name,
                    "delta_fallback": cur_fb - prev_fb,
                    "fallback_count": cur_fb,
                    "last_source": str(row.get("last_source") or ""),
                }
            )

        if cur_fail > 0 and cur_ok == 0:
            all_failing.append(
                {
                    "name": name,
                    "fail_count": cur_fail,
                    "last_error": str(row.get("last_error") or ""),
                }
            )

    return {
        "new_failures": new_failures,
        "new_fallbacks": new_fallbacks,
        "all_failing_endpoints": all_failing,
    }


def _extract_result_error(res: Any) -> str:
    parts = [
        str(getattr(res, "failed_stage", "") or "").strip(),
        str(getattr(res, "error_title", "") or "").strip(),
        str(getattr(res, "error_detail", "") or "").strip(),
    ]
    joined = " | ".join(p for p in parts if p)
    return redact_secrets(joined or "خطای نامشخص در تولید کارت")[:240]


async def run_routine_smoke_suite(
    *,
    cards: list[str] | None = None,
    dry_run: bool = False,
    sync_first: bool = False,
    per_card_timeout_s: float = 180.0,
    db_path: Path | None = None,
    on_card_done: Callable[[int, int, dict[str, Any]], None] | None = None,
    generator: Any = None,
) -> dict[str, Any]:
    """اجرای Smoke Test روی ۲۶ خانوادهٔ کارت روتین‌ها و گزارش تله‌متری اندپوینت‌ها."""
    t_suite_start = time.perf_counter()
    routine_db_path = (ROOT / "data" / "smoke_staging.sqlite") if (db_path is None and not dry_run) else db_path
    if routine_db_path is not None and routine_db_path != db_path:
        rm.seed_default_routines(db_path=routine_db_path, force=False)
    selected, missing_cards = select_smoke_routines(cards=cards, db_path=routine_db_path)

    sync_info: dict[str, Any] = {"requested": bool(sync_first), "ok": None, "detail": ""}
    if sync_first and not dry_run:
        try:
            from src.xgpedia import today_workflow as tw

            rep_sync = await asyncio.to_thread(tw.sync_today_matches, force=False)
            sync_info = {
                "requested": True,
                "ok": True,
                "detail": f"{len(rep_sync.matches)} بازی برای {rep_sync.tehran_date}",
            }
        except Exception as exc:
            sync_info = {
                "requested": True,
                "ok": False,
                "detail": redact_secrets(f"{type(exc).__name__}: {exc}")[:180],
            }

    before_snap = _snapshot_telemetry(db_path=db_path)
    gen_fn = generator or rr.generate_routine_post_async

    results: list[dict[str, Any]] = []
    total = len(selected)

    for idx, r in enumerate(selected, start=1):
        rid = str(r["id"])
        card_type = str(r["card_type"])
        t0 = time.perf_counter()

        entry: dict[str, Any] = {
            "card_type": card_type,
            "routine_id": rid,
            "title_fa": str(r.get("title_fa") or ""),
            "fmt": str(r.get("fmt") or "4:5"),
            "tone": str(r.get("tone") or "analytical"),
            "status": "failed",
            "elapsed_ms": 0,
            "post_id": None,
            "image_path": "",
            "image_bytes": 0,
            "failed_stage": "",
            "error": "",
        }

        if dry_run:
            try:
                if entry["fmt"] not in rm.VALID_FORMATS:
                    raise ValueError(f"فرمت نامعتبر: {entry['fmt']}")
                if entry["tone"] not in rm.VALID_TONES:
                    raise ValueError(f"لحن نامعتبر: {entry['tone']}")
                slot_out = rr.execute_routine_slot(
                    rid,
                    target_ref="smoke_dry_run",
                    target_label="آزمون آفلاین روتین",
                    dry_run=True,
                    db_path=db_path,
                )
                entry["status"] = "dry_ok" if slot_out.get("status") == "ok" else "failed"
                if entry["status"] != "dry_ok":
                    entry["error"] = redact_secrets(str(slot_out.get("summary_fa") or ""))[:240]
            except Exception as exc:
                entry["status"] = "failed"
                entry["failed_stage"] = "dry_run"
                entry["error"] = redact_secrets(f"{type(exc).__name__}: {exc}")[:240]
        else:
            mod_before = _snapshot_telemetry(db_path=db_path).get(("module", card_type)) or {}
            prev_ok_c = int(mod_before.get("live_ok_count") or 0)
            prev_fb_c = int(mod_before.get("fallback_count") or 0)

            try:
                _, res = await asyncio.wait_for(
                    gen_fn(
                        rid,
                        target_ref="smoke_test",
                        target_label="آزمون زنده ۲۶ کارت",
                        db_path=routine_db_path,
                    ),
                    timeout=float(per_card_timeout_s),
                )
                ok_flag = bool(getattr(res, "ok", False))
                entry["post_id"] = getattr(res, "post_id", None)
                img_p = getattr(res, "image_path", None)
                if img_p:
                    p_obj = Path(img_p)
                    entry["image_path"] = str(p_obj)
                    if p_obj.exists():
                        entry["image_bytes"] = int(p_obj.stat().st_size)

                mod_after = _snapshot_telemetry(db_path=db_path).get(("module", card_type)) or {}
                cur_ok_c = int(mod_after.get("live_ok_count") or 0)
                cur_fb_c = int(mod_after.get("fallback_count") or 0)

                if ok_flag:
                    if cur_fb_c > prev_fb_c and cur_ok_c == prev_ok_c:
                        entry["status"] = "fallback"
                    else:
                        entry["status"] = "live_ok"
                        if cur_ok_c == prev_ok_c:
                            ct.record_capability(
                                "module",
                                card_type,
                                "live_ok",
                                source="routine_smoke_suite",
                                db_path=db_path,
                            )
                else:
                    err_msg = _extract_result_error(res)
                    entry["status"] = "failed"
                    entry["failed_stage"] = str(getattr(res, "failed_stage", "") or "render")
                    entry["error"] = err_msg
                    ct.record_capability(
                        "module",
                        card_type,
                        "failed",
                        source="routine_smoke_suite",
                        error=err_msg,
                        db_path=db_path,
                    )
            except asyncio.TimeoutError:
                err_msg = f"Timeout پس از {float(per_card_timeout_s):.0f} ثانیه"
                entry["status"] = "failed"
                entry["failed_stage"] = "timeout"
                entry["error"] = err_msg
                ct.record_capability(
                    "module",
                    card_type,
                    "failed",
                    source="routine_smoke_suite",
                    error=err_msg,
                    db_path=db_path,
                )
            except Exception as exc:
                err_msg = redact_secrets(f"{type(exc).__name__}: {exc}")[:240]
                entry["status"] = "failed"
                entry["failed_stage"] = "exception"
                entry["error"] = err_msg
                ct.record_capability(
                    "module",
                    card_type,
                    "failed",
                    source="routine_smoke_suite",
                    error=err_msg,
                    db_path=db_path,
                )

        entry["elapsed_ms"] = int((time.perf_counter() - t0) * 1000)
        results.append(entry)
        if on_card_done is not None:
            on_card_done(idx, total, entry)

    if not dry_run:
        try:
            from src.xgpedia.render.render_png import close_browser_pool

            await close_browser_pool()
        except Exception:
            pass
    after_snap = _snapshot_telemetry(db_path=db_path)
    endpoint_issues = _diff_endpoint_issues(before_snap, after_snap)
    cap_report = ct.build_capability_report(db_path=db_path)

    live_ok_n = sum(1 for x in results if x["status"] == "live_ok")
    dry_ok_n = sum(1 for x in results if x["status"] == "dry_ok")
    fallback_n = sum(1 for x in results if x["status"] == "fallback")
    failed_n = sum(1 for x in results if x["status"] == "failed")
    pass_n = live_ok_n + dry_ok_n + fallback_n
    success_rate_pct = round((pass_n / total) * 100.0, 1) if total > 0 else 0.0

    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "mode": "dry_run" if dry_run else "live",
        "total_cards": total,
        "missing_card_types": missing_cards,
        "sync_info": sync_info,
        "counts": {
            "live_ok": live_ok_n,
            "dry_ok": dry_ok_n,
            "fallback": fallback_n,
            "failed": failed_n,
            "passed": pass_n,
            "success_rate_pct": success_rate_pct,
        },
        "total_elapsed_ms": int((time.perf_counter() - t_suite_start) * 1000),
        "results": results,
        "endpoint_issues": endpoint_issues,
        "capability_summary": cap_report["summary"],
        "ok": failed_n == 0 and len(missing_cards) == 0,
    }


def format_smoke_report_text(report: dict[str, Any]) -> str:
    """قالب‌بندی خوانای فارسی گزارش Smoke Test روتین‌ها برای ترمینال و تلگرام."""
    c = report["counts"]
    mode_fa = "آفلاین (Dry-Run)" if report["mode"] == "dry_run" else "زنده (Live Render + Telemetry)"
    sec = report["total_elapsed_ms"] / 1000.0

    lines = [
        f"🧪 گزارش آزمون دود روتین‌ها (Routine Smoke Suite) — حالت: {mode_fa}",
        f"• کل کارت‌های بررسی‌شده: {report['total_cards']} | نرخ عبور: {c['success_rate_pct']}% | زمان کل: {sec:.1f}s",
    ]
    if report["mode"] == "dry_run":
        lines.append(f"• وضعیت: ✅ موفق آفلاین: {c['dry_ok']} | ❌ خطا: {c['failed']}")
    else:
        lines.append(
            f"• وضعیت: ✅ زنده موفق: {c['live_ok']} | 🟡 فالبک/پریست: {c['fallback']} | ❌ خطا: {c['failed']}"
        )

    sync_info = report.get("sync_info") or {}
    if sync_info.get("requested"):
        s_ic = "✅" if sync_info.get("ok") else "⚠️"
        lines.append(f"• سینک پیش‌نیاز: {s_ic} {sync_info.get('detail', '')}")

    missing = report.get("missing_card_types") or []
    if missing:
        lines.append(f"⚠️ کارت‌های فاقد روتین در دیتابیس ({len(missing)}): " + ", ".join(missing))

    failed_items = [r for r in report["results"] if r["status"] == "failed"]
    if failed_items:
        lines.append(f"\n❌ کارت‌های دارای خطا ({len(failed_items)} مورد):")
        for r in failed_items:
            st_tag = f" [{r['failed_stage']}]" if r.get("failed_stage") else ""
            lines.append(
                f"  - {r['card_type']} ({r['routine_id']}){st_tag}: {r.get('error', '')[:120]}"
            )

    fb_items = [r for r in report["results"] if r["status"] == "fallback"]
    if fb_items:
        lines.append(f"\n🟡 کارت‌های رندرشده با پریست/فالبک ({len(fb_items)} مورد):")
        for r in fb_items:
            lines.append(f"  - {r['card_type']} ({r['routine_id']}) — {r['elapsed_ms']}ms")

    ep = report.get("endpoint_issues") or {}
    new_fail_ep = ep.get("new_failures") or []
    new_fb_ep = ep.get("new_fallbacks") or []
    all_fail_ep = ep.get("all_failing_endpoints") or []

    if new_fail_ep:
        lines.append(f"\n🚨 اندپوینت‌هایی که در همین آزمون خطا دادند ({len(new_fail_ep)} مورد):")
        for e in new_fail_ep[:15]:
            lines.append(f"  - {e['name']} (+{e['delta_fail']} خطا): {e.get('last_error', '')[:100]}")

    if new_fb_ep:
        lines.append(f"\n🟠 اندپوینت‌هایی که روی فالبک افتادند ({len(new_fb_ep)} مورد):")
        for e in new_fb_ep[:10]:
            lines.append(f"  - {e['name']} (+{e['delta_fallback']} فالبک)")

    if all_fail_ep and not new_fail_ep:
        lines.append(f"\n⚠️ اندپوینت‌های نیازمند ترمیم/جایگزینی در کل تله‌متری ({len(all_fail_ep)} مورد):")
        for e in all_fail_ep[:12]:
            lines.append(f"  - {e['name']} (خطا×{e['fail_count']}): {e.get('last_error', '')[:100]}")

    cs = report.get("capability_summary") or {}
    if cs:
        mod_s = cs.get("module") or {}
        ep_s = cs.get("endpoint") or {}
        lines.append(
            f"\n📊 تله‌متری تجمیعی (/capabilities): "
            f"ماژول‌ها {mod_s.get('live_ok', 0)}/{mod_s.get('total', 0)} زنده | "
            f"اندپوینت‌ها {ep_s.get('live_ok', 0)}/{ep_s.get('total', 0)} زنده "
            f"(خطا: {ep_s.get('failing', 0)})"
        )
    return "\n".join(lines)


def export_smoke_report_json(
    report: dict[str, Any],
    out_path: Path | None = None,
) -> Path:
    """ذخیرهٔ گزارش JSON آزمون دود در `data/routine_smoke_report.json`."""
    target = Path(out_path) if out_path is not None else (ROOT / "data" / "routine_smoke_report.json")
    target.parent.mkdir(parents=True, exist_ok=True)
    write_text_atomic(target, json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target
