"""آمار بازیکن FPL برای یک fixture؛ `live.stats` جمع کل هفته است (D225)."""
from __future__ import annotations

from typing import Any

# شمارش‌هایی که `fixtures[].stats` برای هر بازی جدا می‌دهد؛ نبودن بازیکن در فهرست یعنی صفر واقعی
_PER_FIXTURE = ("goals_scored", "assists", "yellow_cards", "red_cards", "own_goals", "saves", "bonus", "bps")
# فقط جمع هفته منتشر می‌شوند و همگی نامنفی‌اند؛ پس تنها صفرِ هفته برای تک بازی معلوم است
_WEEKLY_ONLY = (
    "expected_goals", "expected_assists", "expected_goals_conceded", "threat", "creativity", "influence",
)


class SplitUnavailable(Exception):
    """بازیکن در دو بازی آمار دارد و `fixtures[].stats` این بازی در دست نیست."""


def _explain_values(entries: list[dict[str, Any]]) -> dict[str, Any]:
    return {
        str(s.get("identifier")): s.get("value")
        for ex in entries
        for s in ex.get("stats") or []
        if isinstance(s, dict)
    }


def fixture_stats(
    element: dict[str, Any],
    fixture_id: int,
    fixture: dict[str, Any] | None = None,
    *,
    conceded: int | None = None,
) -> dict[str, Any] | None:
    """`stats` بازیکن در همین بازی؛ `None` یعنی در آن حضور نداشته.

    وقتی کل آمار هفته از همین بازی است همان `stats` برمی‌گردد. وگرنه دقیقه از `explain`
    و شمارش‌ها از `fixtures[].stats` می‌آیند و xG بازی نامعلوم (`None`) است.
    """
    weekly = element.get("stats") if isinstance(element.get("stats"), dict) else {}
    explain = [ex for ex in element.get("explain") or [] if isinstance(ex, dict)]
    if not (fixture_id and explain):
        return dict(weekly)
    mine = [ex for ex in explain if int(ex.get("fixture") or 0) == int(fixture_id)]
    if not mine:
        return None
    others = [ex for ex in explain if int(ex.get("fixture") or 0) != int(fixture_id)]
    if not any(_explain_values(others).values()):
        return dict(weekly)

    here = _explain_values(mine)
    minutes = int(here.get("minutes") or 0)
    if minutes <= 0:
        return None
    blocks = {
        str(b.get("identifier")): b for b in (fixture or {}).get("stats") or [] if isinstance(b, dict)
    }
    if "bps" not in blocks:
        raise SplitUnavailable(f"element {element.get('id')} fixture {fixture_id}")

    pid = int(element.get("id") or 0)

    def _count(name: str) -> int:
        block = blocks.get(name) or {}
        rows = [*(block.get("h") or []), *(block.get("a") or [])]
        return sum(int(r.get("value") or 0) for r in rows if int(r.get("element") or 0) == pid)

    out: dict[str, Any] = {name: _count(name) for name in _PER_FIXTURE}
    out["minutes"] = minutes
    out["clean_sheets"] = int(bool(here.get("clean_sheets")) or (conceded == 0 and minutes >= 60))
    for name in _WEEKLY_ONLY:
        raw = weekly.get(name)
        out[name] = 0.0 if raw not in (None, "") and float(raw) == 0.0 else None
    # `starts` هم جمع هفته است: فقط «هیچ» یا «همهٔ بازی‌ها» وضعیت این بازی را معلوم می‌کند (D237)
    starts = weekly.get("starts")
    if starts not in (None, ""):
        games = sum(int(_explain_values([ex]).get("minutes") or 0) > 0 for ex in explain)
        if int(starts) == 0:
            out["starts"] = 0
        elif int(starts) >= games:
            out["starts"] = 1
    return out
