"""تست‌های رگرسیون `v0.97.4` (رفع باگ EditMessageCaption، خط مورب value_radar، ترکیب احتمالی، خلوص خط فارسی و عدم برش ...)."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.editorial.llm_provider import DraftOutput
from src.xgpedia.editorial.validate import validate
from src.xgpedia.normalization.models import MatchFacts, SourceInfo, TeamSide
from src.xgpedia.render.card_kit.lineup_injuries_card import render_lineup_injuries_html
from src.xgpedia.render.card_kit.news_card import render_news_html
from src.xgpedia.render.card_kit.value_radar_card import render_value_radar_html


def test_edit_message_caption_uses_keyword_args_and_retry_button_exists() -> None:
    tb = Path("src/xgpedia/publishers/telegram_bot.py").read_text(encoding="utf-8")
    assert "edit_message_caption(\n                chat_id=chat_id, message_id=message_id," in tb
    assert "🔄 تلاش مجدد تولید" in tb


def test_value_radar_draws_true_diagonal_fair_value_line() -> None:
    item = {
        "title": "شکارهای طلایی",
        "league": "لیگ برتر انگلیس",
        "avgPrice": 5.8,
        "avgXgi": 0.25,  # قبلاً این مقدار باعث می‌شد خط کاملاً افقی به کف نمودار بچسبد!
        "players": [
            {"name": "نکتیاه", "club": "کریستال پالاس", "code": "CRY", "price": 5.3, "xgi90": 0.79, "ev": 14.9},
            {"name": "فودن", "club": "منچسترسیتی", "code": "MCI", "price": 6.8, "xgi90": 0.82, "ev": 12.1},
            {"name": "لونگستاف", "club": "نیوکاسل", "code": "NEW", "price": 4.8, "xgi90": 0.50, "ev": 10.4},
        ],
    }
    html = render_value_radar_html(item, fmt="4:5")
    # خط مورب باید دو y متفاوت (y1 != y2) و هر دو مثلث سبز و قرمز داشته باشد
    import re
    m = re.search(r'<line x1="[^"]+" y1="([^"]+)" x2="[^"]+" y2="([^"]+)" stroke="#10B981"', html)
    assert m is not None
    assert abs(float(m.group(1)) - float(m.group(2))) > 50.0
    assert "rgba(230,46,69,.09)" in html or "rgba(230,46,69,.08)" in html


def test_lineup_injuries_crest_size_and_availability_consistency() -> None:
    item = {
        "league": "لیگ برتر انگلیس",
        "round": "هفته ۱۴",
        "home": {"name": "آرسنال", "code": "ARS", "formation": "4-3-3", "availability_pct": 88, "lineup": [{"name": "ساکا", "name_en": "Bukayo Saka", "pos": "FWD", "x": 50, "y": 44, "chance": 100}], "absentees": []},
        "away": {"name": "چلسی", "code": "CHE", "formation": "4-2-3-1", "availability_pct": 85, "lineup": [{"name": "پالمر", "name_en": "Cole Palmer", "pos": "FWD", "x": 50, "y": 56, "chance": 100}], "absentees": []},
    }
    html = render_lineup_injuries_html(item, slide="slide1", fmt="4:5")
    assert "width:60px;height:60px" in html
    assert 'viewBox="0 0 920 820"' in html


def test_news_card_never_ends_lead_with_ellipsis() -> None:
    item = {
        "headline": "برد مهم سیتی در جدال قهرمانی",
        "lead": "فرانک لوبوف مدافع سابق چلسی تساوی ۲-۲ منچستر سیتی مقابل آرسنال را فرصتی از دست‌رفته خواند...",
        "kicker": "تحلیل ESPN",
        "source": "ESPN Soccer",
    }
    html = render_news_html(item, fmt="4:5")
    assert "خواند..." not in html
    assert "خواند." in html


def test_validate_rejects_hebrew_and_polish_gibberish_in_persian_draft() -> None:
    facts = MatchFacts(
        fixture_id="fdo:1",
        competition={"name": "Premier League", "season": "26/27"},
        kickoff_utc="2026-12-01T19:00:00Z",
        home=TeamSide(name_fa="منچسترسیتی", name_en="Manchester City"),
        away=TeamSide(name_fa="آرسنال", name_en="Arsenal"),
        source=SourceInfo(provider="fdo", collected_at="2026-12-01T10:00:00Z"),
    )
    bad_hebrew = DraftOutput(status="ok", title="برد منچسترسיטי مهم بود", caption="تحلیل مسابقه", bullets=[], source_note="", uncertainties=[])
    rep1 = validate(bad_hebrew, facts, set())
    assert not rep1.passed and any("persian_script" in f for f in rep1.failures)

    bad_polish = DraftOutput(status="ok", title="برد منچسترسیتی", caption="این نتیجه در تیتر była مهم بود", bullets=[], source_note="", uncertainties=[])
    rep2 = validate(bad_polish, facts, set())
    assert not rep2.passed and any("persian_script" in f for f in rep2.failures)
