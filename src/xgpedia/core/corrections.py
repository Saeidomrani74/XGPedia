"""گردش‌کار ثبت و قالب‌بندی اصلاحیهٔ پست‌های منتشرشده (`Corrections Workflow` — v0.83.1)."""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from src.xgpedia import db as db_mod


def build_correction_notice_fa(
    post_id: int,
    reason_fa: str,
    *,
    old_value: str | None = None,
    new_value: str | None = None,
) -> str:
    """تولید متن شفاف و استاندارد فارسی برای انتشار به‌عنوان Reply یا پاورقی اصلاحیه در تلگرام (≤۱۰۲۴ کاراکتر)."""
    reason = str(reason_fa or "").strip() or "به‌روزرسانی آمار رسمی منبع"
    lines = [
        f"🛠 <b>اصلاحیهٔ رسمی XGPedia (پست #{post_id})</b>",
        f"• شرح اصلاح: {reason}",
    ]
    if old_value is not None and new_value is not None:
        lines.append(f"• مقدار قبلی: <code>{old_value}</code> ← مقدار اصلاح‌شده: <code>{new_value}</code>")
    elif new_value is not None:
        lines.append(f"• مقدار اصلاح‌شده: <code>{new_value}</code>")
    lines.append("")
    lines.append("شفافیت و صحت داده اولویت اول ماست. @XGPedia #اصلاحیه")
    text = "\n".join(lines)
    return text[:1020] + "…" if len(text) > 1024 else text


def record_post_correction(
    post_id: int,
    reason_fa: str,
    *,
    admin_id: int = 0,
    old_value: str | None = None,
    new_value: str | None = None,
) -> dict[str, Any]:
    """ثبت اصلاحیه در جدول `moderation_logs` با `action='correction'` و بازگرداندن متن آمادهٔ انتشار."""
    now = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    note = str(reason_fa or "").strip()
    if old_value is not None or new_value is not None:
        note = f"{note} | old={old_value} -> new={new_value}".strip(" |")

    with db_mod.db() as conn:
        row = conn.execute("SELECT post_id FROM posts WHERE post_id = ?", (int(post_id),)).fetchone()
        if row is None:
            raise KeyError(f"post {post_id} not found in DB")
        action_val = f"correction: {note}"[:240]
        conn.execute(
            "INSERT INTO moderation_logs (post_id, admin_user_id, action, created_at) VALUES (?, ?, ?, ?)",
            (int(post_id), int(admin_id), action_val, now),
        )

    notice = build_correction_notice_fa(
        int(post_id),
        reason_fa,
        old_value=old_value,
        new_value=new_value,
    )
    return {
        "post_id": int(post_id),
        "recorded_at": now,
        "note": note,
        "notice_fa": notice,
    }
