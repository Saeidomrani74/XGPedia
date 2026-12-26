"""پنل تعاملی استودیو ویدیو XGPedia در ربات تلگرام (`/video` — v0.99.1).

امکانات مستقیم داخل تلگرام (تمام `callback_data`ها ≤ ۴۸ بایت):
  - مرور ۵ بخش مجزای استودیو و ۱۲ قالب آمادهٔ ویدیو
  - انتخاب سبک موزیک طبل حماسی (`epic_taiko` / `stadium_war_drums` / `hype_phonk_drums` / `cinematic_climax`)
  - انتخاب نسبت تصویر (`9:16` ریلز و شورتس / `4:5` فید / `16:9` یوتیوب)
  - ساخت و ارسال فوری ویدیو برای بازبینی، تأیید، ویرایش یا رد
  - نمایش وضعیت کلیدهای رایگان ویدیوی هوش مصنوعی (`AI Video Status`)
"""
from __future__ import annotations

import html
import logging
from pathlib import Path

from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup, Message

from src.xgpedia.media.ai_video_providers import format_ai_video_status_fa
from src.xgpedia.media.epic_drums_synth import MUSIC_STYLES
from src.xgpedia.media.video_studio import (
    SECTION_BY_ID,
    TEMPLATE_BY_ID,
    VIDEO_SECTIONS,
    VIDEO_TEMPLATES,
    render_studio_template_async,
)

log = logging.getLogger(__name__)

video_studio_router = Router(name="video_studio_router")

# تنظیمات انتخاب‌شدهٔ هر ادمین در نشست فعلی: user_id -> {"music": str, "aspect": str}
_USER_PREFS: dict[int, dict[str, str]] = {}

_MUSIC_CYCLE: tuple[str, ...] = tuple(MUSIC_STYLES.keys())
_ASPECT_CYCLE: tuple[str, ...] = ("9:16", "4:5", "16:9")


def _get_prefs(user_id: int) -> dict[str, str]:
    st = _USER_PREFS.get(user_id)
    if st is None:
        st = {"music": "trailer_sub_boom", "aspect": "9:16", "live": "on"}
        _USER_PREFS[user_id] = st
    return st


def _next_opt(cur: str, opts: tuple[str, ...]) -> str:
    try:
        return opts[(opts.index(cur) + 1) % len(opts)]
    except ValueError:
        return opts[0]


async def _safe_edit(msg: Message | None, text: str, kb: InlineKeyboardMarkup) -> None:
    if msg is None:
        return
    try:
        await msg.edit_text(text, reply_markup=kb, parse_mode="HTML")
    except Exception as exc:
        if "message is not modified" in str(exc).lower():
            return
        raise


def render_video_studio_home(user_id: int = 0) -> tuple[str, InlineKeyboardMarkup]:
    prefs = _get_prefs(user_id)
    m_lbl = MUSIC_STYLES.get(prefs["music"], {}).get("name_fa", prefs["music"])
    text = (
        "🎬 <b>استودیو ویدیو XGPedia v2</b>\n"
        "تولید ویدیوهای پرضرب (طبل حماسی) با کات روی هر ضرب و کلاژ اسلوموشن در ضرب آخر:\n\n"
        f"🥁 <b>موزیک فعلی:</b> {html.escape(str(m_lbl))}\n"
        f"📐 <b>فرمت فعلی:</b> <code>{html.escape(prefs['aspect'])}</code>\n"
        f"📡 <b>دادهٔ زندهٔ روز:</b> {'روشن ✅' if prefs.get('live', 'on') == 'on' else 'خاموش (حالت نمونه)'}\n\n"
        "یکی از ۵ بخش زیر را انتخاب کن تا قالب‌هایش را ببینی و همان لحظه تست بگیری:"
    )
    rows: list[list[InlineKeyboardButton]] = []
    for sec in VIDEO_SECTIONS:
        cnt = sum(1 for t in VIDEO_TEMPLATES if t.section_id == sec.id)
        rows.append([
            InlineKeyboardButton(
                text=f"{sec.icon} {sec.title_fa} ({cnt} قالب)",
                callback_data=f"vs:sec:{sec.id}",
            )
        ])
    rows.append([
        InlineKeyboardButton(text="🥁 تغییر سبک طبل", callback_data="vs:cyc:music"),
        InlineKeyboardButton(text=f"📐 فرمت ({prefs['aspect']})", callback_data="vs:cyc:aspect"),
    ])
    rows.append([
        InlineKeyboardButton(text=f"📡 دادهٔ زنده: {'روشن' if prefs.get('live', 'on') == 'on' else 'خاموش'}", callback_data="vs:cyc:live"),
        InlineKeyboardButton(text="🤖 وضعیت APIهای AI", callback_data="vs:ai"),
    ])
    return text, InlineKeyboardMarkup(inline_keyboard=rows)


