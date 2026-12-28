"""PERF-02: جدول aliasها یک بار مرتب و کامپایل می‌شود؛ خروجی `league_by_name` همان قبلی است."""
from __future__ import annotations

import inspect
import re

from src.xgpedia.core import leagues


def _reference(name):
    if not name:
        return None
    low = str(name).strip().lower()
    if low in leagues._NAME_ALIASES:
        return leagues._NAME_ALIASES[low]
    for alias, spec in sorted(leagues._NAME_ALIASES.items(), key=lambda kv: len(kv[0]), reverse=True):
        if len(alias) >= 4 and re.search(rf"(?<!\w){re.escape(alias)}(?!\w)", low):
            return spec
    return None


def test_same_results_as_sorting_on_every_call() -> None:
    corpus: list = [None, "", "  ", "Unknown Cup", "EPLX", "my ucl night", "UEFA Europa Conference League"]
    for alias in leagues._NAME_ALIASES:
        corpus += [alias, alias.upper(), f"  {alias} ", f"{alias} - Matchday 5", f"x{alias}", f"2026 {alias}"]
    keys = list(leagues._NAME_ALIASES)
    corpus += [f"{a} / {b}" for a in keys[::3] for b in keys[::5]]  # دو alias: طولانی‌تر برنده است
    assert [leagues.league_by_name(c) for c in corpus] == [_reference(c) for c in corpus]


def test_no_sorting_inside_the_lookup() -> None:
    assert "sorted(" not in inspect.getsource(leagues.league_by_name)
