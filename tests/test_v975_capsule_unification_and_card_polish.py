"""تست‌های رگرسیون `v0.97.5` (یکسان‌سازی کپسول‌های قطعه‌قطعه، پوستر ویژه، رادار ارزش بازار، تیکر زنده و پروفایل بازیکن)."""
from __future__ import annotations

import re

from src.xgpedia.render.card_kit.h2h_teams_card import render_h2h_teams_html
from src.xgpedia.render.card_kit.live_ticker_card import render_live_ticker_html
from src.xgpedia.render.card_kit.player_card import render_player_html
from src.xgpedia.render.card_kit.special_poster_card import load_special_poster_presets, render_special_poster_html
from src.xgpedia.render.card_kit.value_radar_card import render_value_radar_html


def test_special_poster_hides_metrics_by_default_and_has_prematch_vs() -> None:
    preset = load_special_poster_presets()[0]
    html = render_special_poster_html(preset, mode="matchday", fmt="4:5")
    assert '<div class="sp-metric-box">' not in html
    assert "border:2px solid #E62E45" in html


def test_value_radar_broken_axis_lines_are_collinear_parallel() -> None:
    item = {
        "title": "شکارهای طلایی با شکاف قیمت",
        "league": "لیگ برتر انگلیس",
        "avgPrice": 6.0,
        "avgXgi": 0.45,
        "players": [
            {"name": "نکتیاه", "name_en": "Eddie Nketiah", "club": "کریستال پالاس", "code": "CRY", "price": 5.2, "xgi90": 0.78, "ev_score": 15.0, "color": "#1B458F"},
            {"name": "بری", "name_en": "Thierno Barry", "club": "اورتون", "code": "EVE", "price": 5.7, "xgi90": 0.72, "ev_score": 12.6, "color": "#003399"},
            {"name": "هالند", "name_en": "Erling Haaland", "club": "منچسترسیتی", "code": "MCI", "price": 15.0, "xgi90": 1.15, "ev_score": 7.6, "color": "#6CABDD"},
        ],
    }
    html = render_value_radar_html(item, fmt="4:5")
    lines = re.findall(r'<line x1="([^"]+)" y1="([^"]+)" x2="([^"]+)" y2="([^"]+)" stroke="#10B981"', html)
    assert len(lines) == 2
    # شیب دو پاره‌خط در دو سمت شکاف قیمت باید برابر (موازی و هم‌راستا) باشد
    (x1, y1, x2, y2), (x3, y3, x4, y4) = [(float(a), float(b), float(c), float(d)) for a, b, c, d in lines]
    s1 = (y2 - y1) / max(1.0, x2 - x1)
    s2 = (y4 - y3) / max(1.0, x4 - x3)
    assert abs(s1 - s2) < 0.05


def test_player_card_percentiles_no_midline_and_segmented_kpi_bars() -> None:
    p = {
        "name": "بوکایو ساکا",
        "club": "آرسنال",
        "kpis": [{"label": "امید گل", "val": "0.62", "sub": "xG/90", "delta": "+12%", "pct": 88, "accent": "#E62E45"}, {"label": "پاس کلیدی", "val": "2.4", "sub": "KP/90", "delta": "+8%", "pct": 82, "accent": "#38BDF8"}],
        "percentiles": [{"label": "امید گل", "val": "0.62", "pct": 92}],
    }
    html = render_player_html(p, fmt="4:5")
    assert '<div class="pct-mid"></div>' not in html
    assert '<div class="pl-kseg"></div>' in html


def test_h2h_teams_and_live_ticker_use_unified_segmented_capsules() -> None:
    h2h = {
        "home": {"name": "آرسنال", "code": "ARS", "color": "#EF0107", "goals": 18, "wins": 6, "draws": 2, "losses": 2},
        "away": {"name": "چلسی", "code": "CHE", "color": "#38BDF8", "goals": 12, "wins": 2, "draws": 2, "losses": 6},
        "recent5": [],
    }
    h_html = render_h2h_teams_html(h2h, fmt="4:5")
    assert '<div class="bal-seg"></div>' in h_html

    lt = {
        "competition_fa": "لیگ برتر انگلیس",
        "phase": "HT",
        "clock": "۴۵'",
        "home": {"name": "آرسنال", "code": "ARS", "score": 2, "scorers": "ساکا ۱۲'، هاورتز ۳۹'"},
        "away": {"name": "چلسی", "code": "CHE", "score": 1, "scorers": "پالمر ۲۷'"},
        "stats": {"xg": [1.45, 0.72], "shots": [9, 5]},
        "events": [],
    }
    lt_html = render_live_ticker_html(lt, fmt="4:5")
    assert '<div class="lt-vseg"></div>' in lt_html
    assert "⚽" in lt_html
