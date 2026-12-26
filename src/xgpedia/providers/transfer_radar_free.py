"""تأمین‌کنندهٔ چندمنبعی و رایگان شایعات نقل‌وانتقالات فوتبال (XGPedia Transfer Radar — D48).

اکوسیستم کاملاً رایگان (بدون کلید API و بدون requests — فقط stdlib urllib + XML):
  ۱) کشف خودکار شایعات داغ از ۵ فید مستقل فوتبال (منحصراً Soccer):
     - The Guardian Transfer Window RSS (Tier 1): https://www.theguardian.com/football/transfer-window/rss
     - BBC Sport Football RSS (Tier 1، فیلتر نقل‌وانتقالات): https://feeds.bbci.co.uk/sport/football/rss.xml
     - Sky Sports Football / Transfer Centre RSS (Tier 1-2): https://www.skysports.com/rss/0,20514,11095,00.xml
     - CaughtOffside Transfer Rumours RSS (Tier 2-3): https://www.caughtoffside.com/feed/
     - 90min Football Transfers RSS (Tier 2-3): https://www.90min.com/posts.rss
  ۲) موتور امتیازدهی داغ بودن شایعه (hotness_score: 0..100) برای رتبه‌بندی و آماده برای اتوماسیون آینده (`get_top_hot_transfer_rumors`).
  ۳) غنی‌سازی عمیق پس از انتخاب شایعه (`enrich_transfer_rumor`):
     - استخراج متن کامل خبر از لینک اصلی (`source_url`)
     - دریافت عکس و مشخصات واقعی بازیکن از Wikipedia + TheSportsDB (`strSport == "Soccer"`)
     - استخراج ساختاریافتهٔ وضعیت، درصد احتمال، مرحله ۱ تا ۵، مبلغ، باشگاه مبدأ/مقصد و جمع‌بندی تحریریه فارسی با LLM (قانون `null ≠ 0`).
"""
from __future__ import annotations

import hashlib
import html as _html
import json
import logging
import re
import time
import urllib.request
from src.xgpedia.core.safe_xml import safe_xml_fromstring
from typing import Any

from src.xgpedia.config import ROOT

log = logging.getLogger(__name__)

USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)

# ۵ منبع رایگان مستقل منحصراً فوتبال (Soccer)
TRANSFER_FEEDS: list[tuple[str, str, int]] = [
    ("The Guardian", "https://www.theguardian.com/football/transfer-window/rss", 1),
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml", 1),
    ("Sky Sports", "https://www.skysports.com/rss/0,20514,11095,00.xml", 1),
    ("CaughtOffside", "https://www.caughtoffside.com/feed/", 2),
    ("90min", "https://www.90min.com/posts.rss", 2),
]

_TRANSFER_KW_RE = re.compile(
    r"\b(transfer|rumour|rumor|gossip|bid|offer|signing|sign|deal|agreed|agreement|"
    r"medical|release clause|loan|swap|target|interest|talks|contract|extension|join|"
    r"move to|linked with|hijack|here we go|done deal|window|fee|€\d+|£\d+)\b",
    re.IGNORECASE,
)

# حذف قطعی غیرفوتبال (قانون دائمی Soccer-only)
_NON_SOCCER_RE = re.compile(
    r"\b(nfl|nba|mlb|nhl|american football|rugby|cricket|tennis|f1|formula 1|boxing|ufc|golf|afl|cfl)\b",
    re.IGNORECASE,
)

_HOT_SIGNALS: list[tuple[str, int, str, int]] = [
    # (pattern, hotness_boost, status, stage)
    (r"\b(here we go|done deal|officially signs|completed|announced|confirmed)\b", 28, "done", 5),
    (r"\b(medical|agreement reached|agreed terms|personal terms|advanced talks|close to)\b", 22, "hot", 4),
    (r"\b(official bid|tabled|offer rejected|new bid|release clause|€\d+m|£\d+m)\b", 18, "bid", 3),
    (r"\b(hijack|gazump|race for|battle for)\b", 16, "hijack", 3),
    (r"\b(talks|approached|enquiry|interested|targeting|monitoring|radar)\b", 10, "radar", 2),
]

