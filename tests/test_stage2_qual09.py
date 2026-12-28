"""QUAL-09 — کمک‌تابع‌های تکراری کارت‌ها یک‌جا هستند و خروجی همان است."""
from __future__ import annotations

import ast
from pathlib import Path

import pytest

from src.xgpedia.render.card_kit import helpers

KIT = Path(helpers.__file__).parent
COPIES = {
    "transfer_radar_card": "_lum", "this_or_that_card": "_lum", "matchday_results_card": "_lum",
    "h2h_players_card": "_lum", "news_card": "_rgba", "birthday_card": "_rgba",
}


@pytest.mark.parametrize(("module", "name"), COPIES.items())
def test_no_local_copy(module: str, name: str) -> None:
    tree = ast.parse((KIT / f"{module}.py").read_text(encoding="utf-8"))
    assert name not in {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}


def test_both_luminance_fallbacks_are_preserved() -> None:
    assert helpers.luminance_or_brand("#fff") == pytest.approx(1.0)
    assert helpers.luminance_or_brand("") == helpers.luminance_or_brand("#E62E45") == helpers.luminance_or_brand("#12")
    assert helpers.luminance_or_dim("#zzzzzz") == 0.2
    assert helpers.luminance_or_dim("#FFFFFFAA") == pytest.approx(1.0)
    with pytest.raises(ValueError):
        helpers.luminance_or_brand("#zzzzzz")
    assert helpers.rgba_css("#0af", 0.5) == "rgba(0,170,255,0.5)"
    assert helpers.rgba_css("#12", 1) == "rgba(230,46,69,1)"


def test_module_lists_keep_their_shape() -> None:
    from src.xgpedia.render.card_kit.debate_card import get_debate_modules
    from src.xgpedia.render.card_kit.value_radar_card import get_value_radar_modules

    mods, missing = get_value_radar_modules({})
    assert [m["enabled"] for m in mods if m["id"] == "verdict"] == [False] and len(missing) == 1
    assert get_value_radar_modules({"editorial_verdict": "x"})[1] == []
    mods, missing = get_debate_modules({"verdict": "x"})
    assert missing == [] and mods and {m["span"] for m in mods} == {"full"}
