"""D208 — خلاصهٔ هفتهٔ مبتنی بر جدول، رتبهٔ فرم نمی‌سازد و نام لیگ را از جدول می‌خواند."""
from __future__ import annotations

from src.xgpedia.providers.matchweek_wrapup_free import _build_standings_based_wrapup
from src.xgpedia.render.card_kit import matchweek_wrapup_card as card


def _item() -> dict:
    teams = [
        {"name": f"تیم{i}", "code": f"T{i}", "pts": 20 - i, "mp": 8, "gf": 15 - i, "ga": i, "form": []}
        for i in range(1, 7)
    ]
    item = _build_standings_based_wrapup({"name": "لالیگا اسپانیا", "teams": teams}, "i", "LALIGA")
    assert item is not None
    return item


def test_no_form_rank_is_invented() -> None:
    assert [r["formRank"] for r in _item()["formVsTable"]] == [None] * 6


def test_competition_comes_from_the_table_name() -> None:
    item = _item()
    assert item["competition"] == "لالیگا اسپانیا"
    assert item["round"].endswith("لالیگا اسپانیا")


def test_card_without_form_data_claims_no_form_ranking() -> None:
    html = card.render_mod_form_vs_table(_item())
    assert "قدرت فرم" not in html and "ثابت" not in html and "جدول رده‌بندی" in html
    mods, _ = card.get_matchweek_wrapup_modules(_item(), "slide2")
    assert all("فرم" not in m["title_fa"] for m in mods if m["id"] == "form_vs_table")
    page = card.render_matchweek_wrapup_html(_item(), slide="slide2")
    assert "قدرت فرم" not in page