_BIG_CLUBS = (
    "arsenal", "liverpool", "manchester united", "man utd", "manchester city", "man city",
    "chelsea", "tottenham", "real madrid", "barcelona", "atletico", "bayern", "dortmund",
    "psg", "paris saint-germain", "inter", "milan", "juventus", "napoli", "newcastle",
    "aston villa", "al-nassr", "al-hilal",
)

_RUMOR_CACHE: dict[str, Any] = {"ts": 0.0, "items": []}
_CACHE_TTL_SEC = 600.0  # ۱۰ دقیقه


def _clean_txt(raw: str | None) -> str:
    s = _html.unescape(str(raw or ""))
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def load_transfer_presets() -> list[dict[str, Any]]:
    p = ROOT / "config" / "transfer_presets.json"
    if not p.exists():
        return []
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception as e:
        log.warning("failed loading transfer_presets.json: %s", e)
        return []


def compute_rumor_hotness(title: str, desc: str, *, tier: int = 2) -> tuple[int, str, int]:
    """محاسبه امتیاز داغ بودن شایعه (0..100)، وضعیت اولیه (status) و مرحله مذاکرات (1..5)."""
    blob = f"{title} {desc}"
    low = blob.lower()
    score = 54 if tier == 1 else (44 if tier == 2 else 34)
    status = "radar"
    stage = 2

    for pat, boost, st, stg in _HOT_SIGNALS:
        if re.search(pat, low):
            score += boost
            status = st
            stage = stg
            break

    club_hits = sum(1 for c in _BIG_CLUBS if c in low)
    score += min(18, club_hits * 9)
    if re.search(r"[€£]\s*\d+", blob):
        score += 7

    return min(99, max(20, score)), status, stage


_MONTH_MAP_EN: dict[str, int] = {
    "jan": 1, "feb": 2, "mar": 3, "apr": 4, "may": 5, "jun": 6,
    "jul": 7, "aug": 8, "sep": 9, "oct": 10, "nov": 11, "dec": 12,
}
_PLACEHOLDER_PLAYERS: tuple[str, ...] = (
    "هیچ بازیکنی", "مشخص نشده", "نامشخص", "بازیکن نامشخص", "unknown", "none", "n/a",
)


def _rss_item_age_hours(pub_date_raw: str, link_url: str = "", *, now_utc: Any = None) -> float | None:
    """محاسبهٔ سن خبر RSS بر حسب ساعت از روی pubDate یا تاریخ داخل URL (مثل /2026/sep/12/)."""
    from datetime import datetime, timezone
    from email.utils import parsedate_to_datetime

    ref = now_utc or datetime.now(timezone.utc)
    if pub_date_raw:
        try:
            dt = parsedate_to_datetime(pub_date_raw.strip())
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            return max(0.0, (ref - dt.astimezone(timezone.utc)).total_seconds() / 3600.0)
        except Exception:
            pass
    m_url = re.search(r"/(20\d{2})/(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)/(\d{1,2})/", str(link_url or "").lower())
    if m_url:
        try:
            dt = datetime(int(m_url.group(1)), _MONTH_MAP_EN[m_url.group(2)], int(m_url.group(3)), tzinfo=timezone.utc)
            return max(0.0, (ref - dt).total_seconds() / 3600.0)
        except Exception:
            pass
    return None


def is_valid_transfer_item(out: dict[str, Any]) -> bool:
    """رد کارت‌های غیرنقل‌وانتقالی (مثل «هیچ بازیکنی مشخص نشده» یا انتقال مبدأ=مقصد)."""
    pl = out.get("player") or {}
    p_name = str(pl.get("name") or out.get("player_fa") or "").strip().lower()
    if not p_name or any(bad in p_name for bad in _PLACEHOLDER_PLAYERS):
        return False
    if out.get("guard") == "same_club_destination_cleared":
        return False
    return True


