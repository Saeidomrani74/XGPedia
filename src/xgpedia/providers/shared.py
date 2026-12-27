"""کمک‌تابع‌های مشترک ارائه‌دهنده‌ها."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any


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
