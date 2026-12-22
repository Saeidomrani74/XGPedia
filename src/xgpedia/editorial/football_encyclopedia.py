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
import os
import re
import tempfile
import threading
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT

ENCYCLOPEDIA_PATH = ROOT / "config" / "football_encyclopedia_fa.json"
GLOSSARY_PATH = ROOT / "config" / "glossary_fa.json"
PLAYER_PHOTOS_PATH = ROOT / "config" / "player_photos.json"
IRAN_TEAMS_PATH = ROOT / "config" / "iran_teams.json"
_ENC_LOCK = threading.RLock()

_FOREIGN_SCRIPT_RE = re.compile(
    r"[\u0370-\u03FF\u0400-\u04FF\u0530-\u05FF\u0900-\u0DFF\u0E00-\u0E7F\u10A0-\u10FF\u1100-\u11FF\u3040-\u30FF\u3130-\u318F\u3400-\u4DBF\u4E00-\u9FFF\uAC00-\uD7AF]+"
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


def _has_persian_script_letter(value: str) -> bool:
    """??? ??? ????? ?? ??? ?? ?? ????/????? ?????"""
    for char in str(value or ""):
        if (
            unicodedata.category(char).startswith("L")
            and unicodedata.name(char, "").startswith("ARABIC ")
        ):
            return True
    return False


@lru_cache(maxsize=1)
def _player_name_index() -> dict[str, str]:
    """
    ?????? ??? ???????? ?? ??? ????? ????.

    ????? ?????:
      - Glossary ???? ?????????? ? ?????????? ???.
      - name_fa ???? ??? ?????/????? ????? ????? ???????.
      - ???? ????? ??? ???? ????? ??????? ???? ??? ? ??? ??????.
      - ???? ???? Glossary ?? ???? Photo Registry ???????? ???????.
      - ??????? ???? ??? ?? ??? ASCII? ????? '-'? ?????? ????? ???????.
    """

    def collect_source(entries: Any) -> dict[str, set[str]]:
        buckets: dict[str, set[str]] = {}

        if not isinstance(entries, list):
            return buckets

        for player in entries:
            if not isinstance(player, dict):
                continue

            fa_name = str(player.get("name_fa") or "").strip()

            # ??? ??????? Stage 2 ????? ???????? ??? ????? ??????? ???.
            if not _has_persian_script_letter(fa_name):
                continue

            aliases = player.get("aliases") or []

            if isinstance(aliases, str):
                aliases = [aliases]
            elif not isinstance(aliases, (list, tuple)):
                aliases = []

            raw_keys = [player.get("name_en"), player.get("id")]
            raw_keys.extend(aliases)

            for raw_key in raw_keys:
                key = _norm_ascii(str(raw_key or ""))

                # ??? ??????? ???? ? ???? ???/???? ????? ?? ???? ????.
                if not key or not any(char.isalnum() for char in key):
                    continue

                buckets.setdefault(key, set()).add(fa_name)

        return buckets

    glossary_entries: list[dict[str, Any]] = []
    if GLOSSARY_PATH.exists():
        try:
            raw = json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))
            if isinstance(raw, dict):
                candidate = raw.get("players")
                if isinstance(candidate, list):
                    glossary_entries = candidate
        except Exception:
            pass

    photo_entries: list[dict[str, Any]] = []
    if PLAYER_PHOTOS_PATH.exists():
        try:
            raw = json.loads(PLAYER_PHOTOS_PATH.read_text(encoding="utf-8"))

            if isinstance(raw, dict):
                candidate = raw.get("players")
            elif isinstance(raw, list):
                candidate = raw
            else:
                candidate = []

            if isinstance(candidate, list):
                photo_entries = candidate
        except Exception:
            pass

    glossary_index = collect_source(glossary_entries)
    photo_index = collect_source(photo_entries)

    index: dict[str, str] = {}

    # ????? ???: ??? ??????? ???? ????? ?? Glossary ??????? ???????.
    for key, targets in glossary_index.items():
        if len(targets) == 1:
            index[key] = next(iter(targets))

    # ????? ???: Photo Registry ??? ??????? ???? ????? ?? Glossary
    # ?? ????? ??????? ??????? ???? Glossary ??? ????? ????? ????????.
    for key, targets in photo_index.items():
        if key in glossary_index:
            continue

        if len(targets) == 1:
            index[key] = next(iter(targets))

    return index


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


