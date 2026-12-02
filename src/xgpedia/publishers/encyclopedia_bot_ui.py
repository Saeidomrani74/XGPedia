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

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.xgpedia.editorial.football_encyclopedia import (
    dismiss_pending_calque,
    get_encyclopedia_stats,
    list_pending_calques,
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
    pending = list_pending_calques()[:5]
    kb = None
    if pending:
        lines.append("")
        lines.append(f"🕒 <b>صف بررسی خودکار ({len(pending)} مورد):</b>")
        rows = []
        for idx, term in enumerate(pending):
            sug = term.replace("بی-", "بدون ").replace("-", "")
            lines.append(f"  {idx + 1}. <code>{html.escape(term)}</code> ← <b>{html.escape(sug)}</b>")
            rows.append([
                InlineKeyboardButton(text=f"✅ تأیید {idx + 1}", callback_data=f"enc:ok:{idx}"),
                InlineKeyboardButton(text=f"🗑 رد {idx + 1}", callback_data=f"enc:rm:{idx}"),
            ])
        kb = InlineKeyboardMarkup(inline_keyboard=rows)
    lines.append("")
    lines.append("💡 برای افزودن قانون جدید: <code>/teach اشتباه => درست</code>")
    await message.answer("\n".join(lines), parse_mode="HTML", reply_markup=kb)


@encyclopedia_router.callback_query(F.data.startswith("enc:ok:") | F.data.startswith("enc:rm:"))
async def cb_glossary_pending_action(cb: CallbackQuery) -> None:
    parts = (cb.data or "").split(":")
    action = parts[1] if len(parts) > 1 else ""
    try:
        idx = int(parts[2])
    except (IndexError, ValueError):
        await cb.answer("داده نامعتبر است.", show_alert=True)
        return
    pending = list_pending_calques()
    if idx < 0 or idx >= len(pending):
        await cb.answer("این مورد قبلاً بررسی شده است.")
        return
    term = pending[idx]
    if action == "ok":
        sug = term.replace("بی-", "بدون ").replace("-", "")
        _, msg = await asyncio.to_thread(learn_encyclopedia_rule, term, sug, category="forbidden_calques")
        await cb.answer("ثبت شد ✅")
        if cb.message:
            await cb.message.answer(f"✅ {html.escape(msg)}", parse_mode="HTML")
    else:
        await asyncio.to_thread(dismiss_pending_calque, term)
        await cb.answer("حذف شد 🗑")
