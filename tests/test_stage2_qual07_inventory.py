"""QUAL-07 — ابزار سیاههٔ U8 ارجاع پویا را گم نمی‌کند."""
from __future__ import annotations

from tools.dead_name_inventory import scan

INJ = "src/xgpedia/providers/injury_free.py"
TG = "src/xgpedia/publishers/telegram_bot.py"


def test_getattr_string_reference_counts_as_live() -> None:
    refs = scan({INJ: ["_PLAYER_FA_MAP"]})
    assert any("identity_service.py" in r for r in refs[INJ, "_PLAYER_FA_MAP"])


def test_attribute_access_through_module_alias_counts_as_live() -> None:
    refs = scan({TG: ["_short_mod_name"]})
    assert refs[TG, "_short_mod_name"]