def parse_transfer_rss_xml(
    raw_xml: bytes,
    *,
    source_name: str,
    tier: int = 2,
    require_transfer_kw: bool = True,
    max_items: int = 8,
    max_age_hours: float = 72.0,
) -> list[dict[str, Any]]:
    """پارس ایمن RSS شایعات نقل‌وانتقالات فوتبال (با فیلتر سخت‌گیرانه Soccer-only)."""
    out: list[dict[str, Any]] = []
    try:
        root = safe_xml_fromstring(raw_xml)
    except Exception:
        return out

    items = root.findall(".//item")
    for item in items:
        title = _clean_txt(item.findtext("title"))
        desc = _clean_txt(item.findtext("description"))
        link = _clean_txt(item.findtext("link"))
        if not title:
            continue
        pub_raw = _clean_txt(item.findtext("pubDate"))
        age_h = _rss_item_age_hours(pub_raw, link)
        if age_h is not None and age_h > max_age_hours:
            continue
        blob = f"{title} {desc}"
        if _NON_SOCCER_RE.search(blob):
            continue
        if require_transfer_kw and not _TRANSFER_KW_RE.search(blob):
            continue

        hotness, status, stage = compute_rumor_hotness(title, desc, tier=tier)
        low_item = f"{title} {desc}".lower()
        if any(bad in low_item for bad in ("quiz", "podcast", "watch live", "live blog", "nfl", "nba", "rugby", "cricket", "formula 1")):
            continue
        guid_raw = _clean_txt(item.findtext("guid"))
        stable_key = guid_raw or link or title[:64]
        hid = hashlib.sha1(f"tr:{source_name}:{stable_key}".encode("utf-8"), usedforsecurity=False).hexdigest()[:10]
        # استخراج مبلغ احتمالی از متن
        m_fee = re.search(r"[€£]\s*(\d+(?:\.\d+)?)\s*m", blob, re.IGNORECASE)
        fixed_val = float(m_fee.group(1)) if m_fee else None

        prob_est = 88 if status == "done" else (74 if status == "hot" else (62 if status == "bid" else (55 if status == "hijack" else 42)))
        out.append({
            "id": f"tr_{hid}",
            "headline_en": title,
            "lead_en": desc[:420],
            "title": title[:80],
            "window": "پنجره نقل‌وانتقالات فوتبال",
            "windowEn": "TRANSFER RADAR LIVE",
            "dealCode": f"TR-{hid[:4].upper()}",
            "updated": "رصد زنده امروز",
            "tierBadge": f"TIER {tier} | {'منبع معتبر' if tier == 1 else 'در حال رصد'}",
            "source": source_name,
            "source_url": link,
            "tier": tier,
            "hotness": hotness,
            "status": status,
            "prob": prob_est,
            "stayProb": max(5, round((100 - prob_est) * 0.55)),
            "stage": stage,
            "lang": "en",
            "player": {
                "name": title[:38],
                "nameEn": "",
                "pos": "",
                "age": None,
                "nat": "",
                "flag": "",
                "num": None,
                "contractUntil": "",
            },
            "from": {"name": "", "sub": "", "code": "FRM", "color": "#10B981", "secondary": "#FFFFFF"},
            "to": {"name": "", "sub": "", "code": "DST", "color": "#E62E45", "secondary": "#FFFFFF"},
            "finance": {
                "fixed": fixed_val,
                "addon": 0.0 if fixed_val is not None else None,
                "salary": None,
                "years": None,
                "marketVal": None,
                "modelVal": None,
                "dealType": "شایعه نقل‌وانتقال",
                "mv": None,
            },
            "tacticalFit": None,
            "credibility": {
                "score": 88 if tier == 1 else 72,
                "sources": [{"name": source_name, "outlet": source_name, "tier": tier, "conf": 88 if tier == 1 else 72, "time": "امروز"}],
            },
            "stats": None,
            "valuation": None,
            "rivals": [],
            "verdict": None,
        })
        if len(out) >= max_items:
            break
    return out


