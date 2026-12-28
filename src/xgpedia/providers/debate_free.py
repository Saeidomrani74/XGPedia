"""موتور کشف زنده و پیشنهاد مناظره‌های داغ و داده‌محور فوتبال (۱۰۰٪ رایگان، بدون `requests`).

منابع زنده و واقعی فوتبال (Association Football / Soccer ONLY):
  1. **مناظره‌های آماری زنده از FPL Official API** (`fantasy.premierleague.com`):
     - کورس قهرمانی لیگ برتر: مقایسه دو مدعی اول جدول زنده (امتیاز، گل زده، امید گل تیمی، کلین‌شیت)
     - دوئل کفش طلا: مقایسه دو گلزن برتر فصل جاری (گل، xG، تهدید، دقایق، نرخ گل/۹۰) با پرتره رسمی FPL
     - دوئل بهترین بازی‌ساز: مقایسه دو خلاق‌ترین بازیکن فصل (پاس گل، xA، خلاقیت، اثرگذاری) با پرتره رسمی FPL
  2. **جستجوی زنده سوژه‌های جنجالی و مناظره از اخبار فوتبال**:
     - BBC Sport Football RSS (`https://feeds.bbci.co.uk/sport/football/rss.xml`)
     - The Guardian Football RSS (`https://www.theguardian.com/football/rss`)
     - ESPN Soccer Live News (`eng.1`, `uefa.champions`, `esp.1`)
     - تشخیص خودکار سوژه‌های مناسب مناظره (تقابل دو باشگاه/ستاره، VAR و داوری، فشار روی سرمربی، فرمت و تقویم، نقل‌وانتقالات داغ) و امتیازدهی تناسب (`fit_score` و `heat`).
  3. **پریست‌های آماده (`config/debate_presets.json`)** فقط در دکمه فرعی پریست‌ها.
"""
from __future__ import annotations

import base64
import hashlib
import html as _html
import json
import logging
import math
import re
import time
import urllib.request
from src.xgpedia.core.safe_xml import safe_xml_fromstring
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.providers.breaking_news_free import _looks_mostly_english
from src.xgpedia.providers.pl_badges_free import lookup_pl_club, resolve_distinct_team_colors
from src.xgpedia.providers.shared import transliterate_or_keep as _fa_name

log = logging.getLogger(__name__)

PRESETS_PATH = ROOT / "config" / "debate_presets.json"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"

_NON_SOCCER_BLOCK = (
    "nfl", "nba", "mlb", "nhl", "cricket", "rugby", "tennis", "wimbledon",
    "formula 1", "f1 ", "ufc", "boxing", "golf", "snooker", "darts", "cycling",
    "super bowl", "quarterback", "touchdown", "innings", "wicket",
)

_DEBATE_RSS_FEEDS: list[tuple[str, str]] = [
    ("BBC Sport", "https://feeds.bbci.co.uk/sport/football/rss.xml"),
    ("The Guardian", "https://www.theguardian.com/football/rss"),
]

_DEBATE_ESPN_FEEDS: list[tuple[str, str]] = [
    ("eng.1", "لیگ برتر انگلیس"),
    ("uefa.champions", "لیگ قهرمانان اروپا"),
    ("uefa.europa", "لیگ اروپا"),
    ("esp.1", "لالیگا اسپانیا"),
    ("ita.1", "سری آ ایتالیا"),
    ("ger.1", "بوندس‌لیگا آلمان"),
    ("fra.1", "لیگ ۱ فرانسه"),
]

_CLUB_MAP: list[tuple[str, str, str, str]] = [
    ("arsenal", "آرسنال", "ARS", "#EF0107"),
    ("liverpool", "لیورپول", "LIV", "#C8102E"),
    ("manchester city", "منچسترسیتی", "MCI", "#6CABDD"),
    ("man city", "منچسترسیتی", "MCI", "#6CABDD"),
    ("manchester united", "منچستریونایتد", "MUN", "#DA291C"),
    ("man utd", "منچستریونایتد", "MUN", "#DA291C"),
    ("chelsea", "چلسی", "CHE", "#38BDF8"),
    ("tottenham", "تاتنهام", "TOT", "#CBD5E1"),
    ("spurs", "تاتنهام", "TOT", "#CBD5E1"),
    ("newcastle", "نیوکاسل", "NEW", "#E2E8F0"),
    ("aston villa", "استون ویلا", "AVL", "#A855F7"),
    ("everton", "اورتون", "EVE", "#38BDF8"),
    ("real madrid", "رئال مادرید", "RMA", "#F59E0B"),
    ("barcelona", "بارسلونا", "BAR", "#E62E45"),
    ("bayern munich", "بایرن مونیخ", "BAY", "#DC052D"),
    ("psg", "پاری‌سن‌ژرمن", "PSG", "#38BDF8"),
    ("inter milan", "اینتر میلان", "INT", "#3B82F6"),
]

_DEBATE_CACHE: dict[str, Any] = {"ts": 0.0, "items": []}
_CACHE_TTL_SEC = 900.0


def load_debate_presets(path: Path | None = None) -> list[dict[str, Any]]:
    """بارگذاری ۵ پریست استودیویی از `config/debate_presets.json`."""
    p = path or PRESETS_PATH
    if not p.exists():
        return []
    try:
        raw = json.loads(p.read_text(encoding="utf-8"))
        items = raw.get("presets") if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return []
        return [dict(it) for it in items if isinstance(it, dict) and it.get("id")]
    except Exception as e:
        log.warning("failed to load debate_presets.json: %s", e)
        return []


def _clean(raw: str) -> str:
    s = _html.unescape(str(raw or ""))
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", s)).strip()


def _is_soccer(t: str, d: str) -> bool:
    blob = f" {t} {d} ".lower()
    return not any(b in blob for b in _NON_SOCCER_BLOCK)


def _num(v: Any) -> float | None:
    """عدد واقعی یا `None`؛ هرگز صفرِ جایگزین."""
    if v is None or v == "" or isinstance(v, bool):
        return None
    try:
        f = float(v)
    except (TypeError, ValueError):
        return None
    return f if math.isfinite(f) else None


