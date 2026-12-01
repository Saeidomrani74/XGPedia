"""دایره‌المعارف مرجع و نگهبان اصطلاحات فوتبال فارسی XGPedia (`football_encyclopedia.py` — v0.99.6).

مسئولیت‌ها:
  1. منبع واحد و رسمی (Single Source of Truth) برای اصطلاحات تاکتیکی فوتبال فارسی
     (از فایل `config/football_encyclopedia_fa.json`) تا هیچ‌گاه ترجمهٔ ماشینی اشتباه
     (مثل «تسویه» به جای «تمام‌کنندگی»، «پاس‌گذاری» به جای «پاس‌کاری»، «بی-توپ» به جای «بدون توپ»
     یا «مچ‌سیتی» به جای «منچسترسیتی») در کارت‌ها و کپشن‌ها ظاهر نشود.
  2. بازیابی نام رسمی و قطعی بازیکنان از زنجیرهٔ `glossary_fa.json` ← `player_photos.json` ←
     `football_encyclopedia_fa.json` تا هیچ‌گاه LLM نام ستاره‌ای را اشتباه (مثل «آرلینگ هالند») ننویسد.
  3. بازیابی نام رسمی کل ۱۵۱ باشگاه اروپا + ۱۸ باشگاه لیگ برتر ایران.
  4. تولید تگ‌های دیده‌بانی (نقاط قوت و نقطه بهبود) کاملاً مبتنی بر آمار واقعی و اصطلاحات استاندارد دایره‌المعارف.
"""
from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from typing import Any

from src.xgpedia.config import ROOT

ENCYCLOPEDIA_PATH = ROOT / "config" / "football_encyclopedia_fa.json"
GLOSSARY_PATH = ROOT / "config" / "glossary_fa.json"
PLAYER_PHOTOS_PATH = ROOT / "config" / "player_photos.json"
IRAN_TEAMS_PATH = ROOT / "config" / "iran_teams.json"

_FOREIGN_SCRIPT_RE = re.compile(
    r"[\u1100-\u11FF\u3040-\u30FF\u3130-\u318F\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF\u0400-\u04FF\u0E00-\u0E7F]+"
)


def _norm_ascii(text: str) -> str:
    s = unicodedata.normalize("NFKD", str(text or "")).encode("ascii", "ignore").decode("ascii").lower().strip()
    return " ".join(s.split())


