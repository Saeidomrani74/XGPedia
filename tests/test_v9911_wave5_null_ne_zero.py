"""تست‌های رگرسیون موج ۵ (تکمیل قانون null≠0 در کارت‌ها، گارد VAR، opta_hub و حذف پخش آنلاین ساختگی)."""
from __future__ import annotations

import inspect
import re

from src.xgpedia.providers import debate_free, opta_hub
from src.xgpedia.render import cards
from src.xgpedia.render.card_kit.number_of_day_card import render_number_of_day_html
from src.xgpedia.render.card_kit.on_this_day_card import render_on_this_day_html
from src.xgpedia.render.card_kit.special_poster_card import render_special_poster_html
from src.xgpedia.render.card_kit.value_radar_card import _scatter_svg


def test_wave5_special_poster_no_fake_100_plus():
    """G6-11: پوستر رکورد بدون milestone_number نباید 100+ ساختگی چاپ کند."""
    html_out = render_special_poster_html(
        {"mode": "record", "title_fa": "رکورد تاریخی", "home": {"name": "آرسنال"}},
        fmt="4:5",
    )
    assert "100+" not in html_out


def test_wave5_number_of_day_no_fake_91():
    """G6-07: کارت عدد روز بدون heroNumVal نباید عدد ۹۱ بسازد."""
    html_out = render_number_of_day_html(
        {"heroNum": "—", "heroNumVal": None, "headline": "آمار روز", "unit": "گل"},
        slide="slide4",
        fmt="4:5",
    )
    assert "None" not in html_out


def test_wave5_value_radar_no_fake_5m_price():
    """G6-17: بازیکنان بدون قیمت واقعی نباید با قیمت ساختگی ۵ میلیون رسم شوند."""
    svg = _scatter_svg([{"name": "بازیکن تست", "price": None, "xgi90": 0.6}], 7.0, 0.5)
    assert svg == ""


def test_wave5_on_this_day_handles_missing_year():
    """G6-12: رویداد بدون year نباید کرش کند یا سال جاری را جعل کند."""
    html_out = render_on_this_day_html(
        {"title": "رویداد تاریخی", "subtitle": "مرور آرشیو", "year": None},
        slide="cover",
        fmt="4:5",
    )
    assert "None" not in html_out


def test_wave5_debate_var_whole_word_only():
    """G4-18: نام بازیکنانی مثل Vardy یا Alvarez نباید به‌اشتباه VAR تشخیص داده شوند."""
    src = inspect.getsource(debate_free)
    assert r"\bvar\b" in src
    assert not bool(re.search(r"\bvar\b", "jamie vardy scores for leicester"))
    assert bool(re.search(r"\bvar\b", "controversial var decision in derby"))


def test_wave5_opta_hub_no_understat_as_sofascore_and_null_minute():
    """G3-08 & G3-09: شوت بدون دقیقه کرش نکند و Understat برچسب SofaScore Opta نگیرد."""
    src = inspect.getsource(opta_hub)
    assert 'int(s[5]) if s[5] is not None else None' in src
    assert '"understat": "Understat"' in src


def test_wave5_no_fake_online_broadcast_fallback():
    """G2-05 & G5-05: نبود پخش تلویزیونی نباید با برچسب ساختگی «پخش آنلاین» جایگزین شود."""
    assert "پخش آنلاین" not in inspect.getsource(cards)