def _pair(a: float | None, b: float | None) -> tuple[int | None, int | None]:
    """نمرهٔ ۰ تا ۱۰۰ نسبت به مقدار بزرگ‌تر همین دو طرف (بدون کف)."""
    if a is None or b is None:
        return None, None
    a, b = max(0.0, a), max(0.0, b)
    top = max(a, b)
    if top <= 0:
        return 0, 0
    return int(round(a / top * 100)), int(round(b / top * 100))


def _pair_low(a: float, b: float) -> tuple[int, int]:
    """مثل `_pair` برای شاخصی که کمترش بهتر است (گل خورده در هر بازی)."""
    best = min(a, b)
    return (100 if a == best else int(round(best / a * 100))), (100 if b == best else int(round(best / b * 100)))


def _radar(axes: list[tuple[str, tuple[int | None, int | None]]]) -> dict[str, list[Any]]:
    return {
        "radarLabels": [label for label, _ in axes],
        "radarA": [pair[0] for _, pair in axes],
        "radarB": [pair[1] for _, pair in axes],
    }


def _metrics(rows: list[tuple[str, float | None, float | None, str]]) -> list[dict[str, Any]]:
    """`a`/`b` طول میله است و `aText`/`bText` مقدار واقعی؛ ردیف بی‌داده حذف می‌شود."""
    out: list[dict[str, Any]] = []
    for label, va, vb, spec in rows:
        if va is None or vb is None:
            continue
        sa, sb = _pair(va, vb)
        out.append({"label": label, "a": sa, "b": sb, "aText": format(va, spec), "bText": format(vb, spec)})
    return out


def _join(parts: list[str | None], sep: str = " و ") -> str:
    return sep.join(p for p in parts if p)


