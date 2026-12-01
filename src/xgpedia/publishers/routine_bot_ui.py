"""رابط کاربری اینلاین مدیریت روتین‌های خودکار در ربات تلگرام XGPedia (`v0.94.0`).

امکانات قابل استفاده مستقیم داخل تلگرام (با کلید `/routines` یا دکمهٔ «📅 روتین‌های خودکار» در پنل اصلی):
  • مشاهده تفکیک‌شده در ۴ افق: روزانه، هفتگی، ماهانه/وقفه و رویدادمحور
  • تغییر الگوی هفته (۱ بازی لیگ / ۲ بازی لیگ / لیگ+جام حذفی / لیگ+اروپا) و حالت ماه (عادی / وقفه ملی / نیم‌فصل)
  • فعال/غیرفعال‌سازی تک‌تک روتین‌ها، تغییر فرمت (`4:5`/`9:16`/`16:9`)، تغییر لحن، تغییر حالت انتشار خودکار
  • ویرایش ساعت/زمان (`09:30`، `T-120m`، `HT`، `FT+15m`) و الگوی تکرار (`daily`، `weekly:mon`، `matchday`)
  • افزودن روتین جدید با فرمت سادهٔ یک‌خطی و حذف ایمن با تأیید دومرحله‌ای
  • بازنشانی به لیست پیش‌فرض پروژه

نکته فنی: تمام `callback_data`ها کوتاه‌تر از ۴۵ بایت طراحی شده‌اند تا محدودیت ۶۴ بایتی تلگرام همیشه رعایت شود.
"""
from __future__ import annotations

import html
from pathlib import Path
from typing import Any

from src.xgpedia.core import routine_manager as rm
from src.xgpedia.core import routine_runner as rr

# وضعیت انتظار ورودی متنی برای ادمین‌ها: user_id -> {"action": "edit_time"|"edit_repeat"|"add", "rid": str}
AWAITING_ROUTINE_INPUT: dict[int, dict[str, str]] = {}

_HORIZON_SHORT: dict[str, str] = {
    "daily": "☀️ روزانه",
    "weekly": "📆 هفتگی",
    "monthly": "🗓 ماهانه/وقفه",
    "event": "⚡ رویدادمحور",
}


def _truncate_html_lines(text: str, max_chars: int = 3800) -> str:
    """برش امن متن HTML تلگرام صرفاً در مرز خطوط تا هیچ تگ `<b>`/`<code>` نیمه‌کاره نماند."""
    if len(text) <= max_chars:
        return text
    lines = text.splitlines()
    kept: list[str] = []
    used = 0
    budget = max(400, max_chars - 120)
    for idx, line in enumerate(lines):
        add_len = len(line) + (1 if kept else 0)
        if used + add_len > budget:
            remaining = len(lines) - idx
            if remaining > 0:
                kept.append(f"\n<i>… و {remaining} خط دیگر (فهرست کامل در CLI با <code>--plan-today</code>)</i>")
            break
        kept.append(line)
        used += add_len
    return "\n".join(kept)


def _next_in_cycle(current: str, options: tuple[str, ...]) -> str:
    try:
        idx = options.index(current)
        return options[(idx + 1) % len(options)]
    except ValueError:
        return options[0]


