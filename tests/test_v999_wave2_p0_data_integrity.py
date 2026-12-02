"""تست‌های رگرسیون موج ۲ (بستن P0های داده‌ای، قانون null≠0 و تصمیم‌های مالک ۱–۳)."""
from __future__ import annotations

import sqlite3

from src.xgpedia import sync
from src.xgpedia.render import post_match_cards
from src.xgpedia.render.card_kit.debate_card import render_debate_html
from src.xgpedia.render.card_kit.h2h_players_card import _norm_player
from src.xgpedia.render.card_kit.quote_card import render_quote_html
from src.xgpedia.render.card_kit.this_or_that_card import render_this_or_that_html


def test_wave2_quote_card_never_fabricates_second_quote():
    """G6-03: وقتی quote2 خالی است، نباید نقل‌قول ساختگی به گویندهٔ دوم نسبت داده شود."""
    html_out = render_quote_html(
        {
            "speaker": "پپ گواردیولا",
            "role": "سرمربی منچسترسیتی",
            "quote": "بازی بسیار دشواری بود.",
            "quote2": "",
            "speaker2": "میکل آرتتا",
        },
        slide="slide5",
        fmt="4:5",
    )
    assert "در *لحظات حساس* فوتبال" not in html_out
    assert "لحظات حساس" not in html_out
    assert "بازی بسیار دشواری بود" in html_out


def test_wave2_debate_card_null_poll_radar_heat():
    """G6-04 + تصمیم مالک ۱: در نبود voteA/radar/heat واقعی، نباید درصد ۵۲٪ یا رادار ساختگی چاپ شود."""
    item = {
        "title": "آیا سیستم ۳ دفاعه جواب می‌دهد؟",
        "voteA": None,
        "heat": None,
        "radarLabels": [],
        "radarA": [],
        "radarB": [],
        "sideA": {"name": "جبهه الف", "args": ["استحکام دفاعی"]},
        "sideB": {"name": "جبهه ب", "args": ["فشار بالا"]},
        "metrics": [],
    }
    for sl in ("slide1", "slide2", "slide3", "slide4", "slide5"):
        html_out = render_debate_html(item, slide=sl, fmt="4:5")
        assert "۵۲٪" not in html_out
        assert "None" not in html_out


def test_wave2_this_or_that_card_no_fake_50_50_or_sample_rounds():
    """G6-05 + تصمیم مالک ۱: بدون pollA واقعی نوار ۵۰/۵۰ ساخته نشود و بدون is_sample راند نمونه چاپ نشود."""
    item = {
        "question": "آرسنال یا لیورپول؟",
        "pollA": None,
        "is_sample": False,
        "a": {"name": "آرسنال", "code": "ARS", "rating": None},
        "b": {"name": "لیورپول", "code": "LIV", "rating": None},
        "stats": [],
    }
    html_diag = render_this_or_that_html(item, layout="diagonal", fmt="4:5", enabled_modules=["poll"])
    assert "۵۰٪" not in html_diag
    assert "None" not in html_diag
    html_rapid = render_this_or_that_html(item, layout="rapid", fmt="4:5")
    assert "None" not in html_rapid


def test_wave2_h2h_players_no_fabricated_defaults():
    """G6-02: نرمال‌ساز بازیکن نباید برای فیلدهای غایب امتیاز ۸٫۲، شوت یا DNA ساختگی بسازد."""
    p = _norm_player({"name": "بازیکن تست", "club": "آرسنال"}, "#E62E45")
    assert p["xgp"] is None
    assert p["mins"] is None
    assert p["minShare"] is None
    assert p["shots"] is None
    assert p["bigChanceConv"] is None
    assert p["dna"] == []
    assert p["radar"] == []
    assert p["stats"] == []


def test_wave2_sync_single_source_xg_chain():
    """G2-04 + تصمیم مالک ۳: میانگین xG و xGA فقط از اولین منبع موجود در زنجیره خوانده شود (بدون ترکیب)."""
    con = sqlite3.connect(":memory:")
    con.row_factory = sqlite3.Row
    con.execute("CREATE TABLE fixtures (fixture_id TEXT, home_team TEXT, away_team TEXT, status TEXT, kickoff_utc TEXT)")
    con.execute("CREATE TABLE fixture_statistics (fixture_id TEXT, team TEXT, provider TEXT, metric TEXT, value REAL)")
    con.execute("INSERT INTO fixtures VALUES ('f1', 'Arsenal', 'Chelsea', 'finished', '2026-10-01T15:00:00Z')")
    con.execute("INSERT INTO fixtures VALUES ('f2', 'Arsenal', 'Liverpool', 'finished', '2026-10-10T15:00:00Z')")
    # fotmob has f1=2.0 only; understat has f2=1.0 only -> must NOT blend (2.0+1.0)/2=1.5!
    con.execute("INSERT INTO fixture_statistics VALUES ('f1', 'Arsenal', 'fotmob', 'expected_goals', 2.0)")
    con.execute("INSERT INTO fixture_statistics VALUES ('f2', 'Arsenal', 'understat', 'expected_goals', 1.0)")
    con.execute("INSERT INTO fixture_statistics VALUES ('f1', 'Chelsea', 'fotmob', 'expected_goals', 0.8)")
    con.execute("INSERT INTO fixture_statistics VALUES ('f2', 'Liverpool', 'understat', 'expected_goals', 1.8)")
    con.commit()

    xg = sync._team_xg_avg(con, "Arsenal", "2026-11-01")
    xga = sync._team_xga_avg(con, "Arsenal", "2026-11-01")
    assert xg is not None and xg["provider"] == "fotmob" and xg["avg"] == 2.0 and xg["n"] == 1
    assert xga is not None and xga["provider"] == "fotmob" and xga["avg"] == 0.8 and xga["n"] == 1


def test_wave2_post_match_cards_no_opp_xg_as_psxg():
    """G5-01: در نبود psxg واقعی، نباید opp_xg به‌عنوان psxg دروازه‌بان استفاده شود."""
    import inspect
    src = inspect.getsource(post_match_cards)
    assert 'patched["psxg"] = round(float(opp_xg)' not in src