def build_fpl_live_debates(boot: dict[str, Any] | None = None, fixtures: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
    """ساخت خودکار ۳ مناظره زنده و ۱۰۰٪ داده‌محور از آمار واقعی فصل جاری لیگ برتر (FPL Official)."""
    if boot is None:
        try:
            from src.xgpedia.providers.fpl_free import fetch_fpl_bootstrap, fetch_fpl_fixtures
            boot = fetch_fpl_bootstrap()
            if fixtures is None:
                fixtures = fetch_fpl_fixtures()
        except Exception as e:
            log.warning("FPL live debates skipped: %s", e)
            return []
    if not isinstance(boot, dict):
        return []

    teams = {t["id"]: t for t in (boot.get("teams") or []) if isinstance(t, dict) and "id" in t}
    elements = [e for e in (boot.get("elements") or []) if isinstance(e, dict)]
    if not teams or not elements:
        return []

    gws = [int(ev["id"]) for ev in (boot.get("events") or [])
           if (ev.get("is_current") or ev.get("is_previous")) and ev.get("id")]
    cur_gw = max(gws) if gws else None
    gw_ep = f"هفته {cur_gw} • " if cur_gw else ""
    gw_tag = f" W{cur_gw}" if cur_gw else ""
    gw_at = f"هفته {cur_gw}" if cur_gw else "اینجای فصل"

    debates: list[dict[str, Any]] = []

    # 1. مناظره کورس کفش طلا (دو گلزن برتر زنده فصل جاری)
    strikers = sorted(
        [e for e in elements if int(e.get("minutes") or 0) >= 180 and int(e.get("goals_scored") or 0) >= 1],
        key=lambda x: (int(x.get("goals_scored") or 0), float(x.get("expected_goals") or 0.0)),
        reverse=True,
    )
    if len(strikers) >= 2:
        p1, p2 = strikers[0], strikers[1]
        t1, t2 = teams.get(p1.get("team"), {}), teams.get(p2.get("team"), {})
        c1_info = lookup_pl_club(str(t1.get("short_name") or t1.get("name") or ""))
        c2_info = lookup_pl_club(str(t2.get("short_name") or t2.get("name") or ""))
        n1 = _fa_name(f"{p1.get('first_name', '')} {p1.get('second_name', '')}".strip())
        n2 = _fa_name(f"{p2.get('first_name', '')} {p2.get('second_name', '')}".strip())
        cl1 = c1_info[0] if c1_info else str(t1.get("name") or "")
        cl2 = c2_info[0] if c2_info else str(t2.get("name") or "")
        cd1 = str(t1.get("short_name") or "PL1")[:3].upper()
        cd2 = str(t2.get("short_name") or "PL2")[:3].upper()
        col1, col2 = resolve_distinct_team_colors(
            c1_info[2] if c1_info else "#38BDF8",
            c2_info[2] if c2_info else "#E62E45",
        )
        g1, g2 = int(p1.get("goals_scored") or 0), int(p2.get("goals_scored") or 0)  # فیلتر بالا: ≥۱
        m1, m2 = int(p1["minutes"]), int(p2["minutes"])  # فیلتر بالا: ≥۱۸۰
        xg1, xg2 = _num(p1.get("expected_goals")), _num(p2.get("expected_goals"))
        xa1, xa2 = _num(p1.get("expected_assists")), _num(p2.get("expected_assists"))
        g90_1, g90_2 = g1 * 90.0 / m1, g2 * 90.0 / m2
        th1, th2 = _num(p1.get("threat")), _num(p2.get("threat"))
        cr1, cr2 = _num(p1.get("creativity")), _num(p2.get("creativity"))
        inf1, inf2 = _num(p1.get("influence")), _num(p2.get("influence"))
        bps1, bps2 = _num(p1.get("bps")), _num(p2.get("bps"))

        def _scorer_text(g, g90, xg, xa, th, bps, m, xa_tail):
            thesis = f"ثبت {g} گل" + (f" از امید گل {xg:.2f}" if xg is not None else "") + f" با نرخ {g90:.2f} گل در هر ۹۰ دقیقه"
            args = []
            if xg is not None:
                args.append(f"امید گل تجمعی {xg:.2f} و تفاضل تمام‌کنندگی {g - xg:+.2f} در فصل جاری")
            index = _join([
                f"شاخص تهدید مستقیم دروازه {th:.0f}" if th is not None else None,
                f"امتیاز فنی Opta BPS برابر {bps:.0f}" if bps is not None else None,
            ])
            if index:
                args.append(index)
            args.append(f"مشارکت تهاجمی با امید پاس گل {xa:.2f} {xa_tail}" if xa is not None else f"حضور {m} دقیقه‌ای در زمین")
            return thesis, args

        thesis1, args1 = _scorer_text(g1, g90_1, xg1, xa1, th1, bps1, m1, f"در کنار حضور {m1} دقیقه‌ای در زمین")
        thesis2, args2 = _scorer_text(g2, g90_2, xg2, xa2, th2, bps2, m2, f"در {m2} دقیقه بازی رسمی")
        hot_xg = f" و امید گل {xg1:.2f}" if xg1 is not None else ""
        if xg1 is not None and xg2 is not None:
            verdict = f"تا {gw_at}، {n1} با تفاضل گل-امیدگل {g1 - xg1:+.2f} و {n2} با {g2 - xg2:+.2f} دو سبک متفاوت تمام‌کنندگی در لیگ برتر ارائه داده‌اند."
        else:
            verdict = f"تا {gw_at}، {n1} با {g1} گل و {n2} با {g2} گل در صدر گلزنان لیگ برتر هستند."
        if cr1 is not None and cr2 is not None and cr1 < cr2:
            blind1 = f"شاخص خلاقیت {cr1:.0f} نشان می‌دهد وابستگی به تغذیه هم‌تیمی‌ها در بازی‌های بسته بالاست"
        elif xg1 is not None:
            blind1 = f"فشار حفظ نرخ تبدیل {g1 - xg1:+.2f} در هفته‌های فشرده پیش رو"
        else:
            blind1 = "فشار حفظ نرخ گلزنی در هفته‌های فشرده پیش رو"
        img1 = f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{p1['code']}.png" if p1.get("code") else None
        img2 = f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{p2['code']}.png" if p2.get("code") else None

        debates.append({
            "id": f"live_db_goldenboot_{p1.get('id')}_{p2.get('id')}",
            "is_live": True,
            "fit_score": 96,
            "category": "لیگ برتر انگلیس • کورس کفش طلا",
            "episode": gw_ep + f"دوئل زنده گلزنان",
            "title": f"خطرناک‌ترین تمام‌کننده فصل جاری لیگ برتر؛ {n1} یا {n2}؟",
            "highlight": "خطرناک‌ترین تمام‌کننده",
            "hotTake": f"{n1} با {g1} گل{hot_xg} در صدر جدول گلزنان ایستاده، اما {n2} با {g2} گل و نرخ {g90_2:.2f} گل در هر ۹۰ دقیقه جدی‌ترین تهدید برای کفش طلای این فصل است.",
            "tag": f"PREMIER LEAGUE{gw_tag} • GOLDEN BOOT DEBATE",
            "source": "Opta / FPL Live",
            "heat": None,
            "voteA": None,
            "voteTotal": "نظرسنجی باز",
            "cta": f"{n1} یا {n2}؟ کدام مهاجم کفش طلا را می‌برد؟",
            "verdict": verdict,
            **_radar([
                ("گلزنی", _pair(g1, g2)),
                ("امید گل xG", _pair(xg1, xg2)),
                ("تهدید دروازه", _pair(th1, th2)),
                ("خلاقیت", _pair(cr1, cr2)),
                ("اثرگذاری", _pair(inf1, inf2)),
                ("نرخ در ۹۰ دقیقه", _pair(g90_1, g90_2)),
            ]),
            "sideA": {
                "name": n1,
                "sub": f"{cl1} • {g1} گل در {m1} دقیقه",
                "code": cd1,
                "color": col1,
                "secondary": "#FFFFFF",
                "entityType": "person",
                "fpl_photo_code": str(p1.get("code") or ""),
                "img": img1,
                "thesis": thesis1,
                "args": args1,
                "statLabel": "گل زده زنده",
                "statVal": f"{g1} گل ({g90_1:.2f}/90)",
                "blindspot": blind1,
            },
            "sideB": {
                "name": n2,
                "sub": f"{cl2} • {g2} گل در {m2} دقیقه",
                "code": cd2,
                "color": col2,
                "secondary": "#FFFFFF",
                "entityType": "person",
                "fpl_photo_code": str(p2.get("code") or ""),
                "img": img2,
                "thesis": thesis2,
                "args": args2,
                "statLabel": "گل زده زنده",
                "statVal": f"{g2} گل ({g90_2:.2f}/90)",
                "blindspot": f"نیاز به کاهش فاصله گلزنی نسبت به صدر جدول ({g1 - g2} گل اختلاف)" if g1 > g2 else "مدیریت بار بدنی و حفظ ثبات در بازی‌های خارج از خانه",
            },
            "metrics": _metrics([
                ("تعداد گل فصل", g1, g2, "d"),
                ("امید گل (xG)", xg1, xg2, ".2f"),
                ("تهدید دروازه (Threat)", th1, th2, ".0f"),
                ("خلاقیت و بازی‌سازی", cr1, cr2, ".0f"),
            ]),
        })

    # 2. مناظره کورس قهرمانی بین دو تیم برتر جدول زنده (بر اساس امتیاز واقعی fixtures)
    if fixtures:
        pts_map: dict[int, dict[str, float]] = {tid: {"pts": 0, "gf": 0, "ga": 0, "w": 0, "cs": 0, "mp": 0} for tid in teams}
        for fx in fixtures:
            if not fx.get("finished"):
                continue
            th_id, ta_id = fx.get("team_h"), fx.get("team_a")
            sh, sa = fx.get("team_h_score"), fx.get("team_a_score")
            if th_id not in pts_map or ta_id not in pts_map or sh is None or sa is None:
                continue
            sh, sa = int(sh), int(sa)
            pts_map[th_id]["mp"] += 1
            pts_map[ta_id]["mp"] += 1
            pts_map[th_id]["gf"] += sh
            pts_map[th_id]["ga"] += sa
            pts_map[ta_id]["gf"] += sa
            pts_map[ta_id]["ga"] += sh
            if sa == 0:
                pts_map[th_id]["cs"] += 1
            if sh == 0:
                pts_map[ta_id]["cs"] += 1
            if sh > sa:
                pts_map[th_id]["pts"] += 3
                pts_map[th_id]["w"] += 1
            elif sa > sh:
                pts_map[ta_id]["pts"] += 3
                pts_map[ta_id]["w"] += 1
            else:
                pts_map[th_id]["pts"] += 1
                pts_map[ta_id]["pts"] += 1
        ranked = sorted(
            [tid for tid, st in pts_map.items() if st["mp"] > 0],
            key=lambda tid: (pts_map[tid]["pts"], pts_map[tid]["gf"] - pts_map[tid]["ga"], pts_map[tid]["gf"]),
            reverse=True,
        )
        if len(ranked) >= 2:
            id1, id2 = ranked[0], ranked[1]
            s1, s2 = pts_map[id1], pts_map[id2]
            t1, t2 = teams[id1], teams[id2]
            c1_info = lookup_pl_club(str(t1.get("short_name") or t1.get("name") or ""))
            c2_info = lookup_pl_club(str(t2.get("short_name") or t2.get("name") or ""))
            cl1 = c1_info[0] if c1_info else str(t1.get("name") or "")
            cl2 = c2_info[0] if c2_info else str(t2.get("name") or "")
            cd1 = str(t1.get("short_name") or "T1")[:3].upper()
            cd2 = str(t2.get("short_name") or "T2")[:3].upper()
            col1, col2 = resolve_distinct_team_colors(
                c1_info[2] if c1_info else "#EF0107",
                c2_info[2] if c2_info else "#38BDF8",
            )
            def _team_xg(tid: int) -> float | None:
                squad = [e for e in elements if e.get("team") == tid]
                values = [_num(e.get("expected_goals")) for e in squad]
                # بازیکنِ بازی‌کرده بدون xG → مجموع ناقص است، پس گزارش نمی‌شود
                if any(v is None and _num(e.get("minutes")) != 0 for e, v in zip(squad, values)):
                    return None
                known = [v for v in values if v is not None]
                return sum(known) if known else None

            xg1, xg2 = _team_xg(id1), _team_xg(id2)
            gd1, gd2 = int(s1["gf"] - s1["ga"]), int(s2["gf"] - s2["ga"])
            hot_xg = f" و امید گل تجمعی {xg2:.1f}" if xg2 is not None else ""
            attack1 = f"خط حمله مؤثر با {int(s1['gf'])} گل زده" + (f" و امید گل تجمعی {xg1:.1f}" if xg1 is not None else "")
            form2 = (f"امید گل تجمعی {xg2:.1f} و " if xg2 is not None else "") + f"تفاضل گل {gd2:+d} در {int(s2['mp'])} بازی"

            debates.append({
                "id": f"live_db_titlerace_{cd1}_{cd2}",
                "is_live": True,
                "fit_score": 98,
                "category": "لیگ برتر انگلیس • کورس قهرمانی",
                "episode": gw_ep + f"نبرد صدرنشینان",
                "title": f"مدعی اصلی جام قهرمانی این فصل؛ {cl1} یا {cl2}؟",
                "highlight": "مدعی اصلی جام قهرمانی",
                "hotTake": f"{cl1} با {int(s1['pts'])} امتیاز و تفاضل گل {gd1:+d} در صدر جدول ایستاده، اما {cl2} با {int(s2['pts'])} امتیاز{hot_xg} سایه‌به‌سایه صدرنشین را تعقیب می‌کند.",
                "tag": f"PREMIER LEAGUE{gw_tag} • TITLE RACE",
                "source": "Premier League / FPL Live",
                "heat": None,
                "voteA": None,
                "voteTotal": "نظرسنجی باز",
                "cta": f"جام قهرمانی به {cl1} می‌رسد یا {cl2}؟ رأیت را بنویس",
                "verdict": f"اختلاف {int(s1['pts'] - s2['pts'])} امتیازی تا {gw_at} نشان می‌دهد نبرد قهرمانی بین {cl1} و {cl2} تا هفته‌های پایانی نفس‌گیر خواهد بود.",
                **_radar([
                    ("امتیاز جدول", _pair(s1["pts"], s2["pts"])),
                    ("قدرت گلزنی", _pair(s1["gf"], s2["gf"])),
                    ("امید گل xG", _pair(xg1, xg2)),
                    ("استحکام دفاع", _pair_low(s1["ga"] / s1["mp"], s2["ga"] / s2["mp"])),
                    ("کلین‌شیت", _pair(s1["cs"], s2["cs"])),
                    ("نرخ پیروزی", (int(round(s1["w"] / s1["mp"] * 100)), int(round(s2["w"] / s2["mp"] * 100)))),
                ]),
                "sideA": {
                    "name": cl1,
                    "sub": f"رتبه ۱ جدول • {int(s1['pts'])} امتیاز",
                    "code": cd1,
                    "color": col1,
                    "secondary": "#FFFFFF",
                    "entityType": "team",
                    "img": None,
                    "thesis": f"صدرنشینی مقتدرانه با {int(s1['w'])} برد و تفاضل گل {gd1:+d} در {int(s1['mp'])} مسابقه",
                    "args": [
                        attack1,
                        f"ثبت {int(s1['cs'])} کلین‌شیت و دریافت تنها {int(s1['ga'])} گل خورده",
                        f"میانگین {s1['pts'] / max(1, s1['mp']):.2f} امتیاز در هر بازی لیگ برتر",
                    ],
                    "statLabel": "امتیاز زنده جدول",
                    "statVal": f"{int(s1['pts'])} امتیاز ({gd1:+d})",
                    "blindspot": "حفظ تمرکز زیر فشار صدرنشینی و مدیریت مصدومیت‌ها در نیم‌فصل دوم",
                },
                "sideB": {
                    "name": cl2,
                    "sub": f"رتبه ۲ جدول • {int(s2['pts'])} امتیاز",
                    "code": cd2,
                    "color": col2,
                    "secondary": "#FFFFFF",
                    "entityType": "team",
                    "img": None,
                    "thesis": f"تعقیب بی‌وقفه صدر با {int(s2['w'])} برد و {int(s2['gf'])} گل زده",
                    "args": [
                        form2,
                        f"ثبت {int(s2['cs'])} کلین‌شیت و دریافت {int(s2['ga'])} گل تا اینجای فصل",
                        f"میانگین {s2['pts'] / max(1, s2['mp']):.2f} امتیاز در هر مسابقه",
                    ],
                    "statLabel": "امتیاز زنده جدول",
                    "statVal": f"{int(s2['pts'])} امتیاز ({gd2:+d})",
                    "blindspot": f"جبران اختلاف {int(s1['pts'] - s2['pts'])} امتیازی در تقابل‌های مستقیم پیش رو",
                },
                "metrics": _metrics([
                    ("امتیاز جدول زنده", s1["pts"], s2["pts"], ".0f"),
                    ("گل زده فصل", s1["gf"], s2["gf"], ".0f"),
                    ("امید گل تیمی (xG)", xg1, xg2, ".1f"),
                    ("تعداد کلین‌شیت", s1["cs"], s2["cs"], ".0f"),
                ]),
            })

    # 3. مناظره بهترین بازی‌ساز زنده فصل
    creators = sorted(
        [e for e in elements if int(e.get("minutes") or 0) >= 180 and float(e.get("creativity") or 0.0) > 10
         and _num(e.get("expected_assists")) is not None and _num(e.get("assists")) is not None],
        key=lambda x: (float(x.get("expected_assists") or 0.0), float(x.get("creativity") or 0.0)),
        reverse=True,
    )
    if len(creators) >= 2:
        p1, p2 = creators[0], creators[1]
        t1, t2 = teams.get(p1.get("team"), {}), teams.get(p2.get("team"), {})
        c1_info = lookup_pl_club(str(t1.get("short_name") or t1.get("name") or ""))
        c2_info = lookup_pl_club(str(t2.get("short_name") or t2.get("name") or ""))
        n1 = _fa_name(f"{p1.get('first_name', '')} {p1.get('second_name', '')}".strip())
        n2 = _fa_name(f"{p2.get('first_name', '')} {p2.get('second_name', '')}".strip())
        cl1 = c1_info[0] if c1_info else str(t1.get("name") or "")
        cl2 = c2_info[0] if c2_info else str(t2.get("name") or "")
        cd1 = str(t1.get("short_name") or "CR1")[:3].upper()
        cd2 = str(t2.get("short_name") or "CR2")[:3].upper()
        col1, col2 = resolve_distinct_team_colors(
            c1_info[2] if c1_info else "#38BDF8",
            c2_info[2] if c2_info else "#F59E0B",
        )
        a1, a2 = int(p1["assists"]), int(p2["assists"])  # فیلتر بالا: موجود
        xa1, xa2 = float(p1["expected_assists"]), float(p2["expected_assists"])
        cr1, cr2 = float(p1["creativity"]), float(p2["creativity"])
        inf1, inf2 = _num(p1.get("influence")), _num(p2.get("influence"))
        g1, g2 = _num(p1.get("goals_scored")), _num(p2.get("goals_scored"))
        m1, m2 = int(p1["minutes"]), int(p2["minutes"])

        def _creator_args(a, xa, g, inf, m, club):
            goals = f" و {g:.0f} گل زده" if g is not None else ""
            args = [f"ثبت {a} پاس گل رسمی{goals} در {m} دقیقه بازی"]
            if inf is not None:
                args.append(f"شاخص اثرگذاری کلی (Influence) برابر {inf:.0f} در ترکیب {club}")
            args.append(f"میانگین {xa * 90 / m:.2f} امید پاس گل در هر ۹۰ دقیقه")
            return args

        img1 = f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{p1['code']}.png" if p1.get("code") else None
        img2 = f"https://resources.premierleague.com/premierleague/photos/players/250x250/p{p2['code']}.png" if p2.get("code") else None

        debates.append({
            "id": f"live_db_playmaker_{p1.get('id')}_{p2.get('id')}",
            "is_live": True,
            "fit_score": 92,
            "category": "لیگ برتر انگلیس • مغزهای متفکر",
            "episode": gw_ep + f"دوئل بازی‌سازان",
            "title": f"بهترین بازی‌ساز فصل جاری لیگ برتر؛ {n1} یا {n2}؟",
            "highlight": "بهترین بازی‌ساز",
            "hotTake": f"{n1} با امید پاس گل {xa1:.2f} و شاخص خلاقیت {cr1:.0f} پیشتاز خلق موقعیت است، اما {n2} با {a2} پاس گل و امید پاس گل {xa2:.2f} رقیب شانه به شانه اوست.",
            "tag": f"PREMIER LEAGUE{gw_tag} • PLAYMAKER DUEL",
            "source": "Opta / FPL Live",
            "heat": None,
            "voteA": None,
            "voteTotal": "نظرسنجی باز",
            "cta": f"بازی‌سازی {n1} را ترجیح می‌دهی یا {n2}؟",
            "verdict": f"هر دو بازیکن با خلق موقعیت پیوسته ({xa1:.2f} مقابل {xa2:.2f} xA) موتور تهاجمی تیم خود در فصل جاری بوده‌اند.",
            **_radar([
                ("امید پاس گل xA", _pair(xa1, xa2)),
                ("پاس گل", _pair(a1, a2)),
                ("خلاقیت", _pair(cr1, cr2)),
                ("اثرگذاری", _pair(inf1, inf2)),
                ("گلزنی", _pair(g1, g2)),
                ("ثبات دقایق", _pair(m1, m2)),
            ]),
            "sideA": {
                "name": n1,
                "sub": f"{cl1} • {a1} پاس گل و {xa1:.2f} xA",
                "code": cd1,
                "color": col1,
                "secondary": "#FFFFFF",
                "entityType": "person",
                "fpl_photo_code": str(p1.get("code") or ""),
                "img": img1,
                "thesis": f"خلق موقعیت مستمر با امید پاس گل {xa1:.2f} و شاخص خلاقیت {cr1:.0f}",
                "args": _creator_args(a1, xa1, g1, inf1, m1, cl1),
                "statLabel": "امید پاس گل زنده",
                "statVal": f"{xa1:.2f} xA ({a1} پاس)",
                "blindspot": "وابستگی تبدیل پاس‌های کلیدی به دقت تمام‌کنندگان خط حمله",
            },
            "sideB": {
                "name": n2,
                "sub": f"{cl2} • {a2} پاس گل و {xa2:.2f} xA",
                "code": cd2,
                "color": col2,
                "secondary": "#FFFFFF",
                "entityType": "person",
                "fpl_photo_code": str(p2.get("code") or ""),
                "img": img2,
                "thesis": f"بازی‌سازی مؤثر با امید پاس گل {xa2:.2f} و شاخص خلاقیت {cr2:.0f}",
                "args": _creator_args(a2, xa2, g2, inf2, m2, cl2),
                "statLabel": "امید پاس گل زنده",
                "statVal": f"{xa2:.2f} xA ({a2} پاس)",
                "blindspot": "فشار یارگیری فشرده رقبا در نیم‌فضاهای میانی",
            },
            "metrics": _metrics([
                ("امید پاس گل (xA)", xa1, xa2, ".2f"),
                ("شاخص خلاقیت", cr1, cr2, ".0f"),
                ("تعداد پاس گل", a1, a2, "d"),
                ("اثرگذاری کلی", inf1, inf2, ".0f"),
            ]),
        })

    return debates


def extract_news_debate_candidate(
    *,
    title: str,
    description: str,
    source_name: str,
    source_url: str = "",
    image_url: str | None = None,
    default_comp: str = "فوتبال اروپا",
) -> dict[str, Any] | None:
    """استخراج سوژه مناظره واقعی از اخبار داغ فوتبال (VAR، تقابل دو تیم، فشار سرمربی، نقل‌وانتقالات)."""
    t = _clean(title)
    d = _clean(description)
    if not t or not _is_soccer(t, d):
        return None

    low = f"{t} {d}".lower()
    # تشخیص کلیدواژه‌های مناظره و بحث داغ
    is_var = bool(re.search(r"\bvar\b", low)) or any(k in low for k in ("referee", "penalty", "red card", "offside", "controversy"))
    is_mgr = any(k in low for k in ("sacked", "sack", "pressure", "under fire", "future", "should stay", "job"))
    is_transfer = any(k in low for k in ("transfer", "bid", "sign", "price tag", "worth", "release clause"))
    is_clash = any(k in low for k in (" vs ", " v ", "versus", "title race", "better", "who should", "debate", "rivals"))

    matched_clubs: list[tuple[str, str, str]] = []
    seen_codes: set[str] = set()
    for ck, cfa, ccode, ccol in _CLUB_MAP:
        if ck in low and ccode not in seen_codes:
            seen_codes.add(ccode)
            matched_clubs.append((cfa, ccode, ccol))
            if len(matched_clubs) >= 2:
                break

    score = 0
    if len(matched_clubs) == 2:
        score += 35
    if is_var or is_mgr or is_clash:
        score += 30
    elif is_transfer:
        score += 22
    if "?" in t or any(k in low for k in ("should", "could", "debate", "verdict", "why")):
        score += 20
    if image_url:
        score += 10

    if score < 48:
        return None

    hid = hashlib.sha1(f"{source_name}|{t}".encode("utf-8", errors="ignore"), usedforsecurity=False).hexdigest()[:10]

    if len(matched_clubs) == 2:
        (n1, cd1, c1), (n2, cd2, c2) = matched_clubs[0], matched_clubs[1]
        col1, col2 = resolve_distinct_team_colors(c1, c2)
        cat = f"{default_comp} • تقابل داغ"
        ep = "مناظره زنده رسانه‌ای"
        q_title = f"کدام تیم در نبرد {n1} و {n2} دست بالا را دارد؟"
        hl = f"{n1} و {n2}"
        side_a = {
            "name": n1, "sub": "برتری تاکتیکی و ساختاری", "code": cd1, "color": col1, "secondary": "#FFFFFF", "entityType": "team", "img": None,
            "thesis": f"ساختار منسجم‌تر و کنترل جریان بازی در لحظات کلیدی به سود {n1}",
            "args": [f"آمادگی بالای مهره‌های کلیدی {n1} در هفته‌های اخیر", f"برتری در مدیریت ریتم مسابقه و خلق موقعیت‌های باکیفیت", "ثبات ساختاری در فاز انتقال دفاع به حمله"],
            "statLabel": "", "statVal": "",
            "blindspot": f"آسیب‌پذیری در فضاهای پشت خط دفاعی برابر ضدحملات سریع {n2}",
        }
        side_b = {
            "name": n2, "sub": "کیفیت فردی و توان تغییر بازی", "code": cd2, "color": col2, "secondary": "#FFFFFF", "entityType": "team", "img": None,
            "thesis": f"کیفیت فردی و توان تغییر جریان مسابقه در لحظات حساس به سود {n2}",
            "args": [f"انگیزه بالا و تهدید مستقیم دروازه از سوی خط حمله {n2}", "توانایی بهره‌برداری از اشتباهات فردی و ضربات ایستگاهی", "شخصیت تیمی در بازی‌های بزرگ و پرفشار"],
            "statLabel": "", "statVal": "",
            "blindspot": f"چالش مهار پرس از بالای {n1} در نیمه اول مسابقه",
        }
        verdict = f"گزارش زنده {source_name} تقابل {n1} و {n2} را به یکی از داغ‌ترین بحث‌های روز فوتبال اروپا تبدیل کرده است."
    elif is_var:
        club_lbl = matched_clubs[0][0] if matched_clubs else default_comp
        cat = f"{default_comp} • جنجال داوری و VAR"
        ep = "دادگاه داوری زنده"
        q_title = f"جنجال داوری در {club_lbl}؛ تصمیم درست قانون یا اشتباه پرهزینه؟"
        hl = "جنجال داوری"
        side_a = {
            "name": "موافق تصمیم داور", "sub": "انطباق با پروتکل VAR و قانون", "code": "PRO", "color": "#38BDF8", "secondary": "#FFFFFF", "entityType": "stance", "img": None,
            "thesis": "تصمیم داور مطابق متن صریح قانون و بازبینی تصاویر VAR بوده است",
            "args": ["شفافیت پروتکل داوری در صحنه‌های حساس محوطه جریمه", "اولویت اجرای یکسان قانون بر هیجان لحظه‌ای سکوها", "کاهش خطای آشکار انسانی با تکیه بر بازبینی ویدیویی"],
            "statLabel": "شدت واکنش", "statVal": "داغ و جنجالی",
            "blindspot": "تفسیرپذیری برخی صحنه‌های ۵۰-۵۰ حتی با بازبینی چندباره",
        }
        side_b = {
            "name": "منتقد تصمیم داور", "sub": "اعتراض به ریتم و تفسیر سخت‌گیرانه", "code": "CON", "color": "#E62E45", "secondary": "#FFFFFF", "img": None,
            "thesis": "تفسیر بیش‌ازحد سخت‌گیرانه روح طبیعی فوتبال و عدالت بازی را مخدوش کرد",
            "args": ["تغییر سرنوشت نتیجه با یک تصمیم میلیمتری و بحث‌برانگیز", "نبود یکنواختی در تصمیم‌های مشابه طی هفته‌های اخیر", "توقف طولانی مسابقه و افت تمرکز بازیکنان"],
            "statLabel": "موج انتقادات", "statVal": "بالا",
            "blindspot": "نبود راهکار جایگزین بدون خطا برای صحنه‌های سریع محوطه",
        }
        verdict = f"بحث داغ داوری که در {source_name} بازتاب گسترده‌ای داشته، دوباره استانداردهای VAR را زیر ذره‌بین برده است."
    else:
        club_lbl = matched_clubs[0][0] if matched_clubs else default_comp
        cd = matched_clubs[0][1] if matched_clubs else "XGP"
        cat = f"{default_comp} • پرونده داغ روز"
        ep = "مناظره زنده رسانه‌ای"
        q_title = f"چالش بزرگ در {club_lbl}؛ تداوم مسیر فعلی یا تغییر فوری؟"
        hl = "چالش بزرگ"
        side_a = {
            "name": "حمایت از ثبات", "sub": f"تداوم پروژه در {club_lbl}", "code": cd, "color": "#10B981", "secondary": "#FFFFFF", "entityType": "team", "img": None,
            "thesis": "ثبات فنی و اعتماد به پروژه میان‌مدت تنها مسیر بازگشت به اوج است",
            "args": ["تغییرات شتاب‌زده در میانه فصل معمولاً بحران را عمیق‌تر می‌کند", "شاخص‌های زیربنایی تیم ظرفیت بهبود در هفته‌های آینده را دارد", "نیاز به زمان برای هماهنگی کامل ترکیب و ایده‌های تاکتیکی"],
            "statLabel": "رویکرد تحلیلی", "statVal": "پروژه بلندمدت",
            "blindspot": "کمبود صبر هواداران و فشار شدید جدول در صورت تداوم افت نتایج",
        }
        side_b = {
            "name": "ضرورت تغییر فوری", "sub": "شوک فنی و بازنگری سریع", "code": "CHG", "color": "#E62E45", "secondary": "#FFFFFF", "img": None,
            "thesis": "برای نجات فصل، تصمیم قاطع و تغییر رویکرد پیش از دیر شدن ضروری است",
            "args": ["افت محسوس نتایج و کاهش اعتمادبه‌نفس تیم در بازی‌های حساس", "فرصت محدود جدول برای جبران امتیازات ازدست‌رفته", "نیاز به شوک روانی و اصلاح فوری ساختار تاکتیکی"],
            "statLabel": "فشار رسانه‌ای", "statVal": "بحرانی",
            "blindspot": "ریسک نبود گزینه جایگزین آماده و هزینه‌های سنگین تغییر میانه فصل",
        }
        verdict = f"پرونده داغ {club_lbl} به نقل از {source_name} دو نگاه کاملاً متضاد را میان هواداران و کارشناسان شکل داده است."

    return {
        "id": f"live_db_news_{hid}",
        "is_live": True,
        "fit_score": min(95, score),
        "category": cat,
        "episode": ep,
        "title": q_title,
        "highlight": hl,
        "hotTake": f"{t}. {d[:140]}".strip(),
        "tag": f"{source_name.upper()} • LIVE DEBATE",
        "source": source_name,
        "source_url": source_url,
        # تصمیم مالک ۱ + قانون null != 0 (G4-01): نظرسنجی، رادار و متریک بدون دادهٔ واقعی جعل نمی‌شود
        "heat": None,
        "voteA": None,
        "voteTotal": "نظرسنجی باز XGPedia",
        "cta": "تو کدام جبهه را انتخاب می‌کنی؟ نظرت را بنویس",
        "verdict": verdict,
        "radarLabels": [],
        "radarA": [],
        "radarB": [],
        "sideA": side_a,
        "sideB": side_b,
        "metrics": [],
    }


def _fetch_news_debates(timeout: float = 6.0) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    # RSS
    for src_name, url in _DEBATE_RSS_FEEDS:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/rss+xml,application/xml,text/xml"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read(450_000)
            root = safe_xml_fromstring(raw)
            for it in root.findall(".//item")[:22]:
                title = (it.findtext("title") or "").strip()
                desc = (it.findtext("description") or "").strip()
                link = (it.findtext("link") or "").strip()
                img = None
                for ch in it:
                    tg = ch.tag.lower()
                    if tg.endswith(("thumbnail", "content")) or tg == "enclosure":
                        u = ch.attrib.get("url")
                        if u and u.startswith("http"):
                            img = u
                            break
                cand = extract_news_debate_candidate(title=title, description=desc, source_name=src_name, source_url=link, image_url=img)
                if cand:
                    out.append(cand)
        except Exception as e:
            log.warning("Debate RSS failed (%s): %s", src_name, e)
    # ESPN Soccer
    for slug, comp_fa in _DEBATE_ESPN_FEEDS:
        try:
            url = f"https://site.api.espn.com/apis/site/v2/sports/soccer/{slug}/news?limit=15"
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read(450_000).decode("utf-8", errors="replace"))
            for art in (data.get("articles") or [])[:15]:
                if not isinstance(art, dict):
                    continue
                title = str(art.get("headline") or "").strip()
                desc = str(art.get("description") or "").strip()
                links = art.get("links") or {}
                link = str(((links.get("web") or {}).get("href")) or "") if isinstance(links, dict) else ""
                imgs = art.get("images") or []
                img = str(imgs[0].get("url") or "") if (isinstance(imgs, list) and imgs and isinstance(imgs[0], dict)) else None
                cand = extract_news_debate_candidate(
                    title=title, description=desc, source_name="ESPN Soccer", source_url=link, image_url=img, default_comp=comp_fa,
                )
                if cand:
                    out.append(cand)
        except Exception as e:
            log.warning("Debate ESPN failed (%s): %s", slug, e)
    return out


