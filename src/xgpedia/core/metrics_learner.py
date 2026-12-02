"""داشبورد یادگیری ترجیحات ادمین و آمادگی انتشار خودکار بر پایهٔ جدول `post_metrics` (`v0.95.8`)."""
from __future__ import annotations

import math
from typing import Any

from src.xgpedia import db as db_mod

# کارت‌های تماماً داده‌محور که در فاز اول پس از عبور از دروازهٔ ۱۰۰ پست تمیز مجاز به انتشار خودکار هستند
DATA_DRIVEN_AUTO_PUBLISH_ALLOWLIST: frozenset[str] = frozenset(
    {"standings", "matchday_results", "top_scorers", "form_power"}
)

_HUMAN_APPROVED_DECISIONS: frozenset[str] = frozenset({"approved", "published"})
_HUMAN_REJECTED_DECISIONS: frozenset[str] = frozenset({"rejected", "cancelled", "discarded"})


def wilson_lower_bound(successes: int, total: int, z: float = 1.96) -> float:
    """حد پایین بازهٔ اطمینان ویلسون (پیش‌فرض ۹۵٪، `z=1.96`) برای نرخ تأیید انسانی."""
    if total <= 0 or successes <= 0:
        return 0.0
    n = float(total)
    p = min(1.0, max(0.0, float(successes) / n))
    z2 = z * z
    denom = 1.0 + z2 / n
    center = p + z2 / (2.0 * n)
    margin = z * math.sqrt((p * (1.0 - p) + z2 / (4.0 * n)) / n)
    return max(0.0, (center - margin) / denom)


def summarize_post_metrics(
    *,
    min_samples: int = 10,
    auto_threshold: float = 0.95,
    max_avg_edits: float = 0.25,
) -> dict[str, Any]:
    """خلاصه‌سازی تصمیم‌های انسانی ثبت‌شده در `post_metrics` به تفکیک `card_type` و `tone`.

    نکتهٔ ایمنی (`v0.95.8`): تصمیم‌های `auto_published` در نرخ تأیید انسانی شمرده نمی‌شوند
    تا حلقهٔ خودتأییدی ایجاد نشود. خروجی `auto_publish_candidates` نامزدهای آماری اولیه را نشان
    می‌دهد و مجوز نهایی انتشار خودکار از طریق `auto_publish_guard.evaluate_auto_publish_gate`
    اعمال می‌شود.
    """
    by_card: dict[str, dict[str, Any]] = {}
    by_tone: dict[str, dict[str, Any]] = {}
    total = 0
    total_approved = 0
    total_clean_approved = 0
    auto_published_count = 0

    try:
        with db_mod.db() as conn:
            rows = conn.execute(
                """
                SELECT card_type, COALESCE(tone, 'default') AS tone,
                       admin_decision, COALESCE(edit_count, 0) AS edit_count
                FROM post_metrics
                ORDER BY recorded_at DESC
                """
            ).fetchall()
    except Exception:
        rows = []

    for r in rows:
        ct = str(r["card_type"] or "unknown")
        tn = str(r["tone"] or "default")
        dec = str(r["admin_decision"] or "").lower().strip()
        edits = int(r["edit_count"] or 0)

        # جلوگیری از حلقهٔ خودتأییدی: پست‌های خودکار در آمار تأیید انسانی شمرده نمی‌شوند
        if dec == "auto_published":
            auto_published_count += 1
            continue

        is_ok = dec in _HUMAN_APPROVED_DECISIONS
        is_rej = dec in _HUMAN_REJECTED_DECISIONS
        if not (is_ok or is_rej):
            continue

        total += 1
        if is_ok:
            total_approved += 1
            if edits == 0:
                total_clean_approved += 1

        for bucket, key in ((by_card, ct), (by_tone, tn)):
            st = bucket.setdefault(
                key,
                {
                    "total": 0,
                    "approved": 0,
                    "clean_approved": 0,
                    "rejected": 0,
                    "edits_sum": 0,
                },
            )
            st["total"] += 1
            if is_ok:
                st["approved"] += 1
                if edits == 0:
                    st["clean_approved"] += 1
            elif is_rej:
                st["rejected"] += 1
            st["edits_sum"] += edits

    auto_candidates: list[str] = []
    for ct, st in by_card.items():
        st["approval_rate"] = round(st["approved"] / st["total"], 4) if st["total"] else 0.0
        st["avg_edits"] = round(st["edits_sum"] / st["total"], 2) if st["total"] else 0.0
        st["wilson_lb"] = round(wilson_lower_bound(st["approved"], st["total"]), 4)
        st["auto_ready"] = (
            st["total"] >= min_samples
            and st["approval_rate"] >= auto_threshold
            and st["avg_edits"] <= max_avg_edits
        )
        if st["auto_ready"]:
            auto_candidates.append(ct)

    for tn, st in by_tone.items():
        st["approval_rate"] = round(st["approved"] / st["total"], 4) if st["total"] else 0.0
        st["avg_edits"] = round(st["edits_sum"] / st["total"], 2) if st["total"] else 0.0
        st["wilson_lb"] = round(wilson_lower_bound(st["approved"], st["total"]), 4)

    return {
        "total": total,
        "approved": total_approved,
        "clean_approved": total_clean_approved,
        "auto_published_excluded": auto_published_count,
        "overall_approval_rate": round(total_approved / total, 4) if total else 0.0,
        "by_card": by_card,
        "by_tone": by_tone,
        "auto_publish_candidates": sorted(auto_candidates),
    }



