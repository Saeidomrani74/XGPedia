"""هستهٔ مشترک ربات ادمین (ARCH-03) — ماژول برگ؛ چیزی از `telegram_bot` را هنگام import نمی‌خواهد.

استودیوها برای decoratorهای سطح ماژول به `router` نیاز دارند؛ گرفتن آن از
`telegram_bot` چرخهٔ import می‌ساخت. گارد ادمین همچنان در `telegram_bot` ثبت می‌شود.
"""
from __future__ import annotations

import logging
from typing import TYPE_CHECKING

from aiogram import Router
from aiogram.types import CallbackQuery

if TYPE_CHECKING:
    from aiogram import Bot
    from aiogram.types import Message

    from src.xgpedia import today_workflow as tw

router = Router()
log = logging.getLogger("xgpedia.bot")


async def _safe_cb_answer(
    cb: CallbackQuery, text: str | None = None, *, show_alert: bool = False
) -> None:
    """پاسخ امن به CallbackQuery — در صورت انقضای کوئری (query is too old) هندلر کرش نمی‌کند."""
    try:
        if text is None:
            await cb.answer(show_alert=show_alert)
        else:
            await cb.answer(text, show_alert=show_alert)
    except Exception as e:
        log.debug("cb.answer ignored (%s): %s", type(e).__name__, e)


async def _send_post_preview(
    bot: Bot,
    admin_id: int,
    res: tw.PostGenerationResult,
    wait_msg: Message,
    note: str = "",
) -> None:
    """واسط استودیوها؛ پیاده‌سازی در `telegram_bot` می‌ماند و هنگام فراخوانی خوانده می‌شود."""
    from src.xgpedia.publishers import telegram_bot

    await telegram_bot._send_post_preview(bot, admin_id, res, wait_msg, note=note)
