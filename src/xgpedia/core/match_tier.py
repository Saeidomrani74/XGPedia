"""فیلتر اهمیت مسابقات (`Match Tier Filter`) و تشخیص خودکار الگوی تقویم (`Auto Calendar-Mode Detector` — `v0.96.0`).

فاز ۹ — گام ۲ (پیشنهاد ۲۰):
- دسته‌بندی هوشمند مسابقات به ۳ سطح (`Tier 1`: دربی/فینال/Big-Club/UCL، `Tier 2`: لیگ‌های معتبر، `Tier 3`: سایر)
  برای جلوگیری از شلوغی کانال در روزهای پرمسابقهٔ شنبه و یکشنبه.
- تشخیص خودکار الگوی هفته (`standard_1m`, `congested_2m`, `league_plus_cup`, `league_plus_euro`)
  و حالت ماه (`normal`, `fifa_break`, `off_season`) از روی جدول `fixtures` در ۷ تا ۱۴ روز آینده،
  با احترام به لغو دستی ادمین در `/routines`.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import sqlite3
from pathlib import Path
from typing import Any

from src.xgpedia.config import canonical_team_name

def _build_tehran_tz():
    try:
        from zoneinfo import ZoneInfo

        return ZoneInfo("Asia/Tehran")
    except Exception:
        return timezone(timedelta(hours=3, minutes=30))


_TEHRAN_TZ = _build_tehran_tz()

# باشگاه‌های تراز اول اروپا و ایران برای تشخیص تقابل‌های بزرگ (Tier 1)
ELITE_CLUBS: frozenset[str] = frozenset(
    {
        "Arsenal",
        "Chelsea",
        "Liverpool",
        "Manchester City",
        "Manchester United",
        "Tottenham Hotspur",
        "Real Madrid",
        "Barcelona",
        "Atlético Madrid",
        "Bayern Munich",
        "Borussia Dortmund",
        "Inter Milan",
        "AC Milan",
        "Juventus",
        "Napoli",
        "Paris Saint-Germain",
        "Persepolis",
        "Esteghlal",
    }
)

# دربی‌های کلاسیک (به‌صورت زوج‌های بدون ترتیب canonical)
CLASSIC_DERBIES: frozenset[frozenset[str]] = frozenset(
    {
        frozenset({"Arsenal", "Tottenham Hotspur"}),
        frozenset({"Arsenal", "Chelsea"}),
        frozenset({"Manchester City", "Manchester United"}),
        frozenset({"Liverpool", "Everton"}),
        frozenset({"Liverpool", "Manchester United"}),
        frozenset({"Real Madrid", "Barcelona"}),
        frozenset({"Real Madrid", "Atlético Madrid"}),
        frozenset({"Bayern Munich", "Borussia Dortmund"}),
        frozenset({"Inter Milan", "AC Milan"}),
        frozenset({"Inter Milan", "Juventus"}),
        frozenset({"AS Roma", "Lazio"}),
        frozenset({"Paris Saint-Germain", "Olympique de Marseille"}),
        frozenset({"Persepolis", "Esteghlal"}),
    }
)

TIER1_COMPETITIONS: frozenset[str] = frozenset({"CL"})
TIER2_COMPETITIONS: frozenset[str] = frozenset({"EL", "PL", "PD", "SA", "BL1", "FL1", "PGPL"})
CUP_COMPETITIONS: frozenset[str] = frozenset({"FAC", "EFL", "CDR", "DFB", "COPPA", "CDF", "CUP", "HAZFI"})

COMPETITION_PRIORITY: dict[str, int] = {
    "CL": 0,
    "EL": 1,
    "PL": 2,
    "PD": 3,
    "SA": 4,
    "BL1": 5,
    "FL1": 6,
    "PGPL": 7,
}


def _mget(match: Any, key: str, default: Any = None) -> Any:
    if isinstance(match, dict):
        return match.get(key, default)
    return getattr(match, key, default)


_NORM_ELITE: frozenset[str] | None = None
_NORM_DERBIES: frozenset[frozenset[str]] | None = None


def _normalized_sets() -> tuple[frozenset[str], frozenset[frozenset[str]]]:
    global _NORM_ELITE, _NORM_DERBIES
    if _NORM_ELITE is None or _NORM_DERBIES is None:
        _NORM_ELITE = frozenset(canonical_team_name(c) for c in ELITE_CLUBS)
        _NORM_DERBIES = frozenset(frozenset(canonical_team_name(c) for c in pair) for pair in CLASSIC_DERBIES)
    return _NORM_ELITE, _NORM_DERBIES


def _norm_comp_code(raw: Any) -> str:
    """تبدیل نام نمایشی یا کد رقابت (مثل Premier League / UEFA Champions League) به کد استاندارد FDO (G1-02)."""
    s = str(raw or "").strip()
    if not s:
        return ""
    up = s.upper()
    if up in TIER1_COMPETITIONS or up in TIER2_COMPETITIONS or up in CUP_COMPETITIONS:
        return up
    try:
        from src.xgpedia.core.leagues import league_by_name

        spec = league_by_name(s)
        if spec and getattr(spec, "code", None):
            return str(spec.code).upper()
    except Exception:
        pass
    low = s.lower()
    if "champions league" in low or "لیگ قهرمانان" in low:
        return "CL"
    if "europa league" in low or "لیگ اروپا" in low:
        return "EL"
    if "premier league" in low or "لیگ برتر انگلیس" in low:
        return "PL"
    if "persian gulf" in low or "خلیج فارس" in low or "pgpl" in low:
        return "PGPL"
    return up


def classify_match_tier(match: Any) -> tuple[int, str]:
    """تعیین سطح اهمیت مسابقه: `(tier: 1|2|3, reason_fa: str)`."""
    elite, derbies = _normalized_sets()
    comp = _norm_comp_code(_mget(match, "competition"))
    home_raw = str(_mget(match, "home_team") or _mget(match, "home_en") or _mget(match, "home") or "")
    away_raw = str(_mget(match, "away_team") or _mget(match, "away_en") or _mget(match, "away") or "")
    home_c = canonical_team_name(home_raw) if home_raw else ""
    away_c = canonical_team_name(away_raw) if away_raw else ""
    pair = frozenset({home_c, away_c}) if (home_c and away_c) else frozenset()

    stage = str(_mget(match, "stage") or _mget(match, "round") or "").lower()
    if any(tok in stage for tok in ("final", "semi-final", "quarter-final", "فینال", "نیمه‌نهایی")):
        return 1, "مرحله حذفی / فینال"
    if pair in derbies:
        return 1, "دربی کلاسیک"
    if home_c in elite and away_c in elite:
        return 1, "تقابل دو تیم تراز اول"
    if comp in TIER1_COMPETITIONS:
        return 1, "لیگ قهرمانان اروپا"
    if comp in TIER2_COMPETITIONS or home_c in elite or away_c in elite:
        return 2, "لیگ معتبر / تیم مطرح"
    return 3, "سایر مسابقات"


def select_matches_by_tier(
    matches: list[Any],
    *,
    max_matches: int = 4,
    drop_tier3_when_busy: bool = True,
    kickoff_key_fn: Any = None,
) -> list[Any]:
    """مرتب‌سازی و فیلتر مسابقات روز بر اساس `Tier 1 -> Tier 2 -> Tier 3` و اولویت رقابت."""
    if not matches:
        return []
    scored: list[tuple[int, int, str, Any]] = []
    for idx, m in enumerate(matches):
        tier, _ = classify_match_tier(m)
        comp = str(_mget(m, "competition") or "").strip().upper()
        c_prio = COMPETITION_PRIORITY.get(comp, 50)
        ko_s = str(kickoff_key_fn(m) if kickoff_key_fn else (_mget(m, "kickoff_utc") or _mget(m, "kickoff_tehran") or f"{idx:04d}"))
        scored.append((tier, c_prio, ko_s, m))

    scored.sort(key=lambda x: (x[0], x[1], x[2]))
    if drop_tier3_when_busy:
        t12 = [row for row in scored if row[0] <= 2]
        if len(t12) >= max_matches:
            scored = t12
    return [row[3] for row in scored[:max_matches]]


def detect_calendar_mode_from_fixtures(
    *,
    now_dt: datetime | None = None,
    db_path: Path | None = None,
) -> dict[str, Any]:
    """تشخیص خودکار `week_pattern` و `month_mode` بر اساس بازی‌های ۷ تا ۱۴ روز آینده در جدول `fixtures`."""
    now = now_dt or datetime.now(_TEHRAN_TZ)
    now_utc = now.astimezone(timezone.utc)
    win7_end = (now_utc + timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    win14_end = (now_utc + timedelta(days=14)).strftime("%Y-%m-%dT%H:%M:%SZ")
    win_start = now_utc.strftime("%Y-%m-%dT%H:%M:%SZ")

    rows7: list[dict[str, str]] = []
    rows14_count = 0

    if db_path is not None and Path(db_path).exists():
        conn = sqlite3.connect(str(db_path), timeout=10.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout = 10000")
        try:
            has_tbl = conn.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixtures'"
            ).fetchone()
            total_db_fixtures = 0
            if has_tbl:
                rtot = conn.execute("SELECT COUNT(*) AS cnt FROM fixtures").fetchone()
                total_db_fixtures = int(rtot["cnt"] or 0) if rtot else 0
                r7 = conn.execute(
                    "SELECT competition, kickoff_utc FROM fixtures WHERE kickoff_utc >= ? AND kickoff_utc <= ?",
                    (win_start, win7_end),
                ).fetchall()
                rows7 = [{"competition": _norm_comp_code(r["competition"]), "kickoff_utc": str(r["kickoff_utc"] or "")} for r in r7]
                r14 = conn.execute(
                    "SELECT COUNT(*) AS cnt FROM fixtures WHERE kickoff_utc >= ? AND kickoff_utc <= ?",
                    (win_start, win14_end),
                ).fetchone()
                rows14_count = int(r14["cnt"] or 0) if r14 else 0
        finally:
            conn.close()
    else:
        total_db_fixtures = 0

    comps7 = {r["competition"] for r in rows7 if r["competition"]}
    days7 = {r["kickoff_utc"][:10] for r in rows7 if len(r["kickoff_utc"]) >= 10}
    domestic7 = [r for r in rows7 if r["competition"] in {"PL", "PD", "SA", "BL1", "FL1", "PGPL"}]

    # ۱) تشخیص month_mode (G1-03: جدول خالی fixtures هرگز به عنوان fifa_break تلقی نشود)
    if total_db_fixtures == 0:
        month_mode = "normal"
        reason = "جدول fixtures هنوز همگام‌سازی نشده است؛ حالت پیش‌فرض normal حفظ شد."
    elif rows14_count == 0 and now.month in (6, 7):
        month_mode = "off_season"
        reason = "هیچ بازی باشگاهی در ۱۴ روز آینده در بازهٔ تابستان ثبت نشده است."
    elif len(domestic7) == 0 and len(rows7) == 0:
        month_mode = "fifa_break"
        reason = "در ۷ روز آینده بازی باشگاهی ثبت نشده است (احتمال فیفادی / تعطیلی موقت)."
    else:
        month_mode = "normal"
        reason = f"{len(rows7)} بازی در ۷ روز آینده شناسایی شد."

    # ۲) تشخیص week_pattern
    if comps7 & {"CL", "EL"}:
        week_pattern = "league_plus_euro"
    elif comps7 & CUP_COMPETITIONS:
        week_pattern = "league_plus_cup"
    elif len(domestic7) >= 12 and len(days7) >= 4:
        week_pattern = "congested_2m"
    else:
        week_pattern = "standard_1m"

    return {
        "week_pattern": week_pattern,
        "month_mode": month_mode,
        "matches_next_7d": len(rows7),
        "matches_next_14d": rows14_count,
        "competitions_7d": sorted(comps7),
        "reason_fa": reason,
    }
