"""تأمین‌کنندهٔ پیشنهادهای داغ و جدال‌انگیز کارت «این یا اون؟» (XGPedia This or That — D49).

منابع رایگان و چندلایه (منحصراً فوتبال / Soccer):
  ۱) پیشنهادهای زندهٔ متناسب با بازی‌های داغ امروز در دیتابیس (ساخت خودکار دوئل‌های روز مسابقه)
  ۲) بانک ۱۰ دوئل جدالی و کلاسیک فوتبال ایران و جهان (config/this_or_that_presets.json)
  ۳) تولید دوئل جدالی تازه و موضوعی با روتر رایگان LLM (`generate_ai_debate_proposal`)
  ۴) دریافت اختیاری عکس واقعی بازیکنان از Wikipedia + TheSportsDB (`strSport == "Soccer"`).
"""
from __future__ import annotations

import hashlib
import json
import logging
import re
from datetime import date
from typing import Any

from src.xgpedia.config import ROOT

log = logging.getLogger(__name__)


def load_this_or_that_presets() -> list[dict[str, Any]]:
    p = ROOT / "config" / "this_or_that_presets.json"
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        log.warning("failed loading this_or_that_presets.json: %s", e)
        return []


def build_today_match_debates(max_items: int = 3) -> list[dict[str, Any]]:
    """ساخت خودکار پیشنهادهای دوئل جدالی از بازی‌های مهم امروز در دیتابیس محلی (بدون هزینه و فوری)."""
    debates: list[dict[str, Any]] = []
    try:
        from src.xgpedia.today_workflow import list_today_matches
        matches = list_today_matches() or []
    except Exception:
        matches = []

    def _mget(obj: Any, key: str, default: Any = "") -> Any:
        if isinstance(obj, dict):
            return obj.get(key, default)
        return getattr(obj, key, default)

    for m in matches[:max_items]:
        h_fa = str(_mget(m, "home_fa") or _mget(m, "home_name") or _mget(m, "home_en") or "").strip()
        a_fa = str(_mget(m, "away_fa") or _mget(m, "away_name") or _mget(m, "away_en") or "").strip()
        if not h_fa or not a_fa:
            continue
        comp = str(_mget(m, "competition_fa") or _mget(m, "competition_code") or _mget(m, "competition") or "فوتبال اروپا").strip()
        fid = str(_mget(m, "fixture_id") or f"{h_fa}_{a_fa}")
        hid = hashlib.sha1(f"tot_m:{fid}".encode("utf-8"), usedforsecurity=False).hexdigest()[:8]
        h_code = str(_mget(m, "home_tla") or _mget(m, "home_code") or h_fa[:3]).upper()[:4]
        a_code = str(_mget(m, "away_tla") or _mget(m, "away_code") or a_fa[:3]).upper()[:4]
        debates.append({
            "id": f"tot_live_{hid}",
            "label": f"🔥 {h_fa} × {a_fa}",
            "sub": f"دوئل داغ امروز | {comp}",
            "is_live": True,
            "layout": "diagonal",
            "category": f"دوئل داغ امروز | {comp}",
            "edition": "LIVE // TODAY",
            "question": f"در نبرد امروز {comp}، کدام تیم برندهٔ زمین خواهد بود؟",
            "cta": f"{h_fa} (A) یا {a_fa} (B)؟ پیش‌بینی و دلیلت رو کامنت کن!",
            "footer": f"XGPEDIA MATCHDAY DEBATE // {h_code} VS {a_code}",
            # تصمیم مالک ۱ + قانون null != 0 (G4-02): بدون نظرسنجی، امتیاز یا آمار ساختگی
            "pollA": None,
            "a": {
                "name": h_fa,
                "sub": f"میزبان نبرد امروز | {comp}",
                "code": h_code,
                "num": "01",
                "rating": None,
                "color": "#E62E45",
                "secondary": "#FFFFFF",
                "art": "crest",
                "tags": ["امتیاز میزبانی", "فشار سکوها", "شروع هجومی"],
            },
            "b": {
                "name": a_fa,
                "sub": f"میهمان مدعی | {comp}",
                "code": a_code,
                "num": "02",
                "rating": None,
                "color": "#38BDF8",
                "secondary": "#FFFFFF",
                "art": "crest",
                "tags": ["انتقال سریع", "نظم دفاعی", "تهدید ضدحمله"],
            },
            "stats": [],
        })
    return debates