def _beta_bar(s: dict[str, Any]) -> str:
    try:
        from src.xgpedia.core.auto_publish_guard import format_beta100_progress_bar

        return format_beta100_progress_bar(s)
    except Exception:
        return f"<b>{min(int(s.get('approved') or 0), 100)}/100</b>"


def format_metrics_report_fa(summary: dict[str, Any] | None = None) -> str:
    """قالب‌بندی گزارش فارسی خوانا برای دستور `/metrics` تلگرام."""
    s = summary if summary is not None else summarize_post_metrics()
    total = int(s.get("total") or 0)
    if total == 0:
        return (
            "📊 <b>داشبورد یادگیری و کیفیت انتشار (XGPedia Metrics)</b>\n\n"
            "هنوز تصمیم انسانی در جدول <code>post_metrics</code> ثبت نشده است.\n"
            "با تأیید، ویرایش یا رد پست‌ها در ربات، آمار دقت و پیشرفت به سمت دروازهٔ ۱۰۰ پست تمیز اینجا نمایش داده می‌شود."
        )

    pct = round(float(s.get("overall_approval_rate") or 0.0) * 100, 1)
    approved = int(s.get("approved") or 0)
    clean_app = int(s.get("clean_approved") or 0)
    lines = [
        "📊 <b>داشبورد یادگیری و کیفیت انتشار (XGPedia Metrics)</b>",
        f"• کل تصمیم‌های انسانی: <b>{total}</b> | تأییدشده: <b>{approved}</b> (بدون ویرایش: <b>{clean_app}</b>) | نرخ تأیید: <b>{pct}%</b>",
        f"• پیشرفت دروازهٔ انتشار خودکار: {_beta_bar(s)}",
        "",
        "<b>عملکرد به تفکیک نوع کارت:</b>",
    ]
    by_card = s.get("by_card") or {}
    for ct, st in sorted(by_card.items(), key=lambda kv: (-kv[1]["total"], kv[0]))[:12]:
        cpct = round(st["approval_rate"] * 100, 1)
        wlb = round(float(st.get("wilson_lb") or 0.0) * 100, 1)
        badge = " 🟢 نامزد اولیه (آماده خودکارسازی مشروط)" if st.get("auto_ready") else ""
        lines.append(
            f"• <code>{ct}</code>: {st['approved']}/{st['total']} ({cpct}% · Wilson≥{wlb}%) | میانگین ویرایش: {st['avg_edits']}{badge}"
        )

    cands = s.get("auto_publish_candidates") or []
    lines.append("")
    if cands:
        lines.append(
            "🤖 <b>نامزدهای اولیه (≥۹۵٪ تأیید، ≥۱۰ نمونه):</b> "
            + "، ".join(f"<code>{c}</code>" for c in cands)
        )
    else:
        lines.append("🤖 هنوز قالبی به آستانهٔ نامزد اولیه (≥۱۰ نمونه و ≥۹۵٪ تأیید) نرسیده است.")
    lines.append(
        "🔒 <i>مجوز واقعی انتشار خودکار: ≥۱۰۰ پست تأییدشده کل، ≥۳۰ نمونهٔ همان کارت، Wilson 95% ≥ ۰٫۹۰، میانگین ویرایش ≤ ۰٫۲۵ و فقط کارت‌های داده‌محور.</i>"
    )
    return "\n".join(lines)


def reset_beta_counter(*, db_path: Any = None) -> int:
    """صفرکردن شمارندهٔ بتای ۱۰۰ پست (`post_metrics`) به دستور مالک (مثلاً پس از پاک‌سازی تست‌های اولیه)."""
    if db_path is not None:
        import sqlite3

        conn = sqlite3.connect(str(db_path))
        try:
            cur = conn.execute("DELETE FROM post_metrics")
            deleted = int(cur.rowcount or 0)
            conn.commit()
            return deleted
        finally:
            conn.close()
    from src.xgpedia.db import db

    with db() as conn:
        cur = conn.execute("DELETE FROM post_metrics")
        deleted = int(cur.rowcount or 0)
        conn.commit()
    return deleted