def fetch_live_debate_items(*, force_refresh: bool = False, max_items: int = 10) -> list[dict[str, Any]]:
    """جستجوی زنده و پیشنهاد برترین مناظره‌های واقعی فوتبال (ترکیب FPL داده‌محور + اخبار داغ)."""
    now = time.time()
    if not force_refresh and _DEBATE_CACHE["items"] and (now - _DEBATE_CACHE["ts"]) < _CACHE_TTL_SEC:
        return [dict(x) for x in _DEBATE_CACHE["items"]]

    items: list[dict[str, Any]] = []
    items.extend(build_fpl_live_debates())
    items.extend(_fetch_news_debates())

    seen: set[str] = set()
    uniq: list[dict[str, Any]] = []
    for it in sorted(items, key=lambda x: (int(x.get("fit_score") or 0), int(x.get("heat") or 0)), reverse=True):
        k = str(it.get("title") or "").strip().lower()[:45]
        if not k or k in seen:
            continue
        seen.add(k)
        uniq.append(it)
        if len(uniq) >= max_items:
            break

    if uniq:
        _DEBATE_CACHE["ts"] = now
        _DEBATE_CACHE["items"] = [dict(x) for x in uniq]
    return uniq


def list_all_debate_items(*, include_live: bool = True, force_refresh: bool = False) -> dict[str, list[dict[str, Any]]]:
    """برگرداندن جداگانه مناظره‌های زنده و پریست‌ها."""
    presets = load_debate_presets()
    live = fetch_live_debate_items(force_refresh=force_refresh) if include_live else []
    return {"live": live, "presets": presets}


