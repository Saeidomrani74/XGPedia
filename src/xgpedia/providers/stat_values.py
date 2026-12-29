"""مقدارهای آماری جدول لیگ: نبوده یا نامعتبر `None` است، نه صفر (D206)."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any


def int_or_none(value: Any) -> int | None:
    """عدد منبع (۳۰.۰ یا "2")؛ نبوده یا نامعتبر `None` است."""
    try:
        return int(float(value))
    except (TypeError, ValueError, OverflowError):
        return None


def first_int(values: Mapping[str, Any], *keys: str) -> int | None:
    """نخستین کلید دارای عدد؛ صفر واقعی هم عدد است."""
    for key in keys:
        found = int_or_none(values.get(key))
        if found is not None:
            return found
    return None


def goal_diff(gf: int | None, ga: int | None) -> int | None:
    return gf - ga if gf is not None and ga is not None else None


def table_sort_key(team: Mapping[str, Any]) -> tuple[tuple[bool, int], ...]:
    """کلید مرتب‌سازی نزولی (امتیاز، تفاضل، گل زده)؛ نبوده آخر می‌آید."""
    gf = team.get("gf")
    values = (team.get("pts"), goal_diff(gf, team.get("ga")), gf)
    return tuple((v is not None, v or 0) for v in values)


def table_headline(teams: list[dict[str, Any]], round_label: str) -> dict[str, str]:
    """هفته و برچسب صدرنشین؛ بدون عددِ پشتوانه ادعایی ساخته نمی‌شود."""
    max_mp = max((t["mp"] for t in teams if t["mp"] is not None), default=None)
    pts, mp = teams[0]["pts"], teams[0]["mp"]
    return {
        "weekCode": "" if max_mp is None else f"W{max_mp}",
        "round": round_label if max_mp is None else f"{round_label} • هفته {max_mp}",
        "leaderTag": "" if pts is None or mp is None else f"صدرنشین فعلی با {pts} امتیاز از {mp} بازی",
    }