def _replace_dictionary_phrase(text: str, bad: str, good: str) -> str:
    """جایگزینی عبارت کامل بدون دست‌کاری نام رسمی‌ای که صرفاً پیشوند همان کلید است."""
    if not text or not bad or bad == good:
        return text
    out: list[str] = []
    cursor = 0
    word_joiners = {"_", "\u200c", "\u200d"}
    while True:
        pos = text.find(bad, cursor)
        if pos < 0:
            out.append(text[cursor:])
            break
        end = pos + len(bad)
        left_is_word = pos > 0 and (text[pos - 1].isalnum() or text[pos - 1] in word_joiners)
        right_is_word = end < len(text) and (text[end].isalnum() or text[end] in word_joiners)
        # مثال: «بارسلون» -> «بارسلونا» نباید «بارسلونا» را به «بارسلوناا» تبدیل کند؛
        # و «ناتینگهام» -> «ناتینگهام فارست» نباید نام کامل را دوباره گسترش دهد.
        canonical_suffix_already_present = good.startswith(bad) and text.startswith(good, pos)
        if left_is_word or right_is_word or canonical_suffix_already_present:
            out.append(text[cursor:end])
        else:
            out.append(text[cursor:pos])
            out.append(good)
        cursor = end
    return "".join(out)


def normalize_football_persian(text: str) -> str:
    """پاک‌سازی و استانداردسازی قطعی متن فارسی فوتبال طبق دایره‌المعارف XGPedia."""
    s = str(text or "")
    if not s:
        return ""
    # ۱) حذف هرگونه کاراکتر کره‌ای/چینی/ژاپنی/سیریلیک
    s = _FOREIGN_SCRIPT_RE.sub("", s)
    # ۲) کشف هوشمند الگوهای ترجمهٔ خط‌تیره‌دار و ثبت خودکار در دایره‌المعارف
    auto_detect_and_record_calques(s)
    # ۳) جایگزینی عبارت‌های کامل؛ از جایگزینی زیررشته در نام‌های صحیح جلوگیری می‌شود.
    for bad, good in _compiled_replacements():
        s = _replace_dictionary_phrase(s, bad, good)
    # ۴) تمیزکاری فاصله‌های اضافه
    s = re.sub(r"[ \t]{2,}", " ", s)
    return s.strip()


def find_forbidden_calques(text: str) -> list[str]:
    """برگرداندن لیست اصطلاحات ممنوعه یا غلط‌های رایج موجود در متن (برای گیت اعتبارسنجی)."""
    s = str(text or "")
    found: list[str] = []
    for bad, good in _compiled_replacements():
        if _replace_dictionary_phrase(s, bad, good) != s:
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


def clear_encyclopedia_caches() -> None:
    """پاک‌سازی کش حافظه پس از افزودن قانون جدید به دایره‌المعارف."""
    load_encyclopedia.cache_clear()
    _compiled_replacements.cache_clear()
    _player_name_index.cache_clear()
    _club_name_index.cache_clear()


