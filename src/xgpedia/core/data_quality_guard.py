"""نگهبان دقت داده (`Data Quality Guard` — پیشنهاد ۲ نقشهٔ راه، v0.99.19).

بازی‌های پایان‌یافته‌ای را که بیش از ۱٫۵ ساعت از سوت پایانشان گذشته اما هنوز هیچ رکورد `expected_goals`
در جدول `fixture_statistics` ندارند شناسایی می‌کند و هشدار شفاف فارسی برای CLI و گزارش شبانه تولید می‌کند.
"""
from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any


def _parse_iso_utc(raw: str) -> datetime | None:
    s = str(raw or "").strip()
    if not s:
        return None
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        return dt.astimezone(timezone.utc) if dt.tzinfo else dt.replace(tzinfo=timezone.utc)
    except ValueError:
        return None


def find_finished_matches_missing_xg(
    *,
    min_hours_after_ft: float = 1.5,
    lookback_days: int = 7,
    now_utc: datetime | None = None,
    db_path: Path | str | None = None,
) -> list[dict[str, Any]]:
    """یافتن بازی‌های پایان‌یافتهٔ اخیر که بیش از `min_hours_after_ft` ساعت پس از پایان هنوز xG ندارند."""
    ref = now_utc or datetime.now(timezone.utc)
    # فرض معقول طول مسابقه (~۲ ساعت پس از kickoff) + min_hours_after_ft
    ft_cutoff = ref - timedelta(hours=2.0 + float(min_hours_after_ft))
    oldest_cutoff = ref - timedelta(days=max(1, int(lookback_days)))

    if db_path is not None:
        conn = sqlite3.connect(str(db_path))
        conn.row_factory = sqlite3.Row
        close_conn = True
    else:
        from src.xgpedia.config import ROOT

        default_db = ROOT / "data" / "dev.sqlite"
        if not default_db.exists():
            return []
        conn = sqlite3.connect(str(default_db))
        conn.row_factory = sqlite3.Row
        close_conn = True

    missing: list[dict[str, Any]] = []
    try:
        has_fx = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixtures'").fetchone()
        has_st = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='fixture_statistics'").fetchone()
        if not has_fx:
            return []
        rows = conn.execute(
            """
            SELECT *
            FROM fixtures
            WHERE status = 'finished'
            ORDER BY kickoff_utc DESC
            LIMIT 250
            """
        ).fetchall()
        for r in rows:
            ko = _parse_iso_utc(r["kickoff_utc"])
            if ko is None or ko > ft_cutoff or ko < oldest_cutoff:
                continue
            has_xg = False
            if has_st:
                cnt_r = conn.execute(
                    "SELECT COUNT(*) AS c FROM fixture_statistics WHERE fixture_id = ? AND metric = 'expected_goals'",
                    (r["fixture_id"],),
                ).fetchone()
                has_xg = bool(cnt_r and int(cnt_r["c"] or 0) > 0)
            if not has_xg:
                age_h = round(max(0.0, (ref - ko).total_seconds() / 3600.0 - 2.0), 1)
                missing.append({
                    "fixture_id": r["fixture_id"],
                    "competition": r["competition"] or "",
                    "home_team": r["home_team"] or "",
                    "away_team": r["away_team"] or "",
                    "kickoff_utc": r["kickoff_utc"] or "",
                    "score": (
                        f"{hg}-{ag}"
                        if (
                            (hg := (r["home_goals"] if "home_goals" in r.keys() else (r["home_score"] if "home_score" in r.keys() else None))) is not None
                            and (ag := (r["away_goals"] if "away_goals" in r.keys() else (r["away_score"] if "away_score" in r.keys() else None))) is not None
                        )
                        else "—"
                    ),
                    "hours_since_ft": age_h,
                })
    finally:
        if close_conn:
            conn.close()
    return missing


def format_data_quality_alert_fa(missing: list[dict[str, Any]]) -> str:
    """قالب‌بندی هشدار فارسی نگهبان دقت داده برای تلگرام یا CLI."""
    if not missing:
        return "✅ نگهبان دقت داده: تمام بازی‌های پایان‌یافتهٔ ۷ روز اخیر دارای xG ثبت‌شده هستند."
    lines = [
        f"⚠️ <b>نگهبان دقت داده (Data Quality Guard):</b> {len(missing)} بازی پایان‌یافته هنوز xG دریافت نکرده است:",
    ]
    for m in missing[:8]:
        lines.append(
            f"• [{m['competition']}] {m['home_team']} ({m['score']}) {m['away_team']} — حدود {m['hours_since_ft']} ساعت پس از پایان"
        )
    has_uefa = any("uefa" in str(m.get("competition") or "").lower() or "europa" in str(m.get("competition") or "").lower() for m in missing)
    if has_uefa:
        lines.append("💡 برای تکمیل xG یوفا: <code>python run.py sync-uefa-xg</code> | همگام‌سازی کل: <code>python run.py sync-results</code>")
    else:
        lines.append("💡 برای تلاش مجدد: <code>python run.py sync-results</code>")
    return "\n".join(lines)
