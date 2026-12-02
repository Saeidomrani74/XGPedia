"""گیت کدی انتشار خودکار (`auto_publish_guard` — `v0.95.8`).

قانون تثبیت‌شدهٔ مالک پروژه را در دو نقطه (هنگام روشن‌کردن کلید `auto_publish` در `/routines`
و درست پیش از انتشار خودکار در حلقهٔ زمان‌بند ربات) به‌صورت سخت‌گیرانه اعمال می‌کند:
- حداقل ۱۰۰ پست تأییدشدهٔ انسانی در کل (`XGPEDIA_AUTO_PUBLISH_MIN_POSTS`)
- حداقل ۳۰ تصمیم انسانی برای همان نوع کارت (`XGPEDIA_AUTO_PUBLISH_MIN_CARD_POSTS`)
- نرخ تأیید انسانی ≥ ۹۵٪
- حد پایین Wilson 95% ≥ ۰٫۹۰ (`XGPEDIA_AUTO_PUBLISH_MIN_WILSON`)
- میانگین ویرایش ≤ ۰٫۲۵
- محدودیت فاز اول به کارت‌های تماماً داده‌محور (`standings`, `matchday_results`, `top_scorers`, `form_power`)
"""
from __future__ import annotations

import math
import os
from typing import Any

from src.xgpedia.core.metrics_learner import (
    DATA_DRIVEN_AUTO_PUBLISH_ALLOWLIST,
    summarize_post_metrics,
    wilson_lower_bound,
)


def _env_int(name: str, default: int, *, min_floor: int | None = None) -> int:
    raw = (os.getenv(name) or "").strip()
    floor = default if min_floor is None else min_floor
    if not raw:
        return default
    try:
        val = int(raw)
    except ValueError:
        return default
    return max(floor, val)


def _env_float(name: str, default: float, *, min_floor: float | None = None, max_ceil: float = 0.9999) -> float:
    raw = (os.getenv(name) or "").strip()
    floor = default if min_floor is None else min_floor
    if not raw:
        return default
    try:
        val = float(raw)
    except ValueError:
        return default
    if not math.isfinite(val):
        return default
    return min(max_ceil, max(floor, val))


def is_gate_bypassed() -> bool:
    """در صورت تنظیم صریح `XGPEDIA_AUTO_PUBLISH_GATE=off` توسط مالک، گیت غیرفعال می‌شود."""
    return (os.getenv("XGPEDIA_AUTO_PUBLISH_GATE") or "on").strip().lower() in {"off", "0", "false", "disabled"}


