"""D217: نمونه‌های دست‌ساز انتقال (عدد ساختگی کنار نام خبرنگار واقعی) حذف شدند."""

import ast
from pathlib import Path

from src.xgpedia import design_masters
from src.xgpedia.providers.transfer_radar_free import load_transfer_presets


def test_no_transfer_presets_ship() -> None:
    assert load_transfer_presets() == []


def test_transfer_design_master_is_a_placeholder_without_numbers() -> None:
    html = design_masters._render_master_transfer_radar("4:5")
    assert "نام بازیکن" in html and "باشگاه مقصد" in html
    for fake in ("گیوکرش", "Ornstein", "Romano", "احتمال انجام", "داغ بودن"):
        assert fake not in html


def test_transfer_showcase_keeps_a_variant_without_presets() -> None:
    variants, presets_cnt, _, _ = design_masters._build_showcase_variants("transfer_radar", "<html></html>")
    assert presets_cnt == 1
    assert any(v["id"] == "p0" for v in variants)


def test_bot_list_without_live_or_presets_says_so() -> None:
    """تابع فهرست ربات بدون aiogram اجرا می‌شود (فقط دو کلاس دکمه جایگزین می‌شوند)."""
    source = Path("src/xgpedia/publishers/bot_studio_bday_transfer_tot.py").read_text(encoding="utf-8")
    node = next(n for n in ast.parse(source).body if getattr(n, "name", "") == "_format_transfer_list_message")
    scope = {
        "Any": object,
        "InlineKeyboardButton": lambda text, callback_data: callback_data,
        "InlineKeyboardMarkup": lambda inline_keyboard: inline_keyboard,
        "_TR_LAST_DATA": {},
        "_TR_ITEM_MAP": {},
        "short_callback_id": str,
    }
    exec("from __future__ import annotations\n" + ast.get_source_segment(source, node), scope)
    text, rows = scope["_format_transfer_list_message"]({"live": [], "presets": []})
    assert "شایعهٔ زنده‌ای دریافت نشد" in text and "پریست" not in text
    assert rows == [["tr:refresh", "nav:cards"]]