def render_video_section_view(section_id: str, user_id: int = 0) -> tuple[str, InlineKeyboardMarkup]:
    sec = SECTION_BY_ID.get(section_id)
    if sec is None:
        return render_video_studio_home(user_id)
    prefs = _get_prefs(user_id)
    m_lbl = MUSIC_STYLES.get(prefs["music"], {}).get("name_fa", prefs["music"])
    tpls = [t for t in VIDEO_TEMPLATES if t.section_id == section_id]
    lines = [
        f"{sec.icon} <b>{html.escape(sec.title_fa)}</b>",
        f"<i>{html.escape(sec.desc_fa)}</i>",
        "",
        f"🥁 موزیک: {html.escape(str(m_lbl))} | 📐 فرمت: <code>{html.escape(prefs['aspect'])}</code>",
        "",
    ]
    rows: list[list[InlineKeyboardButton]] = []
    for t in tpls:
        lines.append(f"• <b>{html.escape(t.title_fa)}</b>: {html.escape(t.desc_fa)}")
        rows.append([
            InlineKeyboardButton(text=f"🎬 ساخت فوری: {t.short_fa}", callback_data=f"vs:run:{t.id}"),
        ])
    rows.append([
        InlineKeyboardButton(text="🥁 تغییر موزیک", callback_data=f"vs:scyc:m:{section_id}"),
        InlineKeyboardButton(text="📐 تغییر فرمت", callback_data=f"vs:scyc:a:{section_id}"),
    ])
    rows.append([InlineKeyboardButton(text="⬅️ بازگشت به استودیو ویدیو", callback_data="vs:home")])
    return "\n".join(lines), InlineKeyboardMarkup(inline_keyboard=rows)


@video_studio_router.message(Command("video", "videostudio"))
async def cmd_video_studio(message: Message) -> None:
    uid = message.from_user.id if message.from_user else 0
    text, kb = render_video_studio_home(uid)
    await message.answer(text, reply_markup=kb, parse_mode="HTML")


@video_studio_router.callback_query(F.data == "vs:home")
async def cb_vs_home(cb: CallbackQuery) -> None:
    uid = cb.from_user.id if cb.from_user else 0
    text, kb = render_video_studio_home(uid)
    await cb.answer()
    await _safe_edit(cb.message, text, kb)


@video_studio_router.callback_query(F.data == "vs:ai")
async def cb_vs_ai_status(cb: CallbackQuery) -> None:
    await cb.answer()
    kb = InlineKeyboardMarkup(inline_keyboard=[[InlineKeyboardButton(text="⬅️ بازگشت به استودیو ویدیو", callback_data="vs:home")]])
    await _safe_edit(cb.message, format_ai_video_status_fa(), kb)


@video_studio_router.callback_query(F.data.startswith("vs:cyc:"))
async def cb_vs_cycle_home(cb: CallbackQuery) -> None:
    uid = cb.from_user.id if cb.from_user else 0
    prefs = _get_prefs(uid)
    which = (cb.data or "").split(":")[-1]
    if which == "music":
        prefs["music"] = _next_opt(prefs["music"], _MUSIC_CYCLE)
    elif which == "aspect":
        prefs["aspect"] = _next_opt(prefs["aspect"], _ASPECT_CYCLE)
    elif which == "live":
        prefs["live"] = "off" if prefs.get("live", "on") == "on" else "on"
    text, kb = render_video_studio_home(uid)
    await cb.answer("تنظیمات به‌روزرسانی شد ✅")
    await _safe_edit(cb.message, text, kb)


