"""تقویت پوشش لیگ اروپا و باشگاه‌های غیر ۵ لیگ معتبر (`UEFA Coverage Hardening` — پیشنهاد ۸، v0.99.23).

تکمیل پسینی (backfill) xG واقعی مسابقات پایان‌یافتهٔ UEFA Europa League / Champions League
که توسط نگهبان دقت داده (`data-quality-check`) بدون xG شناسایی شده‌اند، همراه با جدول هم‌ارزی
نام باشگاه‌های غیر Big-5 میان ESPN و FotMob و پشتیبان رسمی ESPN `/summary` `expectedGoals`.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any

from src.xgpedia.core.data_quality_guard import find_finished_matches_missing_xg

# نگاشت هم‌ارزی نام باشگاه‌های غیر ۵ لیگ برتر (یوفا) بین ESPN، FotMob و منابع اروپایی
UEFA_NON_BIG5_ALIASES: dict[str, str] = {
    "sparta prague": "sparta praha",
    "ac sparta prague": "sparta praha",
    "slavia prague": "slavia praha",
    "sk slavia prague": "slavia praha",
    "viktoria plzen": "plzen",
    "fc viktoria plzen": "plzen",
    "omonia nicosia": "omonia",
    "ac omonia": "omonia",
    "ac omonia nicosia": "omonia",
    "jagiellonia bialystok": "jagiellonia",
    "bodo glimt": "bodo glimt",
    "fk bodo glimt": "bodo glimt",
    "paok salonika": "paok",
    "paok thessaloniki": "paok",
    "olympiakos": "olympiacos",
    "olympiacos piraeus": "olympiacos",
    "red star belgrade": "crvena zvezda",
    "fk crvena zvezda": "crvena zvezda",
    "ferencvarosi": "ferencvaros",
    "ferencvarosi tc": "ferencvaros",
    "ludogorets razgrad": "ludogorets",
    "pfc ludogorets razgrad": "ludogorets",
    "union saint gilloise": "union st gilloise",
    "royale union saint gilloise": "union st gilloise",
    "sporting lisbon": "sporting cp",
    "sporting braga": "braga",
    "az alkmaar": "az",
    "nec nijmegen": "nec",
    "ofi crete": "ofi",
    "stade rennais": "rennes",
    "olympique lyonnais": "lyon",
    "lillestrom sk": "lillestrom",
    "scu torreense": "torreense",
    "sk sturm graz": "sturm graz",
    "rsc anderlecht": "anderlecht",
    "gnk dinamo zagreb": "dinamo zagreb",
    "bsc young boys": "young boys",
    "malmo ff": "malmo",
    "fc midtjylland": "midtjylland",
    "club brugge kv": "club brugge",
    "qarabag fk": "qarabag",
}


def normalize_uefa_club_key(raw_key: str) -> str:
    """تبدیل نام نرمال‌شدهٔ باشگاه‌های غیر ۵ لیگ برتر یوفا به کلید هم‌ارز واحد."""
    k = str(raw_key or "").strip().lower()
    return UEFA_NON_BIG5_ALIASES.get(k, k)


def is_uefa_competition(comp: str) -> bool:
    c = str(comp or "").strip().lower()
    return any(tok in c for tok in ("uefa", "europa", "champions", "conference", "ucl", "uel", "uecl"))


def uefa_espn_slug_for_competition(comp: str) -> str:
    c = str(comp or "").strip().lower()
    if "conference" in c or "uecl" in c:
        return "uefa.europa.conf"
    if "champions" in c or "ucl" in c:
        return "uefa.champions"
    return "uefa.europa"


def backfill_missing_uefa_xg(
    *,
    lookback_days: int = 14,
    limit: int = 25,
    allow_playwright: bool = False,
    now_utc: datetime | None = None,
    db_path: Path | str | None = None,
    enrich_fn: Any = None,
    progress_cb: Any = None,
) -> dict[str, Any]:
    """تکمیل پسینی xG واقعی برای بازی‌های پایان‌یافتهٔ لیگ اروپا/قهرمانان که هنوز xG ندارند."""
    missing = find_finished_matches_missing_xg(
        min_hours_after_ft=1.0,
        lookback_days=lookback_days,
        now_utc=now_utc,
        db_path=db_path,
    )
    uefa_missing = [m for m in missing if is_uefa_competition(m.get("competition", ""))][: max(1, int(limit))]

    if enrich_fn is None:
        from src.xgpedia.workflows.post_match import enrich_post_match_fixture as enrich_fn

    enriched: list[dict[str, Any]] = []
    still_missing: list[dict[str, Any]] = []
    total = len(uefa_missing)
    for idx, m in enumerate(uefa_missing, 1):
        fid = str(m["fixture_id"])
        label = f"[{m.get('competition', '')}] {m.get('home_team', '')} vs {m.get('away_team', '')}"
        try:
            res = enrich_fn(fid, allow_playwright=allow_playwright)
        except Exception as exc:
            err_s = f"{type(exc).__name__}: {exc}"[:120]
            still_missing.append({**m, "error": err_s})
            if progress_cb is not None:
                progress_cb(f"[{idx}/{total}] ❌ {label} ({err_s})")
            continue
        if isinstance(res, dict) and (res.get("xg_ok") or res.get("understat") or res.get("enriched")):
            enriched.append(m)
            if progress_cb is not None:
                progress_cb(f"[{idx}/{total}] ✅ {label}")
        else:
            still_missing.append(m)
            if progress_cb is not None:
                progress_cb(f"[{idx}/{total}] ⚠️ {label} (بدون xG)")

    return {
        "checked": len(uefa_missing),
        "enriched_count": len(enriched),
        "still_missing_count": len(still_missing),
        "enriched": enriched,
        "still_missing": still_missing,
    }


def format_uefa_xg_backfill_report_fa(report: dict[str, Any]) -> str:
    """گزارش فارسی اجرای دستور `python run.py sync-uefa-xg`."""
    checked = int(report.get("checked") or 0)
    ok_n = int(report.get("enriched_count") or 0)
    miss_n = int(report.get("still_missing_count") or 0)
    if checked == 0:
        return "✅ پوشش یوفا: هیچ بازی پایان‌یافتهٔ لیگ اروپا/قهرمانان بدون xG یافت نشد."
    lines = [
        f"🇪🇺 <b>تکمیل پوشش xG یوفا:</b> {checked} بازی بررسی شد | ✅ تکمیل‌شده: {ok_n} | ⚠️ هنوز بدون xG: {miss_n}"
    ]
    for m in (report.get("still_missing") or [])[:8]:
        lines.append(f"• [{m.get('competition')}] {m.get('home_team')} vs {m.get('away_team')}")
    if miss_n > 0:
        lines.append("💡 برای تلاش با مرورگر FotMob: <code>python run.py sync-uefa-xg --playwright</code>")
    return "\n".join(lines)