def fetch_live_transfer_rumors(*, force_refresh: bool = False, timeout: float = 8.0) -> list[dict[str, Any]]:
    """دریافت و رتبه‌بندی داغ‌ترین شایعات نقل‌وانتقالات از ۵ فید رایگان مستقل."""
    now = time.monotonic()
    if not force_refresh and _RUMOR_CACHE["items"] and (now - _RUMOR_CACHE["ts"]) < _CACHE_TTL_SEC:
        return list(_RUMOR_CACHE["items"])

    headers = {"User-Agent": USER_AGENT, "Accept": "application/rss+xml,application/xml,text/xml,*/*"}
    combined: list[dict[str, Any]] = []
    seen: set[str] = set()

    for src_name, url, tier in TRANSFER_FEEDS:
        req_kw = "transfer-window" not in url  # فید اختصاصی Transfer Window گاردین نیازی به فیلتر کلمه ندارد
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                if getattr(resp, "status", 200) != 200:
                    continue
                raw = resp.read()
                for it in parse_transfer_rss_xml(raw, source_name=src_name, tier=tier, require_transfer_kw=req_kw, max_items=7):
                    sig = re.sub(r"[^a-z0-9]", "", it["headline_en"].lower())[:32]
                    if sig and sig not in seen:
                        seen.add(sig)
                        combined.append(it)
        except Exception as e:
            log.warning("transfer feed failed (%s): %s", src_name, e)

    # مرتب‌سازی نزولی بر اساس امتیاز داغ بودن (hotness)
    combined.sort(key=lambda x: int(x.get("hotness") or 0), reverse=True)
    _RUMOR_CACHE["ts"] = now
    _RUMOR_CACHE["items"] = combined
    return list(combined)


def get_top_hot_transfer_rumors(*, min_hotness: int = 72, limit: int = 5) -> list[dict[str, Any]]:
    """آماده برای اتوماسیون آینده: انتخاب خودکار صرفاً شایعات داغ با امتیاز بالای min_hotness."""
    items = fetch_live_transfer_rumors(force_refresh=False)
    return [it for it in items if int(it.get("hotness") or 0) >= min_hotness][:limit]