def _save_encyclopedia_atomic(data: dict[str, Any]) -> None:
    """ذخیرهٔ اتمی و thread-safe فایل JSON دایره‌المعارف با نام موقت یکتا (Review 3 F2)."""
    with _ENC_LOCK:
        ENCYCLOPEDIA_PATH.parent.mkdir(parents=True, exist_ok=True)
        payload = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
        fd, tmp_name = tempfile.mkstemp(dir=str(ENCYCLOPEDIA_PATH.parent), prefix=".enc_", suffix=".tmp")
        tmp_path = Path(tmp_name)
        try:
            with os.fdopen(fd, "w", encoding="utf-8") as fh:
                fh.write(payload)
            tmp_path.replace(ENCYCLOPEDIA_PATH)
        except Exception:
            try:
                tmp_path.unlink(missing_ok=True)
            except Exception:
                pass
            raise
        clear_encyclopedia_caches()


def learn_encyclopedia_rule(
    wrong: str,
    right: str,
    *,
    category: str = "forbidden_calques",
) -> tuple[bool, str]:
    """افزودن یک اصلاح جدید به `config/football_encyclopedia_fa.json` و فعال‌سازی آنی آن."""
    w = " ".join(str(wrong or "").strip().split())
    r = " ".join(str(right or "").strip().split())
    if not w or not r or w == r or len(w) < 2:
        return False, "عبارت اشتباه و درست باید معتبر و متفاوت باشند."
    valid_cats = ("forbidden_calques", "club_name_fixes", "player_name_fixes", "tactical_terms")
    cat = category if category in valid_cats else "forbidden_calques"

    with _ENC_LOCK:
        data = json.loads(ENCYCLOPEDIA_PATH.read_text(encoding="utf-8")) if ENCYCLOPEDIA_PATH.exists() else {}
        bucket = data.setdefault(cat, {})
        if not isinstance(bucket, dict):
            bucket = {}
            data[cat] = bucket
        if bucket.get(w) == r:
            return False, f"این قانون از قبل ثبت شده است: «{w}» ← «{r}»"
        bucket[w] = r
        # اگر در لیست بررسی خودکار بود حذفش کن
        pending = data.get("pending_review")
        if isinstance(pending, list) and w in pending:
            data["pending_review"] = [x for x in pending if x != w]
        _save_encyclopedia_atomic(data)
    return True, f"ثبت شد ({cat}): «{w}» ← «{r}»"


def parse_persian_correction_instruction(text: str) -> list[tuple[str, str, str]]:
    """استخراج خودکار جفت‌های (اشتباه، درست، دسته‌بندی) از دستور طبیعی فارسی کاربر در چت."""
    raw = str(text or "").strip()
    if not raw:
        return []
    found: list[tuple[str, str, str]] = []

    def _guess_cat(wrong_s: str, right_s: str) -> str:
        clubs = _club_name_index()
        if right_s.lower() in clubs or _norm_ascii(right_s) in clubs or any(v == right_s for v in clubs.values()):
            return "club_name_fixes"
        players = _player_name_index()
        if _norm_ascii(right_s) in players or any(v == right_s for v in players.values()):
            return "player_name_fixes"
        return "forbidden_calques"

    for line in re.split(r"[\n؛;]+", raw):
        ln = line.strip()
        if not ln:
            continue
        # ۱) فرمت صریح: X => Y  یا  X -> Y  یا  X ← Y
        m_arrow = re.match(r"^(.+?)\s*(?:=>|->|→|←|=)\s*(.+)$", ln)
        if m_arrow:
            w, r = m_arrow.group(1).strip(" «»\"'"), m_arrow.group(2).strip(" «»\"'")
            if w and r and w != r:
                found.append((w, r, _guess_cat(w, r)))
            continue
        # ۲) الگوی «به جای X بنویس/بزن/باید Y باشه»
        m_instead = re.search(
            r"(?:به\s*جای|بجای)\s+([^،.]+?)\s+(?:بنویس|بزن|بذار|باید|درستش|هم)\s+([^،.]+?)(?:\s+(?:باشه|باشد|درسته|درست است|بنویس))?$",
            ln,
        )
        if m_instead:
            w, r = m_instead.group(1).strip(" «»\"'"), m_instead.group(2).strip(" «»\"'")
            if w and r and w != r:
                found.append((w, r, _guess_cat(w, r)))
            continue
        # ۳) الگوی «X اشتباهه/غلطه، Y درسته/درست است»
        m_wrong = re.search(
            r"^([^،.]+?)\s+(?:هم\s+)?(?:اشتباهه|اشتباه است|غلطه|غلط است)[،,\s]+([^،.]+?)\s+(?:درسته|درست است|صحیحه|صحیح است)$",
            ln,
        )
        if m_wrong:
            w, r = m_wrong.group(1).strip(" «»\"'"), m_wrong.group(2).strip(" «»\"'")
            if w and r and w != r:
                found.append((w, r, _guess_cat(w, r)))
            continue
    return found