@lru_cache(maxsize=1)
def load_encyclopedia() -> dict[str, Any]:
    if not ENCYCLOPEDIA_PATH.exists():
        return {}
    try:
        data = json.loads(ENCYCLOPEDIA_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


@lru_cache(maxsize=1)
def _player_name_index() -> dict[str, str]:
    """ایندکس جامع نام انگلیسی/لقب/alias به نام رسمی فارسی از `glossary_fa.json` و `player_photos.json`."""
    idx: dict[str, str] = {}
    # اولویت ۱: glossary_fa.json (نام‌های دست‌چین و تاییدشدهٔ تحریریه)
    if GLOSSARY_PATH.exists():
        try:
            raw = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
            for p in raw.get("players") or []:
                if not isinstance(p, dict):
                    continue
                fa_nm = str(p.get("name_fa") or "").strip()
                if not fa_nm:
                    continue
                for k in [p.get("name_en"), p.get("id")] + list(p.get("aliases") or []):
                    nk = _norm_ascii(str(k or ""))
                    if nk and nk not in idx:
                        idx[nk] = fa_nm
        except Exception:
            pass

    # اولویت ۲: player_photos.json (۲٬۰۶۹ بازیکن با نام فارسی رسمی)
    if PLAYER_PHOTOS_PATH.exists():
        try:
            raw = json.loads(PLAYER_PHOTOS_PATH.read_text(encoding="utf-8"))
            entries = raw.get("players") if isinstance(raw, dict) else raw
            for p in entries or []:
                if not isinstance(p, dict):
                    continue
                fa_nm = str(p.get("name_fa") or "").strip()
                if not fa_nm:
                    continue
                for k in [p.get("name_en"), p.get("id")] + list(p.get("aliases") or []):
                    nk = _norm_ascii(str(k or ""))
                    if nk and nk not in idx:
                        idx[nk] = fa_nm
        except Exception:
            pass
    return idx


@lru_cache(maxsize=1)
def _club_name_index() -> dict[str, str]:
    """ایندکس جامع ۱۵۱ باشگاه اروپا + ۱۸ باشگاه ایران به نام رسمی فارسی."""
    idx: dict[str, str] = {}
    if GLOSSARY_PATH.exists():
        try:
            raw = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
            for t in raw.get("teams") or []:
                if not isinstance(t, dict):
                    continue
                fa_nm = str(t.get("name_fa") or "").strip()
                if not fa_nm:
                    continue
                for k in [t.get("name_en"), t.get("id")] + list(t.get("aliases") or []):
                    s = str(k or "").strip()
                    if not s:
                        continue
                    idx[s.lower()] = fa_nm
                    nk = _norm_ascii(s)
                    if nk:
                        idx[nk] = fa_nm
        except Exception:
            pass
    if IRAN_TEAMS_PATH.exists():
        try:
            raw = json.loads(IRAN_TEAMS_PATH.read_text(encoding="utf-8"))
            teams = raw.get("teams") if isinstance(raw, dict) else raw
            for t in teams or []:
                if not isinstance(t, dict):
                    continue
                fa_nm = str(t.get("name_fa") or "").strip()
                if not fa_nm:
                    continue
                for k in [t.get("name_en"), t.get("id")] + list(t.get("aliases") or []):
                    s = str(k or "").strip()
                    if s:
                        idx[s.lower()] = fa_nm
                        nk = _norm_ascii(s)
                        if nk:
                            idx[nk] = fa_nm
        except Exception:
            pass
    return idx


@lru_cache(maxsize=1)
def _compiled_replacements() -> tuple[tuple[str, str], ...]:
    """ترکیب تمام اصلاحات اصطلاحی، نام تیم‌ها و نام بازیکنان به ترتیب طولانی‌ترین عبارت اول."""
    enc = load_encyclopedia()
    merged: dict[str, str] = {}
    for bucket in ("forbidden_calques", "club_name_fixes", "player_name_fixes"):
        part = enc.get(bucket)
        if isinstance(part, dict):
            for bad, good in part.items():
                b = str(bad or "").strip()
                g = str(good or "").strip()
                if b and g and b != g:
                    merged[b] = g
    return tuple(sorted(merged.items(), key=lambda kv: len(kv[0]), reverse=True))


def resolve_canonical_player_name_fa(name_en_or_fa: str, *, fallback: str = "") -> str:
    """بازیابی نام رسمی فارسی بازیکن از دایره‌المعارف و رجیستری پروژه (بدون حدس LLM)."""
    raw = str(name_en_or_fa or "").strip()
    if not raw:
        return normalize_football_persian(fallback)
    idx = _player_name_index()
    nk = _norm_ascii(raw)
    if nk and nk in idx:
        return normalize_football_persian(idx[nk])
    # بررسی نام فارسی مستقیم در جدول اصلاح نام بازیکنان
    enc = load_encyclopedia()
    fixes = enc.get("player_name_fixes") or {}
    if raw in fixes:
        return str(fixes[raw])
    return normalize_football_persian(fallback or raw)


def resolve_canonical_club_name_fa(club_name: str) -> str:
    """بازیابی نام رسمی فارسی باشگاه از ۱۵۱ باشگاه اروپا + ۱۸ باشگاه ایران."""
    raw = str(club_name or "").strip()
    if not raw:
        return ""
    idx = _club_name_index()
    hit = idx.get(raw.lower()) or idx.get(_norm_ascii(raw))
    if hit:
        return normalize_football_persian(hit)
    return normalize_football_persian(raw)


def normalize_football_persian(text: str) -> str:
    """پاک‌سازی و استانداردسازی قطعی متن فارسی فوتبال طبق دایره‌المعارف XGPedia."""
    s = str(text or "")
    if not s:
        return ""
    # ۱) حذف هرگونه کاراکتر کره‌ای/چینی/ژاپنی/سیریلیک
    s = _FOREIGN_SCRIPT_RE.sub("", s)
    # ۲) جایگزینی اصطلاحات اشتباه، نام تیم‌ها و نام بازیکنان
    for bad, good in _compiled_replacements():
        if bad in s:
            s = s.replace(bad, good)
    # ۳) تمیزکاری فاصله‌های اضافه
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def find_forbidden_calques(text: str) -> list[str]:
    """برگرداندن لیست اصطلاحات ممنوعه یا غلط‌های رایج موجود در متن (برای گیت اعتبارسنجی)."""
    s = str(text or "")
    found: list[str] = []
    for bad, _ in _compiled_replacements():
        if bad in s:
            found.append(bad)
    return found


def build_encyclopedia_scouting_tags(
    pos_code: str,
    *,
    p_xg: int = 50,
    p_xa: int = 50,
    p_cre: int = 50,
    p_thr: int = 50,
    p_inf: int = 50,
    p_bps: int = 50,
) -> tuple[list[str], str]:
    """تولید ۳ نقطه قوت و ۱ نقطه بهبود کاملاً استاندارد از دایره‌المعارف بر اساس صدک‌های واقعی بازیکن."""
    enc = load_encyclopedia()
    st_map = enc.get("scouting_strengths") or {}
    wo_map = enc.get("scouting_watchouts") or {}

    scored: list[tuple[int, str]] = [
        (p_xg, st_map.get("high_xg", "تمام‌کنندگی زهردار و دقیق")),
        (p_thr, st_map.get("high_threat", "تهدید مداوم در محوطه جریمه")),
        (p_xa, st_map.get("high_xa", "خلق موقعیت و پاس‌کاری کلیدی")),
        (p_cre, st_map.get("high_creativity", "خلاقیت بالا در یک‌سوم هجومی")),
        (p_inf, st_map.get("high_influence", "اثرگذاری تعیین‌کننده در جریان بازی")),
        (p_bps, st_map.get("high_bps", "ثبات فنی و امتیاز بالای عملکرد")),
    ]
    scored.sort(key=lambda x: x[0], reverse=True)
    strengths: list[str] = []
    for pct, phrase in scored:
        if pct >= 65 and phrase not in strengths:
            strengths.append(phrase)
        if len(strengths) >= 2:
            break

    pos_key = {
        "ST": "fwd_default",
        "FWD": "fwd_default",
        "MID": "mid_default",
        "DEF": "def_default",
        "GK": "gk_default",
    }.get(str(pos_code or "").upper(), "mid_default")
    pos_phrase = st_map.get(pos_key, "حرکت‌های هوشمندانه بدون توپ")
    if pos_phrase not in strengths:
        strengths.append(pos_phrase)
    while len(strengths) < 3:
        for _, ph in scored:
            if ph not in strengths:
                strengths.append(ph)
                break
        else:
            break

    # انتخاب نقطه بهبود بر اساس پایین‌ترین شاخص واقعی
    if p_cre <= 35:
        watchout = wo_map.get("low_creativity", "ارتقای مشارکت در پاس‌کاری و بازی‌سازی تیمی")
    elif p_xa <= 35:
        watchout = wo_map.get("low_xa", "بهبود تصمیم‌گیری در پاس آخر")
    elif p_xg <= 35 and str(pos_code or "").upper() in ("ST", "FWD"):
        watchout = wo_map.get("low_xg", "افزایش حضور در موقعیت‌های مستقیم گلزنی")
    elif p_thr <= 35 and str(pos_code or "").upper() in ("ST", "FWD", "MID"):
        watchout = wo_map.get("low_threat", "جسارت بیشتر برای شوت‌زنی و نفوذ به محوطه جریمه")
    else:
        watchout = wo_map.get("default", "حفظ ثبات بدنی و تمرکز در هفته‌های پرفشار")

    return strengths[:3], watchout


def encyclopedia_prompt_rules_fa() -> str:
    """بند کوتاه و الزامی دایره‌المعارف برای تزریق به پرامپت‌های LLM در سراسر پروژه."""
    return (
        "قوانین الزامی دایره‌المعارف فارسی XGPedia:\n"
        "- از اصطلاحات اصیل فوتبال فارسی استفاده کن: «تمام‌کنندگی» (نه تسویه/تصفیه)، «پاس‌کاری» (نه پاس‌گذاری)، "
        "«حرکت‌های بدون توپ» (نه بی‌توپ/بی-توپ)، «امید گل» (نه گل مورد انتظار)، «کلین‌شیت» (نه ورقه تمیز).\n"
        "- نام رسمی باشگاه‌ها و بازیکنان را دقیق بنویس (مثلاً «منچسترسیتی» نه مچ‌سیتی، «ارلینگ هالند» نه آرلینگ هالند).\n"
        "- خروجی باید ۱۰۰٪ به خط خالص فارسی باشد و هیچ کاراکتر چینی/کره‌ای/سیریلیک نداشته باشد."
    )
