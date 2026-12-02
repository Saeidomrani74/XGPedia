"""تست‌های رگرسیون پچ بصری و کپشن v0.99.17."""
from __future__ import annotations

import json

from src.xgpedia.config import ROOT
from src.xgpedia.providers import quote_free
from src.xgpedia.publishers import telegram_publish as tp
from src.xgpedia.render.card_kit.news_card import render_news_html
from src.xgpedia.render.card_kit.value_radar_card import _scatter_svg


def test_v9917_turbo_routines_all_4x5():
    """تمام روتین‌های پروفایل turbo_busy از جمله پروفایل بازیکن باید فرمت ۴:۵ داشته باشند."""
    d = json.loads((ROOT / "config/automation_routines_turbo.json").read_text(encoding="utf-8"))
    bad = [r["id"] for r in d["routines"] if r.get("fmt") != "4:5"]
    assert bad == []


def test_v9917_value_radar_no_colored_avatar_ring_and_fpl_label():
    """رادار ارزش باید بدون حلقهٔ رنگی دور عکس و با برچسب شفاف قیمت فانتزی FPL باشد."""
    svg = _scatter_svg(
        [{"name": "ساکا", "price": 10.1, "xgi90": 0.72, "photoUrl": "data:image/png;base64,AA=="}],
        7.5,
        0.5,
    )
    assert "قیمت فانتزی لیگ برتر — FPL" in svg
    assert 'stroke-width="3"' not in svg


def test_v9917_news_card_normalizes_devanagari_and_typos():
    """کارت خبر باید متن را پیش از رندر از دایره‌المعارف عبور دهد و خط هندی را حذف کند."""
    html_out = render_news_html(
        {"headline": "چابی آलोंزو در چلسی", "lead": "رابرتو فرناندز با پوستین جدید در لا لیگ.", "mode": "breaking"},
        fmt="4:5",
    )
    assert "लों" not in html_out
    assert "پوستین" not in html_out
    assert "پیراهن" in html_out
    assert "لالیگا" in html_out


def test_v9917_quote_rejects_broken_subjectless_clause():
    """نقل‌قول ناقصِ بی‌فاعل مثل «من فکر می‌کنم ، یکی از بهترین...» باید رد شود."""
    assert quote_free._looks_like_third_person_report("من فکر می‌کنم ، یکی از بهترین بازیکنان نسل خودش است.") is True


def test_v9917_localize_caption_numbers_persian_and_rtl_negative():
    """اعداد متن فارسی فارسی شوند، منفی با LRM حفظ شود و تگ HTML/URL/FC27 دست نخورد."""
    res = tp.localize_caption_numbers(
        '🃏 ریتینگ FC27 برابر 93 و تفاضل ساندرلند (-8.7) در <a href="https://example.com/123"><b>لینک</b></a> #فوتبال2026'
    )
    assert "FC27" in res
    assert "۹۳" in res
    assert "\u200e-۸٫۷" in res
    assert "https://example.com/123" in res
    assert "#فوتبال2026" in res