def list_transfer_items(*, include_live: bool = True, force_refresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    live = fetch_live_transfer_rumors(force_refresh=force_refresh) if include_live else []
    presets = load_transfer_presets()
    return {"live": live, "presets": presets}



_CLUB_CODE_MAP: dict[str, str] = {
    "آرسنال": "ARS", "arsenal": "ARS",
    "چلسی": "CHE", "chelsea": "CHE",
    "لیورپول": "LIV", "liverpool": "LIV",
    "منچسترسیتی": "MCI", "منچستر سیتی": "MCI", "manchester city": "MCI", "man city": "MCI",
    "منچستریونایتد": "MUN", "منچستر یونایتد": "MUN", "manchester united": "MUN", "man utd": "MUN",
    "تاتنهام": "TOT", "tottenham": "TOT", "spurs": "TOT",
    "نیوکاسل": "NEW", "newcastle": "NEW",
    "استون ویلا": "AVL", "aston villa": "AVL",
    "اورتون": "EVE", "everton": "EVE",
    "وستهام": "WHU", "west ham": "WHU",
    "برایتون": "BHA", "brighton": "BHA",
    "کریستال پالاس": "CRY", "crystal palace": "CRY",
    "برنتفورد": "BRE", "brentford": "BRE",
    "فولام": "FUL", "fulham": "FUL",
    "ولورهمپتون": "WOL", "wolves": "WOL",
    "ناتینگهام": "NFO", "nottingham": "NFO",
    "بورنموث": "BOU", "bournemouth": "BOU",
    "رئال مادرید": "RMA", "real madrid": "RMA",
    "بارسلونا": "BAR", "barcelona": "BAR",
    "اتلتیکو": "ATM", "atletico": "ATM",
    "سویا": "SEV", "sevilla": "SEV",
    "ویارئال": "VIL", "villarreal": "VIL",
    "بتیس": "BET", "betis": "BET",
    "بیلبائو": "ATH", "athletic": "ATH",
    "سوسیداد": "RSO", "sociedad": "RSO",
    "بایرن": "BAY", "bayern": "BAY",
    "دورتموند": "BVB", "dortmund": "BVB",
    "لایپزیگ": "RBL", "leipzig": "RBL",
    "لورکوزن": "LEV", "leverkusen": "LEV",
    "فرانکفورت": "SGE", "frankfurt": "SGE",
    "اشتوتگارت": "VFB", "stuttgart": "VFB",
    "پاری‌سن ژرمن": "PSG", "پاری سن ژرمن": "PSG", "پاری‌سن‌ژرمن": "PSG", "psg": "PSG", "paris": "PSG",
    "مارسی": "OM", "marseille": "OM",
    "موناکو": "ASM", "monaco": "ASM",
    "لیون": "OL", "lyon": "OL",
    "لیل": "LOS", "lille": "LOS",
    "اینتر": "INT", "inter": "INT",
    "میلان": "MIL", "milan": "MIL",
    "یوونتوس": "JUV", "juventus": "JUV",
    "ناپولی": "NAP", "napoli": "NAP",
    "آتالانتا": "ATA", "atalanta": "ATA",
    "رم": "ROM", "roma": "ROM",
    "لاتزیو": "LAZ", "lazio": "LAZ",
    "فیورنتینا": "FIO", "fiorentina": "FIO",
    "اسپورتینگ": "SCP", "sporting": "SCP",
    "بنفیکا": "SLB", "benfica": "SLB",
    "پورتو": "FCP", "porto": "FCP",
    "آژاکس": "AJX", "ajax": "AJX",
    "آیندهوون": "PSV", "psv": "PSV",
    "فاینورد": "FEY", "feyenoord": "FEY",
    "گالاتاسرای": "GAL", "galatasaray": "GAL",
    "فنرباغچه": "FEN", "fenerbahce": "FEN",
    "بشیکتاش": "BJK", "besiktas": "BJK",
    "سلتیک": "CEL", "celtic": "CEL",
    "رنجرز": "RAN", "rangers": "RAN",
    "پرسپولیس": "PRS", "persepolis": "PRS",
    "استقلال": "EST", "esteghlal": "EST",
    "سپاهان": "SEP", "sepahan": "SEP",
    "تراکتور": "TRA", "tractor": "TRA",
    "فولاد": "FOO", "foolad": "FOO",
    "گل‌گهر": "GOL", "gol gohar": "GOL",
    "الهلال": "HIL", "al hilal": "HIL",
    "النصر": "NSR", "al nassr": "NSR",
    "الاتحاد": "ITT", "al ittihad": "ITT",
    "الاهلی": "AHL", "al ahli": "AHL",
    "اینتر میامی": "MIA", "inter miami": "MIA",
}


def _club_code(name: str, fallback: str = "CLB") -> str:
    """تولید کد سه‌حرفی لاتین تمیز برای سپر باشگاه (بدون برش‌های ناقص فارسی)."""
    raw = str(name or "").strip()
    if not raw:
        return fallback
    primary = re.split(r"[/،,|]", raw)[0].strip()
    low = primary.lower()
    for k, code in _CLUB_CODE_MAP.items():
        if k in low:
            return code
    # اگر حروف لاتین در نام وجود داشت، ۳ حرف اول لاتین
    latin = re.sub(r"[^A-Za-z]", "", primary).upper()
    if len(latin) >= 3:
        return latin[:3]
    if len(latin) >= 2:
        return latin
    return fallback


def _mapped_club_code(name: str) -> str:
    low = str(name or "").split("/")[0].strip().lower()
    for k, code in _CLUB_CODE_MAP.items():
        if k in low:
            return code
    return ""


def _club_key(name: str) -> str:
    """کلید مقایسهٔ نام باشگاه: حروف کوچک، بدون FC/AFC/CF، فاصله و نیم‌فاصله و تفاوت ی/ي و ک/ك."""
    t = str(name or "").strip().lower()
    t = t.translate(str.maketrans({"ي": "ی", "ك": "ک", "\u200c": "", " ": "", ".": "", "-": ""}))
    for tok in ("afc", "fc", "cf"):
        if t.startswith(tok):
            t = t[len(tok):]
        if t.endswith(tok):
            t = t[: -len(tok)]
    return t


def is_same_club(a: str, b: str) -> bool:
    """آیا دو نام یک باشگاه‌اند؟ (برابری کلید نام یا کد سه‌حرفی غیر-fallback یکسان)."""
    ka, kb = _club_key(a), _club_key(b)
    if not ka or not kb:
        return False
    if ka == kb:
        return True
    # برابری کد فقط وقتی معتبر است که از جدول صریح `_CLUB_CODE_MAP` آمده باشد؛ کد «۳ حرف اول» حدسی است
    # و دو باشگاه متفاوت (مثلاً Real Betis / Real Valladolid) را یکی می‌کرد — گارد هرگز نباید مقصد معتبر را پاک کند.
    ca, cb = _mapped_club_code(a), _mapped_club_code(b)
    return bool(ca) and ca == cb


def apply_same_club_guard(out: dict[str, Any]) -> bool:
    """گارد پیشنهاد ۲۹: اگر مبدأ و مقصد یک باشگاه‌اند (مثلاً «چلسی ← چلسی») مقصد را پاک کن.

    طبق قانون `null ≠ 0` مقصد حدسی نمی‌شود؛ مقصد خالی می‌ماند و کارت رقبا ساخته نمی‌شود. پرچم
    `guard` برای لاگ/داشبورد و تصمیم ادمین ثبت می‌شود. خروجی True یعنی گارد اعمال شد.
    """
    frm = out.get("from") or {}
    dst = out.get("to") or {}
    if is_same_club(str(frm.get("name") or ""), str(dst.get("name") or "")):
        dst["name"] = ""
        dst["sub"] = ""
        dst["code"] = "DST"
        out["to"] = dst
        out["rivals"] = []
        out["guard"] = "same_club_destination_cleared"
        return True
    return False


_FOREIGN_SCRIPT_RE = re.compile(r"[Ѐ-ԯ一-鿿぀-ヿ가-힯]+")


def _clean_fa_llm_text(s: str) -> str:
    """پاک‌سازی ستاره‌های مارک‌داون و هرگونه نشت الفبای روسی (سیریلیک) یا شرق‌آسیایی از خروجی LLM."""
    t = re.sub(r"\*([^*]+)\*", r"", str(s or "")).replace("*", "")
    t = _FOREIGN_SCRIPT_RE.sub("", t)
    t = re.sub(r"\s{2,}", " ", t)
    return t.strip()


def enrich_transfer_rumor(
    item: dict[str, Any],
    *,
    llm_provider: Any = None,
    cancel_event: Any = None,
    fetch_network: bool = True,
) -> dict[str, Any]:
    """غنی‌سازی عمیق یک شایعه پس از انتخاب: متن کامل خبر + استخراج ساختاریافته فارسی با LLM + عکس و بیوی واقعی بازیکن."""
    out = json.loads(json.dumps(item, ensure_ascii=False))
    if str(out.get("id") or "").startswith("preset_"):
        return out

    excerpt = ""
    if fetch_network and out.get("source_url"):
        try:
            from src.xgpedia.providers.breaking_news_free import _fetch_article_excerpt
            excerpt = _fetch_article_excerpt(out.get("source_url"), timeout=5.0, max_chars=1600)
        except Exception as _em_exc:
            from src.xgpedia.core.error_metrics import record_error as _rec_err
            _rec_err("provider.transfer_radar", _em_exc)

    # ۱) استخراج ساختاریافتهٔ شایعه و جمع‌بندی تحریریه فارسی با LLM (مبتنی بر متن واقعی خبر)
    try:
        if llm_provider is None:
            from src.xgpedia.editorial.llm_provider import build_default_llm
            llm_provider = build_default_llm()
        if cancel_event is not None and hasattr(llm_provider, "cancel_event"):
            llm_provider.cancel_event = cancel_event

        sys_prompt = (
            "تو سردبیر ارشد نقل‌وانتقالات فوتبال XGPedia هستی. بر اساس تیتر و متن خبر زیر، اطلاعات شایعه را به فارسی دقیق و ژورنالیستی استخراج کن.\n"
            "قوانین اجباری:\n"
            "1) خروجی را فقط به‌صورت یک شیء JSON معتبر با دقیقاً همین کلیدها برگردان:\n"
            '{"status": "ok", "title": "...", "caption": "...", "bullets": ["...", "...", "..."], "source_note": "...", "uncertainties": []}\n'
            "- `status`: حتماً `\"ok\"` باشد.\n"
            "- `title`: تیتر تحلیل اختصاصی (حداکثر ۵۵ کاراکتر، بدون ستاره `*`).\n"
            "- `caption`: تحلیل خبری و فنی این انتقال به فارسی روان در ۲ پاراگراف (۲۶۰ تا ۴۲۰ کاراکتر، بدون ستاره `*`).\n"
            "- `bullets`: دقیقاً ۳ خط با فرمت مشخص:\n"
            "  خط ۱: `PLAYER: <نام فارسی بازیکن> | <نام انگلیسی بازیکن> | <پست کوتاه فارسی>`\n"
            "  خط ۲: `CLUBS: <باشگاه فعلی فارسی> | <باشگاه مقصد فارسی> | <مبلغ میلیون یورو فقط عدد یا null> | <وضعیت: hot/done/bid/radar/hijack> | <احتمال عدد بین 25 تا 95>`\n"
            "  خط ۳: یک نکتهٔ کلیدی کوتاه (حداکثر ۸۵ کاراکتر) دربارهٔ وضعیت مذاکره یا شرط اصلی انتقال.\n"
            "- `source_note`: نام منبع اصلی خبر.\n"
            "- `uncertainties`: آرایهٔ خالی `[]`.\n"
            "2) هرگز مبلغ یا آماری که در متن نیست اختراع نکن؛ اگر مبلغی در متن نیست جای مبلغ بنویس `null`.\n"
            "3) هرگز از حروف روسی (سیریلیک)، چینی یا ژاپنی استفاده نکن؛ متن باید ۱۰۰٪ فارسی استاندارد باشد."
        )
        draft = llm_provider.generate(
            sys_prompt,
            {
                "headline": out.get("headline_en") or out.get("title") or "",
                "lead": out.get("lead_en") or "",
                "article_excerpt": excerpt,
                "source": out.get("source") or "",
            },
        )
        clean = _clean_fa_llm_text
        v_title = clean(getattr(draft, "title", ""))
        v_body = clean(getattr(draft, "caption", ""))
        buls = [clean(b) for b in (getattr(draft, "bullets", None) or []) if clean(b)]

        v_tag = "رصد زندهٔ تحریریه XGPedia بر اساس آخرین گزارش‌های معتبر"
        for b in buls:
            if b.upper().startswith("PLAYER:"):
                parts = [x.strip() for x in b.split(":", 1)[1].split("|")]
                if len(parts) >= 1 and parts[0]:
                    out["player"]["name"] = parts[0]
                if len(parts) >= 2 and parts[1]:
                    out["player"]["nameEn"] = parts[1].upper()
                if len(parts) >= 3 and parts[2]:
                    out["player"]["pos"] = parts[2]
            elif b.upper().startswith("CLUBS:"):
                parts = [x.strip() for x in b.split(":", 1)[1].split("|")]
                if len(parts) >= 1 and parts[0]:
                    out["from"]["name"] = parts[0]
                    out["from"]["code"] = _club_code(parts[0], "CLB")
                if len(parts) >= 2 and parts[1]:
                    out["to"]["name"] = parts[1]
                    out["to"]["code"] = _club_code(parts[1], "DST")
                if len(parts) >= 3 and parts[2].lower() != "null":
                    m_num = re.search(r"\d+(?:\.\d+)?", parts[2])
                    if m_num:
                        out["finance"]["fixed"] = float(m_num.group(0))
                        out["finance"]["addon"] = 0.0
                if len(parts) >= 4 and parts[3].lower() in ("hot", "done", "bid", "radar", "hijack"):
                    out["status"] = parts[3].lower()
                if len(parts) >= 5:
                    m_p = re.search(r"\d+", parts[4])
                    if m_p:
                        pr = max(20, min(96, int(m_p.group(0))))
                        out["prob"] = pr
                        out["stayProb"] = max(4, round((100 - pr) * 0.55))
            else:
                v_tag = b[:95]

        out["verdict"] = {
            "title": v_title or out["player"]["name"],
            "body": v_body or out.get("lead_en") or "",
            "tag": v_tag,
        }
        if out["to"]["name"]:
            out["rivals"] = [
                {"name": out["to"]["name"], "prob": out["prob"], "color": out["to"]["color"], "tag": "گزینه اصلی در گزارش"},
                {"name": f"ماندن در {out['from']['name'] or 'باشگاه فعلی'}", "prob": out["stayProb"], "color": "#64748B", "tag": "ادامه قرارداد فعلی"},
            ]
        out["lang"] = "fa"
    except Exception as e:
        log.warning("transfer LLM enrichment fallback (%s): %s", out.get("id"), e)
        if not out.get("verdict"):
            out["verdict"] = {
                "title": out.get("headline_en") or "شایعه نقل‌وانتقالاتی",
                "body": out.get("lead_en") or "",
                "tag": f"منبع: {out.get('source', 'Live Desk')}",
            }

    # ۲) غنی‌سازی عکس و مشخصات واقعی بازیکن از Wikipedia + TheSportsDB (منحصراً Soccer)
    en_name = str(out.get("player", {}).get("nameEn") or "").strip()
    if fetch_network and en_name and len(en_name) >= 3:
        try:
            from src.xgpedia.providers.birthday_free import (
                _enrich_from_thesportsdb,
                _enrich_from_wikipedia,
                fetch_player_photo_data_uri,
            )
            stub = {"wikiTitleEn": en_name, "nameEn": en_name}
            _enrich_from_wikipedia(stub, timeout=5.0)
            _enrich_from_thesportsdb(stub, timeout=5.0)
            if stub.get("age") and not out["player"].get("age"):
                out["player"]["age"] = stub["age"]
            if stub.get("nat") and not out["player"].get("nat"):
                out["player"]["nat"] = stub["nat"]
            if stub.get("jersey") and not out["player"].get("num"):
                out["player"]["num"] = stub["jersey"]
            if stub.get("club") and not out["from"].get("name"):
                out["from"]["name"] = stub["club"]
            if stub.get("photoUrl"):
                uri = fetch_player_photo_data_uri(stub["photoUrl"], timeout=6.0)
                if uri:
                    out["player"]["photoUrl"] = uri
        except Exception as e:
            log.info("transfer player bio/photo enrichment skipped (%s): %s", en_name, e)

    apply_same_club_guard(out)  # پیشنهاد ۲۹ — «مبدأ = مقصد» هرگز منتشر نشود
    try:
        from src.xgpedia.editorial.football_encyclopedia import normalize_football_persian

        if isinstance(out.get("player"), dict) and out["player"].get("name"):
            out["player"]["name"] = normalize_football_persian(out["player"]["name"])
        if isinstance(out.get("verdict"), dict):
            for k in ("headline", "body", "note", "title", "tag"):
                if out["verdict"].get(k):
                    out["verdict"][k] = normalize_football_persian(out["verdict"][k])
    except Exception:
        pass
    out["invalid_transfer"] = not is_valid_transfer_item(out)
    return out