def list_this_or_that_suggestions(*, include_live_matches: bool = True) -> list[dict[str, Any]]:
    """لیست یکپارچه پیشنهادهای جذاب و جدال‌انگیز (ابتدا دوئل‌های بازی‌های داغ امروز + ۱۰ دوئل کلاسیک و داغ)."""
    live = build_today_match_debates(max_items=3) if include_live_matches else []
    presets = load_this_or_that_presets()
    return live + presets


def _apply_side_line(side: dict[str, Any], line: str, default_code: str) -> None:
    """خط `A:`/`B:` پاسخ LLM را روی همان طرف دوئل اعمال می‌کند (بخش خالی، مقدار قبلی را نگه می‌دارد)."""
    pts = [x.strip() for x in line.split(":", 1)[1].split("|")]
    if len(pts) >= 1 and pts[0]:
        side["name"] = pts[0]
    if len(pts) >= 2 and pts[1]:
        side["sub"] = pts[1]
    if len(pts) >= 3 and pts[2]:
        side["code"] = re.sub(r"[^A-Za-z0-9]", "", pts[2]).upper()[:4] or default_code
    if len(pts) >= 4 and pts[3]:
        side["tags"] = [t.strip() for t in re.split(r"[،,]", pts[3]) if t.strip()][:3]


_DIGITS = str.maketrans("۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩٫٬", "01234567890123456789.,")
_SEASON_RE = re.compile(r"((?:19|20)\d\d)\s*[/\-–]\s*\d\d(?!\d)")


def _numbers(text: str) -> set[str]:
    """توکن‌های عددی متن با ارقام لاتین؛ فصل «2011/12» فقط سال شروع را می‌دهد."""
    t = _SEASON_RE.sub(r"\1", text.translate(_DIGITS))
    return {m.replace(",", "") for m in re.findall(r"\d+(?:[.,]\d+)*", t)}


def _has_unbacked_number(text: str, allowed: set[str], names: tuple[str, ...]) -> bool:
    """آیا متن مدل عددی بی‌پشتوانه دارد؟ (نام طرفین، سال و عددهای `topic_hint` مجازند)."""
    for name in names:
        text = text.replace(name, " ")
    last_year = date.today().year + 1
    return any(
        n not in allowed and not (len(n) == 4 and n.isdigit() and 1870 <= int(n) <= last_year)
        for n in _numbers(text)
    )