def render_routines_home(db_path: Path | None = None) -> tuple[str, list[list[dict[str, str]]]]:
    mode = rm.get_calendar_mode(db_path=db_path)
    all_r = rm.list_routines(db_path=db_path)
    active_r = rm.resolve_active_routines(db_path=db_path)
    counts = {h: sum(1 for r in all_r if r["horizon"] == h) for h in rm.VALID_HORIZONS}
    en_counts = {h: sum(1 for r in all_r if r["horizon"] == h and r["enabled"]) for h in rm.VALID_HORIZONS}

    wp_lbl = rm.WEEK_PATTERN_LABELS_FA.get(mode["week_pattern"], mode["week_pattern"])
    mm_lbl = rm.MONTH_MODE_LABELS_FA.get(mode["month_mode"], mode["month_mode"])

    eng_on = rr.is_engine_enabled(db_path=db_path)
    eng_lbl = "🟢 روشن (اجرای زنده فعال)" if eng_on else "🔴 خاموش (متوقف)"
    prof = rm.get_routine_profile(db_path=db_path)
    prof_lbl = rm.PROFILE_LABELS_FA.get(prof, prof)
    prof_btn = (
        "🧭 بازگشت به پروفایل استاندارد (۳۲ روتین)"
        if prof == "turbo_busy"
        else "🚀 فعال‌سازی پروفایل فوق‌فشرده (۵۰ روتین)"
    )

    text = (
        "📅 <b>مدیریت روتین‌های خودکارسازی XGPedia</b>\n\n"
        f"⚙️ <b>موتور اجرای زنده:</b> {eng_lbl}\n"
        f"🚀 <b>پروفایل فعال:</b> {html.escape(prof_lbl)}\n"
        f"🧭 <b>الگوی هفته فعال:</b> {html.escape(wp_lbl)}\n"
        f"🗓 <b>حالت ماه فعال:</b> {html.escape(mm_lbl)}\n"
        f"⚡ <b>روتین‌های آمادهٔ اجرا در حالت فعلی:</b> {len(active_r)} از {len(all_r)}\n\n"
        "بخش مورد نظر را برای مشاهده، اجرا، ویرایش، افزودن یا حذف انتخاب کنید:"
    )
    rows: list[list[dict[str, str]]] = [
        [
            {"text": "📋 برنامه امروز و اجرای زنده", "callback_data": "rt:today"},
            {"text": "🟢 موتور: روشن" if eng_on else "🔴 موتور: خاموش", "callback_data": "rt:eng"},
        ],
        [
            {"text": f"☀️ روزانه ({en_counts['daily']}/{counts['daily']})", "callback_data": "rt:h:daily:0"},
            {"text": f"📆 هفتگی ({en_counts['weekly']}/{counts['weekly']})", "callback_data": "rt:h:weekly:0"},
        ],
        [
            {"text": f"🗓 ماهانه/وقفه ({en_counts['monthly']}/{counts['monthly']})", "callback_data": "rt:h:monthly:0"},
            {"text": f"⚡ رویدادمحور ({en_counts['event']}/{counts['event']})", "callback_data": "rt:h:event:0"},
        ],
        [
            {"text": prof_btn, "callback_data": "rt:prof"},
        ],
        [
            {"text": "🧭 تغییر الگوی هفته / وقفه ملی", "callback_data": "rt:mode"},
        ],
        [
            {"text": "➕ افزودن روتین جدید", "callback_data": "rt:add"},
            {"text": "♻️ بازنشانی پیش‌فرض", "callback_data": "rt:rst"},
        ],
        [{"text": "🏠 پنل اصلی", "callback_data": "nav:home"}],
    ]
    return text, rows


def render_calendar_mode_menu(db_path: Path | None = None) -> tuple[str, list[list[dict[str, str]]]]:
    mode = rm.get_calendar_mode(db_path=db_path)
    wp = mode["week_pattern"]
    mm = mode["month_mode"]
    active_cnt = len(rm.resolve_active_routines(db_path=db_path))

    text = (
        "🧭 <b>تنظیم حالت تقویم هفتگی و ماهانه</b>\n\n"
        "با تغییر این دو گزینه، روتین‌های غیرمرتبط (مثل شب‌های اروپایی در هفته‌های بدون UCL یا "
        "پست‌های مسابقه‌ای در وقفه ملی) به‌صورت خودکار فیلتر می‌شوند.\n\n"
        f"✅ تعداد روتین فعال در ترکیب فعلی: <b>{active_cnt}</b>"
    )
    rows: list[list[dict[str, str]]] = []
    for k in rm.VALID_WEEK_PATTERNS:
        mark = "🔘 " if k == wp else "⚪ "
        rows.append([{"text": f"{mark}{rm.WEEK_PATTERN_LABELS_FA[k]}", "callback_data": f"rt:wp:{k}"}])
    for k in rm.VALID_MONTH_MODES:
        mark = "✅ " if k == mm else "⬜ "
        rows.append([{"text": f"{mark}{rm.MONTH_MODE_LABELS_FA[k]}", "callback_data": f"rt:mm:{k}"}])
    rows.append([{"text": "🔙 بازگشت به روتین‌ها", "callback_data": "rt:home"}])
    return text, rows


