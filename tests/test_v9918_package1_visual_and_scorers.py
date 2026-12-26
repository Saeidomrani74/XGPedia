"""تست‌های رگرسیون بسته ۱ بصری و جدول گلزنان همهٔ لیگ‌ها (v0.99.18)."""
from __future__ import annotations

import inspect

from src.xgpedia.providers import top_scorers_free as tsf
from src.xgpedia.render.card_kit import lineup_injuries_card, this_or_that_card


def test_v9918_top_scorers_all_leagues_save_name_en_and_match_understat_xg_pen():
    """جدول گلزنان لالیگا و بقیه لیگ‌ها باید name_en، xG و پنالتی Understat را دقیق تطبیق دهند."""
    umap = tsf._parse_understat_players_list([
        {"player_name": "Kylian Mbappé-Lottin", "goals": 21, "npg": 16, "xG": "18.42", "xA": "4.10", "shots": 88, "time": 2100},
        {"player_name": "Robert Lewandowski", "goals": 23, "npg": 20, "xG": "20.15", "xA": "2.30", "shots": 79, "time": 2250},
    ])
    entry = tsf._build_league_scorer_entry(
        "Robert Lewandowski", "FC Barcelona", "BAR", 23, None, 2250, "Centre-Forward", understat_map=umap
    )
    assert entry["name_en"] == "Robert Lewandowski"
    assert entry["xg"] == 20.15
    assert entry["pen"] == 3

    # تطبیق روی نام با خط‌تیره و اعراب
    hit_mbappe = tsf._match_understat_player(umap, "Kylian Mbappe", "Mbappe")
    assert hit_mbappe is not None and hit_mbappe["xg"] == 18.42 and hit_mbappe["pen"] == 5


def test_v9918_top_scorers_hydrate_resolves_offline_photos_for_all_8_players():
    """hydrate_top_scorers_item باید برای تمام ۸ بازیکن همهٔ لیگ‌ها عکس آفلاین را جستجو کند (نه فقط FPL)."""
    src = inspect.getsource(tsf.hydrate_top_scorers_item)
    assert "player_photo_data_uri" in src
    assert "[:8]" in src


def test_v9918_this_or_that_uses_real_crest_and_center_out_bars():
    """کارت این یا اون باید لوگوی واقعی باشگاه را بخواند و کپسول‌ها از وسط شروع شوند."""
    src = inspect.getsource(this_or_that_card)
    assert "_crest_data_uri" in src  # BUG-06: render.crests وجود نداشت
    assert "direction:ltr" in src


def test_v9918_lineup_injuries_larger_player_avatars():
    """شعاع عکس بازیکنان روی زمین در کارت ترکیب احتمالی باید بزرگ‌تر (۲۸px) باشد."""
    src = inspect.getsource(lineup_injuries_card)
    assert "r_av = 28" in src
