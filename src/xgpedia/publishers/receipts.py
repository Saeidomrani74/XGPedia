"""رسید و قرنطینهٔ انتشار (DATA-05B / U6).

پیش از هر ارسال یک رسید ``sending`` ثبت می‌شود. نتیجه:
- ارسال تأیید شد → ``sent``
- تلگرام صریحاً رد کرد → ``failed`` (تلاش دوباره مجاز)
- هر چیز دیگر (timeout، قطع شبکه، خطای سرور، لغو یا کرش) → ``unknown`` یا همان ``sending``:
  معلوم نیست پیام رسیده؛ تا تصمیم اپراتور دوباره ارسال نمی‌شود.

فقط با ``XGPEDIA_PUBLISH_QUARANTINE=1`` فعال است.
"""
from __future__ import annotations

import os
from datetime import datetime, timezone

from src.xgpedia import db as db_mod
from src.xgpedia.core.redact import redact_secrets

CHANNELS = ("telegram", "telegram_reel")
_OPEN = ("sending", "unknown")
# پاسخ صریح «نپذیرفتم»؛ با نام تا وابستگی به aiogram لازم نباشد
_DEFINITE_REJECTIONS = frozenset({
    "TelegramBadRequest", "TelegramForbiddenError", "TelegramUnauthorizedError", "TelegramNotFound",
    "TelegramRetryAfter", "TelegramEntityTooLarge", "TelegramConflictError", "TelegramMigrateToChat",
    "FileNotFoundError",
})


class QuarantinedPublish(ValueError):
    """ارسال متوقف شد چون نتیجهٔ تلاش قبلی معلوم نیست یا قبلاً ارسال شده است."""


def enabled() -> bool:
    return (os.getenv("XGPEDIA_PUBLISH_QUARANTINE") or "0").strip().lower() in {"1", "true", "yes", "on"}


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def begin(channel: str, item_id: object) -> None:
    if not enabled():
        return
    key = (channel, str(item_id))
    with db_mod.db(immediate=True) as conn:
        row = conn.execute("SELECT state FROM publish_receipts WHERE channel=? AND item_id=?", key).fetchone()
        if row and row["state"] != "failed":
            if row["state"] == "sent":
                raise QuarantinedPublish(f"{channel} {item_id}: قبلاً ارسال شده است (رسید ثبت‌شده).")
            raise QuarantinedPublish(
                f"{channel} {item_id}: نتیجهٔ ارسال قبلی معلوم نیست. کانال را ببینید و با "
                f"«python run.py publish-quarantine --resolve sent|retry --channel {channel} --id {item_id}» تعیین تکلیف کنید."
            )
        conn.execute(
            "INSERT OR REPLACE INTO publish_receipts (channel, item_id, state, message_id, detail, updated_at)"
            " VALUES (?,?, 'sending', '', '', ?)",
            (*key, _now()),
        )


def _set(channel: str, item_id: object, state: str, *, message_id: str = "", detail: str = "") -> None:
    with db_mod.db() as conn:
        conn.execute(
            "UPDATE publish_receipts SET state=?, message_id=?, detail=?, updated_at=? WHERE channel=? AND item_id=?",
            (state, message_id, redact_secrets(detail)[:500], _now(), channel, str(item_id)),
        )


def mark_sent(channel: str, item_id: object, message_id: str = "") -> None:
    if enabled():
        _set(channel, item_id, "sent", message_id=message_id)


def mark_failed(channel: str, item_id: object, exc: BaseException) -> None:
    if enabled():
        state = "failed" if type(exc).__name__ in _DEFINITE_REJECTIONS else "unknown"
        _set(channel, item_id, state, detail=f"{type(exc).__name__}: {exc}")


def list_quarantined() -> list[dict]:
    with db_mod.db() as conn:
        rows = conn.execute(
            "SELECT * FROM publish_receipts WHERE state IN (?,?) ORDER BY updated_at", _OPEN
        ).fetchall()
    return [dict(r) for r in rows]


def resolve(channel: str, item_id: object, *, sent: bool, message_id: str = "") -> bool:
    """تصمیم اپراتور؛ مستقل از کلید فعال‌سازی. ``False`` یعنی رسیدی برای این مورد نبود."""
    key = (channel, str(item_id))
    with db_mod.db() as conn:
        if sent:
            cur = conn.execute(
                "UPDATE publish_receipts SET state='sent', message_id=?, updated_at=? WHERE channel=? AND item_id=?",
                (message_id, _now(), *key),
            )
        else:
            cur = conn.execute("DELETE FROM publish_receipts WHERE channel=? AND item_id=?", key)
        return cur.rowcount == 1