@video_studio_router.callback_query(F.data.startswith("vs:scyc:"))
async def cb_vs_cycle_section(cb: CallbackQuery) -> None:
    uid = cb.from_user.id if cb.from_user else 0
    prefs = _get_prefs(uid)
    parts = (cb.data or "").split(":")
    if len(parts) >= 4:
        mode, sec_id = parts[2], parts[3]
        if mode == "m":
            prefs["music"] = _next_opt(prefs["music"], _MUSIC_CYCLE)
        elif mode == "a":
            prefs["aspect"] = _next_opt(prefs["aspect"], _ASPECT_CYCLE)
        text, kb = render_video_section_view(sec_id, uid)
        await cb.answer("به‌روزرسانی شد ✅")
        if cb.message:
            await cb.message.edit_text(text, reply_markup=kb, parse_mode="HTML")


@video_studio_router.callback_query(F.data.startswith("vs:sec:"))
async def cb_vs_section(cb: CallbackQuery) -> None:
    uid = cb.from_user.id if cb.from_user else 0
    sec_id = (cb.data or "").split(":", 2)[-1]
    text, kb = render_video_section_view(sec_id, uid)
    await cb.answer()
    await _safe_edit(cb.message, text, kb)


@video_studio_router.callback_query(F.data.startswith("vs:run:") | F.data.startswith("vs:rerun:"))
async def cb_vs_run_template(cb: CallbackQuery) -> None:
    uid = cb.from_user.id if cb.from_user else 0
    prefs = _get_prefs(uid)
    raw_cb = cb.data or ""
    if raw_cb.startswith("vs:rerun:"):
        prefs["music"] = _next_opt(prefs["music"], _MUSIC_CYCLE)
    tpl_id = raw_cb.split(":", 2)[-1]
    tpl = TEMPLATE_BY_ID.get(tpl_id)
    if tpl is None:
        await cb.answer("قالب پیدا نشد.", show_alert=True)
        return
    await cb.answer("⏳ در حال ساخت ویدیو با موزیک طبل حماسی...")
    if cb.message:
        status_msg = await cb.message.answer(
            f"🎬 در حال رندر <b>{html.escape(tpl.title_fa)}</b>...\n"
            f"🥁 موزیک: <code>{html.escape(prefs['music'])}</code> | 📐 فرمت: <code>{html.escape(prefs['aspect'])}</code>",
            parse_mode="HTML",
        )
        res = await render_studio_template_async(
            tpl_id,
            music_style=prefs["music"],
            aspect=prefs["aspect"],
            engine="auto",
            use_live_data=(prefs.get("live", "on") == "on"),
        )
        if not res.ok or not res.video_path or not Path(res.video_path).exists():
            await status_msg.edit_text(f"❌ خطا در ساخت ویدیو: {html.escape(res.error[:240])}", parse_mode="HTML")
            return

        caption = (
            f"🎬 <b>{html.escape(tpl.title_fa)}</b>\n"
            f"🥁 {html.escape(prefs['music'])} | 📐 {html.escape(res.aspect)} | ⏱ {res.duration_sec:.1f}s\n"
            f"⚡ {res.beat_count} ضرب کات + ضرب آخر اسلوموشن در {res.drop_time:.1f}s\n"
            f"⚙️ موتور: <code>{html.escape(res.engine)}</code>"
        )
        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="🔄 ساخت دوباره با موزیک دیگر", callback_data=f"vs:rerun:{tpl_id}"),
                InlineKeyboardButton(text="⬅️ منوی استودیو", callback_data="vs:home"),
            ]
        ])
        await cb.message.answer_video(
            video=FSInputFile(str(res.video_path)),
            caption=caption,
            reply_markup=kb,
            parse_mode="HTML",
        )
        try:
            await status_msg.delete()
        except Exception:
            pass