_AUTO_HYPHEN_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"بی-([آ-ی]{2,})"), r"بدون \1"),
    (re.compile(r"پاس-([آ-ی]{2,})"), r"پاس \1"),
    (re.compile(r"ضد-حمله"), "ضدحمله"),
)


def auto_detect_and_record_calques(text: str) -> list[str]:
    """پایش هوشمند متن تولیدشده حین ساخت کارت‌ها: کشف الگوهای ترجمهٔ خط‌تیره‌دار یا مشکوک و ثبت خودکار."""
    s = str(text or "")
    if not s:
        return []
    known_calques = load_encyclopedia().get("forbidden_calques") or {}
    learned: list[str] = []
    for pat, repl in _AUTO_HYPHEN_PATTERNS:
        for m in pat.finditer(s):
            bad = m.group(0)
            good = pat.sub(repl, bad)
            if bad != good and known_calques.get(bad) != good:
                if (os.getenv("XGPEDIA_ENCYCLOPEDIA_AUTO_PENDING") or "0").strip().lower() in {"1", "true", "yes", "on"}:
                    with _ENC_LOCK:
                        data = json.loads(ENCYCLOPEDIA_PATH.read_text(encoding="utf-8")) if ENCYCLOPEDIA_PATH.exists() else {}
                        pend = data.setdefault("pending_review", [])
                        if isinstance(pend, list) and bad not in pend:
                            pend.append(bad)
                            _save_encyclopedia_atomic(data)
                            learned.append(f"pending:{bad} -> {good}")
                else:
                    ok, _ = learn_encyclopedia_rule(bad, good, category="forbidden_calques")
                    if ok:
                        known_calques = load_encyclopedia().get("forbidden_calques") or {}
                        learned.append(f"{bad} -> {good}")
    return learned


def get_encyclopedia_stats() -> dict[str, int]:
    enc = load_encyclopedia()
    return {
        "tactical_terms": len(enc.get("tactical_terms") or {}),
        "forbidden_calques": len(enc.get("forbidden_calques") or {}),
        "club_name_fixes": len(enc.get("club_name_fixes") or {}),
        "player_name_fixes": len(enc.get("player_name_fixes") or {}),
        "pending_review": len(enc.get("pending_review") or []),
    }


def list_pending_calques() -> list[str]:
    """فهرست اصطلاحات در صف بررسی (`pending_review`) برای نمایش در `/glossary` (پیشنهاد ۳۷)."""
    raw = load_encyclopedia().get("pending_review")
    if not isinstance(raw, list):
        return []
    return [str(x).strip() for x in raw if str(x).strip()]


def dismiss_pending_calque(term: str) -> bool:
    """حذف یک مورد از صف `pending_review` بدون ثبت قانون جدید."""
    t_str = str(term or "").strip()
    if not t_str:
        return False
    with _ENC_LOCK:
        data = json.loads(ENCYCLOPEDIA_PATH.read_text(encoding="utf-8")) if ENCYCLOPEDIA_PATH.exists() else {}
        pend = data.get("pending_review")
        if not isinstance(pend, list) or t_str not in pend:
            return False
        data["pending_review"] = [x for x in pend if x != t_str]
        _save_encyclopedia_atomic(data)
    return True