def evaluate_auto_publish_gate(
    card_type: str,
    *,
    min_total_approved: int | None = None,
    min_card_samples: int | None = None,
    min_approval_rate: float = 0.95,
    min_wilson_lb: float | None = None,
    max_avg_edits: float = 0.25,
    allowlist: frozenset[str] | None = None,
    summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """بررسی مجوز انتشار خودکار برای یک نوع کارت مشخص."""
    ct = (card_type or "").strip().lower()
    req_total = min_total_approved if min_total_approved is not None else _env_int("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", 100)
    req_card = min_card_samples if min_card_samples is not None else _env_int("XGPEDIA_AUTO_PUBLISH_MIN_CARD_POSTS", 30)
    req_wilson = min_wilson_lb if min_wilson_lb is not None else _env_float("XGPEDIA_AUTO_PUBLISH_MIN_WILSON", 0.90)
    allowed_cards = allowlist if allowlist is not None else DATA_DRIVEN_AUTO_PUBLISH_ALLOWLIST

    if is_gate_bypassed():
        return {
            "allowed": True,
            "bypassed": True,
            "card_type": ct,
            "reasons": [],
            "reason_fa": "دروازهٔ انتشار خودکار با XGPEDIA_AUTO_PUBLISH_GATE=off غیرفعال است.",
            "stats": {},
        }

    s = summary if summary is not None else summarize_post_metrics()
    total_approved = int(s.get("approved") or 0)
    by_card = s.get("by_card") or {}
    cst = by_card.get(ct) or {"total": 0, "approved": 0, "approval_rate": 0.0, "avg_edits": 0.0, "wilson_lb": 0.0}
    card_total = int(cst.get("total") or 0)
    card_approved = int(cst.get("approved") or 0)
    card_rate = float(cst.get("approval_rate") or 0.0)
    card_edits = float(cst.get("avg_edits") or 0.0)
    card_wlb = float(cst.get("wilson_lb") if "wilson_lb" in cst else wilson_lower_bound(card_approved, card_total))

    reasons: list[str] = []
    if ct not in allowed_cards:
        reasons.append(
            f"کارت «{ct}» فعلاً در فهرست مجاز فاز اول نیست (فقط کارت‌های داده‌محور: {', '.join(sorted(allowed_cards))})."
        )
    if total_approved < req_total:
        reasons.append(f"تعداد کل پست‌های تأییدشدهٔ انسانی {total_approved}/{req_total} است (حداقل {req_total} لازم است).")
    if card_total < req_card:
        reasons.append(f"نمونه‌های انسانی کارت «{ct}» برابر {card_total}/{req_card} است.")
    if card_total > 0 and card_rate < min_approval_rate:
        reasons.append(f"نرخ تأیید «{ct}» برابر {card_rate * 100:.1f}% است (حداقل {min_approval_rate * 100:.0f}% لازم است).")
    if card_total > 0 and card_wlb < req_wilson:
        reasons.append(f"حد پایین Wilson 95% برابر {card_wlb:.2f} است (حداقل {req_wilson:.2f} لازم است).")
    if card_total > 0 and card_edits > max_avg_edits:
        reasons.append(f"میانگین ویرایش {card_edits:.2f} از سقف {max_avg_edits:.2f} بیشتر است.")

    allowed = len(reasons) == 0
    reason_fa = "مجاز به انتشار خودکار ✅" if allowed else "انتشار خودکار قفل است: " + " | ".join(reasons)
    return {
        "allowed": allowed,
        "bypassed": False,
        "card_type": ct,
        "reasons": reasons,
        "reason_fa": reason_fa,
        "stats": {
            "total_approved": total_approved,
            "required_total_approved": req_total,
            "card_total": card_total,
            "required_card_samples": req_card,
            "card_approval_rate": card_rate,
            "card_wilson_lb": round(card_wlb, 4),
            "card_avg_edits": card_edits,
        },
    }


def format_beta100_progress_bar(summary: dict[str, Any] | None = None, *, width: int = 10) -> str:
    """پیشنهاد ۳۱: نوار پیشرفت گرافیکی بتای ۱۰۰ پست و وضعیت آماده شدن ۴ کارت داده‌محور."""
    s = summary if summary is not None else summarize_post_metrics()
    approved = int(s.get("approved") or 0)
    target = _env_int("XGPEDIA_AUTO_PUBLISH_MIN_POSTS", 100)
    pct = min(100, int(round((approved / max(1, target)) * 100)))
    filled = min(width, int(round((approved / max(1, target)) * width)))
    bar = ("█" * filled) + ("░" * (width - filled))
    rem = max(0, target - approved)
    by_card = s.get("by_card") or {}
    card_req = _env_int("XGPEDIA_AUTO_PUBLISH_MIN_CARD_POSTS", 30)
    card_parts = []
    for ct in sorted(DATA_DRIVEN_AUTO_PUBLISH_ALLOWLIST):
        st = by_card.get(ct) or {}
        cnt = int(st.get("total") or 0)
        card_parts.append(f"{ct}:{min(cnt, card_req)}/{card_req}")
    line1 = f"[{bar}] <b>{min(approved, target)}/{target}</b> ({pct}%) · باقی‌مانده: <b>{rem}</b> پست"
    line2 = "   کارت‌های فاز اول: " + " | ".join(card_parts)
    return line1 + "\n" + line2
