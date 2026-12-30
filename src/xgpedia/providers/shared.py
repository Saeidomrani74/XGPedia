"""کمک‌تابع‌های مشترک ارائه‌دهنده‌ها."""
from __future__ import annotations

import json
import time
from datetime import date
from pathlib import Path
from typing import Any


# کش منفی دریافت دارایی: کلید → زمان آخرین شکست (تعداد کلیدها به تعداد باشگاه‌ها محدود است)
FAILED_FETCH_TTL = 600.0
_FAILED_FETCHES: dict[str, float] = {}


def fetch_recently_failed(key: str) -> bool:
    failed_at = _FAILED_FETCHES.get(key)
    return failed_at is not None and time.monotonic() - failed_at < FAILED_FETCH_TTL


def mark_fetch_failed(key: str) -> None:
    _FAILED_FETCHES[key] = time.monotonic()


def read_json_list(path: Path) -> list[dict[str, Any]]:
    """فهرست JSON فایل پیش‌تنظیم؛ فایل نبوده یا خراب → فهرست خالی."""
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except Exception:
        return []


def transliterate_or_keep(name: str) -> str:
    """نام فارسی بازیکن؛ در صورت خطا همان نام ورودی."""
    try:
        from src.xgpedia.providers.injury_free import transliterate_player_name_fa

        return transliterate_player_name_fa(name)
    except Exception:
        return name


def days_apart(a: str, b: str) -> int:
    """فاصلهٔ روزشمار دو تاریخ ISO (ساعت نادیده گرفته می‌شود)."""
    return abs((date.fromisoformat(a[:10]) - date.fromisoformat(b[:10])).days)


def espn_final_label(status_type: dict[str, Any]) -> str:
    """برچسب پایان بازی ESPN: PEN (پنالتی)، AET (وقت اضافه) یا FT."""
    name = str(status_type.get("name") or "").upper()
    short = str(status_type.get("shortDetail") or "").strip().upper()
    if name == "STATUS_FINAL_PEN" or short in ("FT-PENS", "PEN"):
        return "PEN"
    if name == "STATUS_FINAL_AET" or short == "AET":
        return "AET"
    return "FT"


def _shootout_score(competitor: dict[str, Any]) -> int | None:
    raw = competitor.get("shootoutScore")
    if isinstance(raw, bool):
        return None
    try:
        val = float(raw)
    except (TypeError, ValueError):
        return None
    return int(val) if val >= 0 and val.is_integer() else None


def espn_shootout(home_c: dict[str, Any], away_c: dict[str, Any]) -> tuple[int, int] | None:
    """``shootoutScore`` دو تیم؛ نبوده، نامعتبر یا برابر = ``None`` (D234/D235)."""
    home, away = _shootout_score(home_c), _shootout_score(away_c)
    if home is None or away is None or home == away:
        return None
    return home, away
