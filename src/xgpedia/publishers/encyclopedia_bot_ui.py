"""رابط کاربری آموزش زندهٔ دایره‌المعارف فوتبال فارسی در ربات تلگرام (`/teach` و `/glossary` — v0.99.7).

مثال‌های دستور مستقیم به فارسی در تلگرام:
  - `/teach پاس‌گذاری اشتباهه پاس‌کاری درسته`
  - `/teach به جای مچ‌سیتی بنویس منچسترسیتی`
  - `/teach تسویه => تمام‌کنندگی`
  - `/glossary` (نمایش آمار دایره‌المعارف و آخرین اصلاحات ثبت‌شده)
"""
from __future__ import annotations

import asyncio
import html

from aiogram import Router
from aiogram.filters import Command
from aiogram.types import Message

from src.xgpedia.editorial.football_encyclopedia import (
    get_encyclopedia_stats,
    learn_encyclopedia_rule,
    load_encyclopedia,
    parse_persian_correction_instruction,
)

encyclopedia_router = Router(name="encyclopedia_router")


@encyclopedia_router.message(Command("teach", "fixterm"))
async def cmd_teach_encyclopedia(message: Message) -> None:
    raw = (message.text or "").strip()
    parts = raw.split(maxsplit=1)
    body = parts[1].strip() if len(parts) > 1 else ""
    if not body:
        await message.answer(
            "📚 <b>آموزش مستقیم به دایره‌المعارف فارسی XGPedia</b>\n\n"
            "با هر یک از الگوهای زیر اصطلاح یا نام را اصلاح کن تا برای همیشه در <code>football_encyclopedia_fa.json</code> ذخیره شود:\n"
            "• <code>/teach پاس‌گذاری اشتباهه پاس‌کاری درسته</code>\n"
            "• <code>/teach به جای مچ‌سیتی بنویس منچسترسیتی</code>\n"
            "• <code>/teach تسویه => تمام‌کنندگی</code>",
            parse_mode="HTML",
        )
        return

    pairs = parse_persian_correction_instruction(body)
    if not pairs:
        await message.answer(
            "⚠️ الگوی اصلاح تشخیص داده نشد. از یکی از این قالب‌ها استفاده کن:\n"
            "<code>/teach اشتباه => درست</code>\n"
            "یا: <code>/teach به جای ... بنویس ...</code>",
            parse_mode="HTML",
        )
        return

    lines: list[str] = ["📚 <b>نتیجهٔ به‌روزرسانی دایره‌المعارف:</b>"]
    for wrong, right, cat in pairs:
        ok, msg = await asyncio.to_thread(learn_encyclopedia_rule, wrong, right, category=cat)
        icon = "✅" if ok else "ℹ️"
        lines.append(f"{icon} {html.escape(msg)}")
    await message.answer("\n".join(lines), parse_mode="HTML")


@encyclopedia_router.message(Command("glossary", "enc"))
async def cmd_glossary_status(message: Message) -> None:
    st = get_encyclopedia_stats()
    enc = load_encyclopedia()
    recent = list((enc.get("forbidden_calques") or {}).items())[-6:]
    lines = [
        "📖 <b>وضعیت دایره‌المعارف فوتبال فارسی XGPedia</b>",
        f"• اصطلاحات تاکتیکی استاندارد: <b>{st['tactical_terms']}</b>",
        f"• اصلاحات خودکار ترجمه (Calques): <b>{st['forbidden_calques']}</b>",
        f"• اصلاح نام باشگاه‌ها: <b>{st['club_name_fixes']}</b>",
        f"• اصلاح نام بازیکنان: <b>{st['player_name_fixes']}</b>",
        "",
        "<b>آخرین قوانین فعال:</b>",
    ]
    for w, r in recent:
        lines.append(f"• <code>{html.escape(w)}</code> ← <b>{html.escape(r)}</b>")
    lines.append("")
    lines.append("💡 برای افزودن قانون جدید: <code>/teach اشتباه => درست</code>")
    await message.answer("\n".join(lines), parse_mode="HTML")