def _download_img_uri(url: str | None, timeout: float = 6.0) -> str | None:
    u = str(url or "").strip()
    if not u:
        return None
    if u.startswith("data:image/"):
        return u
    if not u.startswith(("http://", "https://")):
        return None
    try:
        req = urllib.request.Request(u, headers={"User-Agent": USER_AGENT, "Accept": "image/*,*/*;q=0.8"})
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read(3 * 1024 * 1024)
            if len(raw) < 1200:
                return None
            ct = str(resp.headers.get("Content-Type") or "image/png").split(";")[0].strip().lower()
            if not ct.startswith("image/"):
                ct = "image/png"
            return f"data:{ct};base64,{base64.b64encode(raw).decode('ascii')}"
    except Exception:
        return None


def hydrate_debate_item(item: dict[str, Any]) -> dict[str, Any]:
    """تکمیل نهایی آیتم مناظره پیش از رندر آفلاین (لوگوی واقعی تیم‌ها، پرتره دقیق اشخاص و ترجمه فارسی)."""
    from src.xgpedia.providers.player_profile_free import PL_PHOTO_URLS
    out = json.loads(json.dumps(item, ensure_ascii=False))
    for side_key in ("sideA", "sideB"):
        side = out.get(side_key)
        if not isinstance(side, dict):
            continue
        ent_type = str(side.get("entityType") or "").lower()
        # اگر طرف مناظره تیم/باشگاه باشد هرگز عکس خبری اشتباه روی آن گذاشته نشود (باید لوگوی باشگاه نمایش داده شود)
        if ent_type == "team" or (not ent_type and lookup_pl_club(str(side.get("name") or "")) is not None):
            side["entityType"] = "team"
            side["img"] = None
            continue
        # برای اشخاص (بازیکنان/مربیان): دانلود عکس دقیق با پشتیبان چندمسیره PL_PHOTO_URLS
        pcode = str(side.get("fpl_photo_code") or "").strip()
        img_u = str(side.get("img") or "").strip()
        if img_u.startswith(("http://", "https://")):
            dl = _download_img_uri(img_u)
            if not dl and pcode:
                for tmpl in PL_PHOTO_URLS:
                    dl = _download_img_uri(tmpl.format(code=pcode))
                    if dl:
                        break
            side["img"] = dl
        elif not img_u and pcode:
            for tmpl in PL_PHOTO_URLS:
                dl = _download_img_uri(tmpl.format(code=pcode))
                if dl:
                    side["img"] = dl
                    break
    ht = str(out.get("hotTake") or "").strip()
    if ht and _looks_mostly_english(ht):
        try:
            from src.xgpedia.editorial.llm_provider import generate_text
            res = generate_text(
                f"این ادعای داغ فوتبالی را به فارسی روان و مجله‌ای در حداکثر ۲ جمله ترجمه کن:\n{ht}",
                max_tokens=180,
            )
            if res and len(res.strip()) >= 15 and not _looks_mostly_english(res):
                out["hotTake"] = res.strip().strip('"\'«»')
        except Exception:
            pass
    return out
