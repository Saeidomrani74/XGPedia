"""تست‌های رگرسیون برای رفع ۷ خطای کشف‌شده در اولین Smoke Test زنده (`v0.95.4`)."""
from __future__ import annotations

from dataclasses import dataclass
from unittest.mock import patch

from src.xgpedia.core import routine_runner as rr
from src.xgpedia.providers import pl_picker_free as ppf
from src.xgpedia.providers import this_or_that_free as tot
from src.xgpedia.render.card_kit.form_power_card import render_form_power_html
from src.xgpedia.render.card_kit.live_ticker_card import render_live_ticker_html


def test_pick_first_item_supports_on_this_day_today_and_archive() -> None:
    d_today = {"today": [{"id": "otd_1"}], "archive": [{"id": "arch_1"}]}
    assert rr._pick_first_item(d_today) == {"id": "otd_1"}

    d_arch = {"today": [], "archive": [{"id": "arch_1"}]}
    assert rr._pick_first_item(d_arch) == {"id": "arch_1"}


def test_this_or_that_supports_today_match_info_dataclass() -> None:
    @dataclass
    class _FakeMatchInfo:
        fixture_id: str
        home_fa: str
        away_fa: str
        competition_fa: str
        home_code: str
        away_code: str

    fake = _FakeMatchInfo(
        fixture_id="fdo:12345",
        home_fa="آرسنال",
        away_fa="لیورپول",
        competition_fa="لیگ برتر انگلیس",
        home_code="ARS",
        away_code="LIV",
    )
    with patch("src.xgpedia.today_workflow.list_today_matches", return_value=[fake]):
        debates = tot.build_today_match_debates(max_items=3)
    assert len(debates) == 1
    assert debates[0]["a"]["name"] == "آرسنال"
    assert debates[0]["b"]["name"] == "لیورپول"
    assert debates[0]["a"]["code"] == "ARS"


def test_form_power_and_live_ticker_accept_modules_kwarg() -> None:
    fp_item = {
        "id": "fp_test",
        "league": "لیگ برتر انگلیس",
        "teams": [
            {"name": "آرسنال", "code": "ARS", "rank": 1, "form_rank": 1, "pts": 30, "form_pts": 13, "xg_diff": 8.5, "form": "WWDWW"},
            {"name": "لیورپول", "code": "LIV", "rank": 2, "form_rank": 2, "pts": 28, "form_pts": 12, "xg_diff": 7.1, "form": "WWWDW"},
        ],
    }
    html_fp = render_form_power_html(fp_item, fmt="4:5", modules=None)
    assert "<html" in html_fp.lower()

    lt_item = {
        "id": "lt_test",
        "competition": "لیگ برتر انگلیس",
        "minute": "HT",
        "home": {"name": "آرسنال", "code": "ARS", "score": 1, "xg": 1.24, "shots": 8, "sot": 4, "poss": 58},
        "away": {"name": "چلسی", "code": "CHE", "score": 0, "xg": 0.41, "shots": 3, "sot": 1, "poss": 42},
        "events": [{"min": "23'", "team": "home", "type": "goal", "player": "ساکا"}],
    }
    html_lt = render_live_ticker_html(lt_item, fmt="4:5", modules=None)
    assert "<html" in html_lt.lower()


def test_pl_picker_negative_cache_prevents_repeated_failed_fetches() -> None:
    ppf._UNDERSTAT_MEM_CACHE.clear()
    ppf._FD_CSV_MEM_CACHE.clear()

    calls_u = 0
    calls_c = 0

    def _boom_u(*_a, **_kw):
        nonlocal calls_u
        calls_u += 1
        raise TimeoutError("simulated timeout")

    def _boom_c(*_a, **_kw):
        nonlocal calls_c
        calls_c += 1
        raise TimeoutError("simulated timeout")

    with patch("urllib.request.urlopen", side_effect=_boom_u):
        assert ppf._fetch_understat_epl_season_dates(2099) == []
        assert ppf._fetch_understat_epl_season_dates(2099) == []
        assert calls_u == 1

    with patch("urllib.request.urlopen", side_effect=_boom_c):
        assert ppf._fetch_fd_couk_e0_season(2099) == []
        assert ppf._fetch_fd_couk_e0_season(2099) == []
        assert calls_c == 1