def generate_ai_debate_proposal(
    *,
    topic_hint: str = "",
    llm_provider: Any = None,
    cancel_event: Any = None,
) -> dict[str, Any]:
    """تولید یک دوئل جدال‌انگیز و جذاب تازهٔ فوتبال (منحصراً Soccer) با روتر رایگان LLM."""
    if llm_provider is None:
        from src.xgpedia.editorial.llm_provider import build_default_llm
        llm_provider = build_default_llm()
    if cancel_event is not None and hasattr(llm_provider, "cancel_event"):
        llm_provider.cancel_event = cancel_event

    sys_prompt = (
        "تو سردبیر خلاق رسانه فوتبال XGPedia هستی. یک دوئل فوق‌العاده جدال‌انگیز، حساس و جذاب «این یا اون؟» منحصراً دربارهٔ فوتبال (Soccer — اروپا یا ایران) بساز.\n"
        "قوانین اجباری:\n"
        "1) خروجی را فقط به‌صورت JSON معتبر با دقیقاً همین کلیدها برگردان:\n"
        '{"status": "ok", "title": "...", "caption": "...", "bullets": ["...", "..."], "source_note": "...", "uncertainties": []}\n'
        "- `status`: حتماً `\"ok\"` باشد.\n"
        "- `title`: سؤال اصلی و جدالی کارت (حداکثر ۶۸ کاراکتر، بدون ستاره `*`).\n"
        "- `caption`: متن دعوت به کامنت (CTA) جذاب در ۱ جمله کوتاه.\n"
        "- `bullets`: دقیقاً ۲ خط با فرمت مشخص:\n"
        "  خط ۱: `A: <نام کوتاه فارسی گزینه اول> | <توضیح ۴ کلمه‌ای> | <کد ۳ حرفی انگلیسی> | <تگ۱، تگ۲، تگ۳>`\n"
        "  خط ۲: `B: <نام کوتاه فارسی گزینه دوم> | <توضیح ۴ کلمه‌ای> | <کد ۳ حرفی انگلیسی> | <تگ۱، تگ۲، تگ۳>`\n"
        "- `source_note`: دسته‌بندی کوتاه ۳ کلمه‌ای (مثلاً «دوئل اسطوره‌های اروپا»).\n"
        "- `uncertainties`: آرایهٔ خالی `[]`.\n"
        "2) هیچ آمار، امتیاز، درصد، رکورد یا تعداد (گل، جام و …) ننویس؛ دادهٔ تأییدشده‌ای در اختیار تو نیست."
    )
    draft = llm_provider.generate(
        sys_prompt,
        {"topic_hint": topic_hint or "یکی از جدال‌انگیزترین مقایسه‌های تاریخ یا روز فوتبال اروپا یا ایران"},
    )
    clean = lambda s: re.sub(r"\*([^*]+)\*", r"\1", str(s or "")).replace("*", "").strip()
    title = clean(getattr(draft, "title", ""))
    caption = clean(getattr(draft, "caption", ""))
    note = clean(getattr(draft, "source_note", ""))
    buls = [clean(b) for b in (getattr(draft, "bullets", None) or []) if clean(b)]

    # D204 (null != 0): امتیاز، شمارهٔ پیراهن و آمار منبعی ندارند؛ خالی می‌مانند و کارت پنهانشان می‌کند
    side_a = {"name": "گزینه A", "sub": "ستاره اول", "code": "A", "num": None, "rating": None, "color": "#E62E45", "secondary": "#FFFFFF", "art": "jersey", "tags": ["تأثیرگذار", "بازی بزرگ", "ثبات"]}
    side_b = {"name": "گزینه B", "sub": "ستاره دوم", "code": "B", "num": None, "rating": None, "color": "#38BDF8", "secondary": "#F59E0B", "art": "jersey", "tags": ["خلاقیت", "سرعت", "دریبل"]}

    for line in buls:
        if line.upper().startswith("A:"):
            _apply_side_line(side_a, line, "A")
        elif line.upper().startswith("B:"):
            _apply_side_line(side_b, line, "B")

    allowed = _numbers(topic_hint)
    names = (side_a["name"], side_b["name"])

    def backed(text: str, fallback: str) -> str:
        return fallback if not text or _has_unbacked_number(text, allowed, names) else text

    question = backed(title, "کدام ستاره را برای تیم رویایی‌ات انتخاب می‌کنی؟")
    cta = backed(caption, "انتخاب تو کدومه؟ A یا B رو کامنت کن!")
    cat = backed(note, "دوئل ویژه XGPedia")
    for side, default_sub in ((side_a, "ستاره اول"), (side_b, "ستاره دوم")):
        side["sub"] = backed(side["sub"], default_sub)
        side["tags"] = [t for t in side["tags"] if not _has_unbacked_number(t, allowed, names)]

    hid = hashlib.sha1(f"tot_ai:{side_a['name']}:{side_b['name']}".encode("utf-8"), usedforsecurity=False).hexdigest()[:8]
    return {
        "id": f"tot_ai_{hid}",
        "label": f"✨ {side_a['name']} × {side_b['name']}",
        "sub": cat,
        "layout": "diagonal",
        "category": cat,
        "edition": "AI // DEBATE",
        "question": question,
        "cta": cta,
        "footer": f"XGPEDIA DEBATE // {side_a['code']} VS {side_b['code']}",
        "pollA": None,
        "a": side_a,
        "b": side_b,
        "stats": [],
        "source": "XGPedia Editorial",
    }