def render_horizon_list(
    horizon: str,
    *,
    page: int = 0,
    per_page: int = 8,
    db_path: Path | None = None,
) -> tuple[str, list[list[dict[str, str]]]]:
    items = rm.list_routines(horizon=horizon, db_path=db_path)
    total = len(items)
    max_page = max(0, (total - 1) // per_page)
    page = max(0, min(page, max_page))
    chunk = items[page * per_page : (page + 1) * per_page]

    h_title = rm.HORIZON_LABELS_FA.get(horizon, horizon)
    lines = [f"<b>{html.escape(h_title)}</b> — صفحه {page + 1} از {max_page + 1} ({total} مورد)", ""]
    rows: list[list[dict[str, str]]] = []
    for r in chunk:
        st = "✅" if r["enabled"] else "⏸"
        ap = "🤖" if r["auto_publish"] else "👤"
        lines.append(
            f"{st} <code>{html.escape(r['schedule_spec'])}</code> — "
            f"<b>{html.escape(r['title_fa'])}</b> ({html.escape(r['card_type'])} · {r['fmt']} · {ap})"
        )
        btn_txt = f"{st} {r['schedule_spec']} | {r['title_fa'][:26]}"
        rows.append([{"text": btn_txt, "callback_data": f"rt:v:{r['id']}"}])

    nav_row: list[dict[str, str]] = []
    if page > 0:
        nav_row.append({"text": "◀️ قبلی", "callback_data": f"rt:h:{horizon}:{page - 1}"})
    if page < max_page:
        nav_row.append({"text": "بعدی ▶️", "callback_data": f"rt:h:{horizon}:{page + 1}"})
    if nav_row:
        rows.append(nav_row)

    rows.append(
        [
            {"text": "➕ افزودن روتین", "callback_data": "rt:add"},
            {"text": "🔙 لیست افق‌ها", "callback_data": "rt:home"},
        ]
    )
    return "\n".join(lines), rows


def render_routine_detail(routine_id: str, *, confirm_delete: bool = False, db_path: Path | None = None) -> tuple[str, list[list[dict[str, str]]]]:
    r = rm.get_routine(routine_id, db_path=db_path)
    if not r:
        return "❌ این روتین پیدا نشد یا قبلاً حذف شده است.", [[{"text": "🔙 بازگشت", "callback_data": "rt:home"}]]

    st_lbl = "✅ فعال" if r["enabled"] else "⏸ غیرفعال"
    ap_lbl = "🤖 انتشار خودکار" if r["auto_publish"] else "👤 ارسال برای تأیید ادمین"
    tone_lbl = rm.TONE_LABELS_FA.get(r["tone"], r["tone"])
    leagues_str = "، ".join(r["leagues"])
    modes_str = "، ".join(r["calendar_modes"])

    text = (
        f"⚙️ <b>تنظیمات روتین: {html.escape(r['title_fa'])}</b>\n\n"
        f"• <b>وضعیت:</b> {st_lbl}\n"
        f"• <b>افق:</b> {html.escape(_HORIZON_SHORT.get(r['horizon'], r['horizon']))}\n"
        f"• <b>کارت:</b> <code>{html.escape(r['card_type'])}</code>\n"
        f"• <b>ساعت / تریگر:</b> <code>{html.escape(r['schedule_spec'])}</code>\n"
        f"• <b>تکرار:</b> <code>{html.escape(r['repeat_rule'])}</code>\n"
        f"• <b>فرمت:</b> <code>{html.escape(r['fmt'])}</code> | <b>لحن:</b> {html.escape(tone_lbl)}\n"
        f"• <b>حالت انتشار:</b> {ap_lbl}\n"
        f"• <b>لیگ‌ها:</b> <code>{html.escape(leagues_str)}</code>\n"
        f"• <b>حالت‌های تقویم:</b> <code>{html.escape(modes_str)}</code>\n"
    )
    if r["notes_fa"]:
        text += f"\n📝 <i>{html.escape(r['notes_fa'])}</i>"

    rid = r["id"]
    rows: list[list[dict[str, str]]] = [
        [
            {"text": "▶️ اجرای فوری همین الان", "callback_data": f"rt:run:{rid}"},
        ],
        [
            {"text": "⏸ غیرفعال کردن" if r["enabled"] else "✅ فعال کردن", "callback_data": f"rt:tg:{rid}"},
            {"text": "🤖 تغییر خودکار/تأیید", "callback_data": f"rt:ap:{rid}"},
        ],
        [
            {"text": "⏰ تغییر ساعت/تریگر", "callback_data": f"rt:et:{rid}"},
            {"text": "🔁 تغییر تکرار", "callback_data": f"rt:er:{rid}"},
        ],
        [
            {"text": f"📐 فرمت ({r['fmt']})", "callback_data": f"rt:fmt:{rid}"},
            {"text": f"🎙 لحن ({r['tone']})", "callback_data": f"rt:tn:{rid}"},
        ],
    ]
    if confirm_delete:
        rows.append(
            [
                {"text": "⚠️ بله، قطعی حذف شود", "callback_data": f"rt:delc:{rid}"},
                {"text": "↩️ انصراف", "callback_data": f"rt:v:{rid}"},
            ]
        )
    else:
        rows.append([{"text": "🗑 حذف این روتین", "callback_data": f"rt:del:{rid}"}])
    rows.append([{"text": f"🔙 بازگشت به {_HORIZON_SHORT.get(r['horizon'], 'لیست')}", "callback_data": f"rt:h:{r['horizon']}:0"}])
    return text, rows


def handle_routine_callback(
    data: str,
    user_id: int,
    *,
    db_path: Path | None = None,
) -> tuple[str, list[list[dict[str, str]]], str | None]:
    """پردازش تمام callbackهای با پیشوند `rt:` — خروجی: (متن HTML، دکمه‌ها، پیام toast کوتاه اختیاری)."""
    parts = data.split(":")
    if len(parts) < 2 or parts[0] != "rt":
        return render_routines_home(db_path=db_path) + (None,)

    cmd = parts[1]
    if cmd == "home":
        AWAITING_ROUTINE_INPUT.pop(user_id, None)
        t, kb = render_routines_home(db_path=db_path)
        return t, kb, None

    if cmd == "eng":
        cur_on = rr.is_engine_enabled(db_path=db_path)
        new_on = rr.set_engine_enabled(not cur_on, db_path=db_path)
        t, kb = render_routines_home(db_path=db_path)
        return t, kb, ("موتور خودکار روشن شد 🟢" if new_on else "موتور خودکار خاموش شد 🔴")

    if cmd == "prof":
        cur_prof = rm.get_routine_profile(db_path=db_path)
        nxt_prof = "standard" if cur_prof == "turbo_busy" else "turbo_busy"
        res_prof = rm.apply_routine_profile(nxt_prof, db_path=db_path)
        t, kb = render_routines_home(db_path=db_path)
        toast = (
            f"پروفایل فوق‌فشرده ({res_prof['count']} روتین) فعال شد 🚀"
            if nxt_prof == "turbo_busy"
            else f"پروفایل استاندارد ({res_prof['count']} روتین) فعال شد ✅"
        )
        return t, kb, toast

    if cmd == "today":
        txt = rr.format_today_plan_text(db_path=db_path)
        kb = [
            [{"text": "⚡ اجرای روتین‌های در نوبت الان", "callback_data": "rt:tick"}],
            [{"text": "🔄 بروزرسانی برنامه امروز", "callback_data": "rt:today"}],
            [{"text": "🔙 بازگشت به روتین‌ها", "callback_data": "rt:home"}],
        ]
        return _truncate_html_lines(txt, 3800), kb, None

    if cmd == "tick":
        fired = rr.run_due_routine_tick(db_path=db_path)
        if not fired:
            txt = rr.format_today_plan_text(db_path=db_path)
            kb = [
                [{"text": "🔄 بروزرسانی برنامه امروز", "callback_data": "rt:today"}],
                [{"text": "🔙 بازگشت به روتین‌ها", "callback_data": "rt:home"}],
            ]
            return _truncate_html_lines(txt, 3800), kb, "الان روتین تازه‌ای در نوبت اجرا نیست"
        lines = [f"⚡ <b>{len(fired)} روتین در نوبت الان اجرا شد:</b>", ""]
        for it in fired:
            lines.append(it["message_html"])
            lines.append("")
        kb = [
            [{"text": "📋 بازگشت به برنامه امروز", "callback_data": "rt:today"}],
            [{"text": "🔙 بازگشت به روتین‌ها", "callback_data": "rt:home"}],
        ]
        return _truncate_html_lines("\n".join(lines), 3800), kb, f"{len(fired)} روتین اجرا شد ⚡"

    if cmd == "run" and len(parts) >= 3:
        rid = parts[2]
        res = rr.execute_routine_slot(rid, target_ref="manual", target_label="اجرای دستی از ربات", db_path=db_path)
        kb = [
            [{"text": "⚙️ بازگشت به تنظیمات این روتین", "callback_data": f"rt:v:{rid}"}],
            [{"text": "📋 برنامه امروز", "callback_data": "rt:today"}],
        ]
        return _truncate_html_lines(res["message_html"], 3800), kb, "روتین اجرا شد ✅"

    if cmd == "mode":
        t, kb = render_calendar_mode_menu(db_path=db_path)
        return t, kb, None

    if cmd == "wp" and len(parts) >= 3:
        rm.set_calendar_mode(week_pattern=parts[2], db_path=db_path)
        t, kb = render_calendar_mode_menu(db_path=db_path)
        return t, kb, "الگوی هفته ذخیره شد"

    if cmd == "mm" and len(parts) >= 3:
        rm.set_calendar_mode(month_mode=parts[2], db_path=db_path)
        t, kb = render_calendar_mode_menu(db_path=db_path)
        return t, kb, "حالت ماه ذخیره شد"

    if cmd == "h" and len(parts) >= 3:
        horizon = parts[2]
        page = int(parts[3]) if len(parts) >= 4 and parts[3].isdigit() else 0
        t, kb = render_horizon_list(horizon, page=page, db_path=db_path)
        return t, kb, None

    if cmd == "v" and len(parts) >= 3:
        t, kb = render_routine_detail(parts[2], db_path=db_path)
        return t, kb, None

    if cmd == "tg" and len(parts) >= 3:
        r = rm.toggle_routine(parts[2], db_path=db_path)
        t, kb = render_routine_detail(r["id"], db_path=db_path)
        return t, kb, ("فعال شد ✅" if r["enabled"] else "غیرفعال شد ⏸")

    if cmd == "ap" and len(parts) >= 3:
        cur = rm.get_routine(parts[2], db_path=db_path)
        if cur:
            want_on = not bool(cur["auto_publish"])
            if want_on:
                from src.xgpedia.core.auto_publish_guard import evaluate_auto_publish_gate

                gate = evaluate_auto_publish_gate(cur["card_type"])
                if not gate["allowed"]:
                    t, kb = render_routine_detail(cur["id"], db_path=db_path)
                    warn = f"⚠️ <b>قفل انتشار خودکار فعال است:</b>\n{html.escape(gate['reason_fa'])}"
                    return f"{t}\n\n{warn}", kb, "انتشار خودکار قفل است (پیش‌نیاز ۱۰۰ پست تمیز)"
            r = rm.update_routine(parts[2], {"auto_publish": want_on}, db_path=db_path)
            t, kb = render_routine_detail(r["id"], db_path=db_path)
            return t, kb, ("انتشار خودکار فعال شد" if r["auto_publish"] else "حالت تأیید ادمین فعال شد")

    if cmd == "fmt" and len(parts) >= 3:
        cur = rm.get_routine(parts[2], db_path=db_path)
        if cur:
            nxt = _next_in_cycle(cur["fmt"], rm.VALID_FORMATS)
            r = rm.update_routine(parts[2], {"fmt": nxt}, db_path=db_path)
            t, kb = render_routine_detail(r["id"], db_path=db_path)
            return t, kb, f"فرمت به {nxt} تغییر کرد"

    if cmd == "tn" and len(parts) >= 3:
        cur = rm.get_routine(parts[2], db_path=db_path)
        if cur:
            nxt = _next_in_cycle(cur["tone"], rm.VALID_TONES)
            r = rm.update_routine(parts[2], {"tone": nxt}, db_path=db_path)
            t, kb = render_routine_detail(r["id"], db_path=db_path)
            return t, kb, f"لحن به {nxt} تغییر کرد"

    if cmd == "et" and len(parts) >= 3:
        rid = parts[2]
        AWAITING_ROUTINE_INPUT[user_id] = {"action": "edit_time", "rid": rid}
        return (
            "⏰ <b>تغییر ساعت یا تریگر روتین</b>\n\n"
            "زمان جدید را بفرستید (مثال‌ها: <code>09:15</code> · <code>T-120m</code> · <code>HT</code> · <code>FT+20m</code> · <code>MON 11:00</code>)\n"
            "برای انصراف کلمهٔ <code>لغو</code> را بفرستید.",
            [[{"text": "↩️ انصراف", "callback_data": f"rt:v:{rid}"}]],
            None,
        )

    if cmd == "er" and len(parts) >= 3:
        rid = parts[2]
        AWAITING_ROUTINE_INPUT[user_id] = {"action": "edit_repeat", "rid": rid}
        return (
            "🔁 <b>تغییر الگوی تکرار روتین</b>\n\n"
            "الگوی تکرار جدید را بفرستید (مثال‌ها: <code>daily</code> · <code>matchday</code> · <code>per_match_top</code> · <code>weekly:mon,thu</code> · <code>every_3_days</code> · <code>on_trigger</code>)\n"
            "برای انصراف کلمهٔ <code>لغو</code> را بفرستید.",
            [[{"text": "↩️ انصراف", "callback_data": f"rt:v:{rid}"}]],
            None,
        )

    if cmd == "del" and len(parts) >= 3:
        t, kb = render_routine_detail(parts[2], confirm_delete=True, db_path=db_path)
        return t, kb, "برای حذف قطعی تأیید کنید"

    if cmd == "delc" and len(parts) >= 3:
        cur = rm.get_routine(parts[2], db_path=db_path)
        h = cur["horizon"] if cur else "daily"
        rm.delete_routine(parts[2], db_path=db_path)
        t, kb = render_horizon_list(h, page=0, db_path=db_path)
        return t, kb, "روتین حذف شد 🗑"

    if cmd == "add":
        AWAITING_ROUTINE_INPUT[user_id] = {"action": "add", "rid": ""}
        return (
            "➕ <b>افزودن روتین جدید</b>\n\n"
            "مشخصات را در یک خط با جداکنندهٔ <code>|</code> بفرستید:\n"
            "<code>عنوان | نام کارت | ساعت/تریگر | تکرار | افق</code>\n\n"
            "مثال:\n"
            "<code>جدول لیگ برتر ایران | standings | 10:30 | weekly:sat | weekly</code>\n"
            "افق‌های مجاز: <code>daily</code> · <code>weekly</code> · <code>monthly</code> · <code>event</code>\n"
            "برای انصراف <code>لغو</code> را بفرستید.",
            [[{"text": "↩️ انصراف", "callback_data": "rt:home"}]],
            None,
        )

    if cmd == "rst":
        cnt = rm.reset_routines(db_path=db_path)
        t, kb = render_routines_home(db_path=db_path)
        return t, kb, f"{cnt} روتین پیش‌فرض بازیابی شد ♻️"

    t, kb = render_routines_home(db_path=db_path)
    return t, kb, None


def handle_routine_text_input(
    user_id: int,
    raw_text: str,
    *,
    db_path: Path | None = None,
) -> tuple[str, list[list[dict[str, str]]]] | None:
    """پردازش پیام متنی ادمین در صورت فعال بودن حالت ویرایش/افزودن روتین."""
    state = AWAITING_ROUTINE_INPUT.get(user_id)
    if not state:
        return None
    AWAITING_ROUTINE_INPUT.pop(user_id, None)
    txt = raw_text.strip()
    if txt in {"لغو", "انصراف", "/cancel", "cancel"}:
        t, kb = render_routines_home(db_path=db_path)
        return "❌ عملیات لغو شد.\n\n" + t, kb

    action = state.get("action")
    rid = state.get("rid", "")
    try:
        if action == "edit_time" and rid:
            r = rm.update_routine(rid, {"schedule_spec": txt}, db_path=db_path)
            t, kb = render_routine_detail(r["id"], db_path=db_path)
            return "✅ ساعت/تریگر ذخیره شد.\n\n" + t, kb

        if action == "edit_repeat" and rid:
            r = rm.update_routine(rid, {"repeat_rule": txt}, db_path=db_path)
            t, kb = render_routine_detail(r["id"], db_path=db_path)
            return "✅ الگوی تکرار ذخیره شد.\n\n" + t, kb

        if action == "add":
            segs = [s.strip() for s in txt.split("|")]
            if len(segs) < 3:
                raise ValueError("حداقل ۳ بخش لازم است: عنوان | کارت | ساعت")
            payload: dict[str, Any] = {
                "title_fa": segs[0],
                "card_type": segs[1],
                "schedule_spec": segs[2],
                "repeat_rule": segs[3] if len(segs) >= 4 and segs[3] else "daily",
                "horizon": segs[4] if len(segs) >= 5 and segs[4] else "daily",
            }
            created = rm.add_routine(payload, db_path=db_path)
            t, kb = render_routine_detail(created["id"], db_path=db_path)
            return "✅ روتین جدید با موفقیت ساخته شد.\n\n" + t, kb
    except Exception as exc:
        t, kb = render_routines_home(db_path=db_path)
        return f"❌ خطا در ذخیره: {html.escape(str(exc))}\n\n" + t, kb

    return render_routines_home(db_path=db_path)
