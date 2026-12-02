"""تست‌های رگرسیون یکپارچهٔ موج ۱ ممیزی (ادغام ریویو ۱، ۲، ۴ و اصلاحات P0/P1)."""
from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from src.xgpedia.config import ROOT
from src.xgpedia.core import api_health, event_triggers, redact, routine_runner
from src.xgpedia.editorial import football_encyclopedia as fe
from src.xgpedia.media import ai_video_providers, persian_tts
from src.xgpedia.providers.standings_free import build_pgpl_standings_card
from src.xgpedia.render.card_kit.helpers import esc, fa
from src.xgpedia.render.card_kit.special_poster_card import render_special_poster_html
from src.xgpedia.render.card_kit.standings_card import render_standings_html


def test_wave1_helpers_null_ne_zero():
    """G6-06: fa(None) نباید رشتهٔ None چاپ کند و esc(0) نباید خالی شود."""
    assert fa(None) == ""
    assert fa(0) == "۰"
    assert fa(12) == "۱۲"
    assert esc(None) == ""
    assert esc(0) == "0"
    assert esc(0.0) == "0.0"
    assert esc("<b>x</b>") == "&lt;b&gt;x&lt;/b&gt;"


def test_wave1_encyclopedia_word_boundary_and_lock():
    """ریویو ۱ + ۴: جلوگیری از «بارسلوناا»/«ناتینگهام فارست فارست» + وجود _ENC_LOCK."""
    assert hasattr(fe, "_ENC_LOCK")
    assert fe.normalize_football_persian("بارسلونا") == "بارسلونا"
    assert fe.normalize_football_persian("ناتینگهام فارست") == "ناتینگهام فارست"
    assert fe.normalize_football_persian("بارسلون") == "بارسلونا"
    assert fe.normalize_football_persian("ناتینگهام") == "ناتینگهام فارست"
    assert "بارسلون" not in fe.find_forbidden_calques("بارسلونا")
    assert "ناتینگهام" not in fe.find_forbidden_calques("ناتینگهام فارست")


def test_wave1_routine_runner_strict_target_ref(tmp_path):
    """ریویو ۱ P0: در نبود تطبیق target_ref و حتی با item_index>0، نباید آیتم بازی دیگر برگردد."""
    db_path = tmp_path / "test.sqlite"
    con = sqlite3.connect(db_path)
    con.execute("CREATE TABLE fixtures (fixture_id TEXT, home_team TEXT, away_team TEXT)")
    con.execute("INSERT INTO fixtures VALUES (?, ?, ?)", ("fix_ars_che", "Arsenal", "Chelsea"))
    con.commit()
    con.close()

    wrong_items = [
        {"fixture_id": "wrong-1", "home_team": "Real Madrid", "away_team": "Barcelona"},
        {"fixture_id": "wrong-2", "home_team": "Bayern Munich", "away_team": "Dortmund"},
    ]
    it0, fp0 = routine_runner._pick_best_item(
        wrong_items,
        card_type="lineup_injuries",
        target_ref="fix_ars_che",
        item_index=0,
        db_path=db_path,
    )
    it1, fp1 = routine_runner._pick_best_item(
        wrong_items,
        card_type="lineup_injuries",
        target_ref="fix_ars_che",
        item_index=1,
        db_path=db_path,
    )
    assert it0 is None and fp0 == ""
    assert it1 is None and fp1 == ""


def test_wave1_api_health_redacts_secrets(monkeypatch, tmp_path):
    """ریویو ۱ P1: ذخیرهٔ خطا در api_health باید توکن‌ها و کلیدها را پاک‌سازی کند."""
    hp = tmp_path / "api_health.json"
    monkeypatch.setattr(api_health, "DEFAULT_HEALTH_PATH", hp)
    monkeypatch.setattr(api_health, "_LOADED_PATH", hp)
    monkeypatch.setattr(api_health, "_PERSIST_ENABLED", True)
    api_health._STATE.clear()

    api_health.record_failure(
        "pixabay",
        "GET https://pixabay.com/api/?key=SUPERSECRET999&token=ABC123 failed",
        status_code=403,
    )
    saved = hp.read_text(encoding="utf-8")
    assert "SUPERSECRET999" not in saved
    assert "ABC123" not in saved
    assert "***" in saved


def test_wave1_redact_filter_redacts_exception_args_and_exc_info():
    """G1-06: SecretRedactingFilter باید آرگومان‌های Exception و traceback را هم پاک‌سازی کند."""
    flt = redact.SecretRedactingFilter()
    try:
        raise RuntimeError("boom https://api.telegram.org/bot123456:ABCDEFGH_SECRET/sendMessage?api_key=XYZ999")
    except RuntimeError as exc:
        rec = logging.LogRecord(
            name="test",
            level=logging.ERROR,
            pathname=__file__,
            lineno=1,
            msg="request failed: %s (code=%d)",
            args=(exc, 500),
            exc_info=(type(exc), exc, exc.__traceback__),
        )
        flt.filter(rec)
        formatted_msg = rec.getMessage()
        assert "ABCDEFGH_SECRET" not in formatted_msg
        assert "XYZ999" not in formatted_msg
        assert "500" in formatted_msg
        assert rec.exc_text is not None
        assert "ABCDEFGH_SECRET" not in rec.exc_text
        assert "XYZ999" not in rec.exc_text


def test_wave1_pgpl_standings_keys_and_render():
    """G4-04 & G6-01: جدول لیگ برتر ایران باید هم rank/mp و هم pos/played را صحیح رندر کند."""
    payload = {
        "competition": "لیگ برتر خلیج فارس",
        "season": "1405-06",
        "rows": [
            {"rank": 1, "team_fa": "تراکتور", "team_en": "Tractor", "code": "TRC", "played": 22, "won": 15, "drawn": 4, "lost": 3, "gf": 40, "ga": 15, "gd": 25, "points": 49},
            {"rank": 2, "team_fa": "سپاهان", "team_en": "Sepahan", "code": "SEP", "played": 22, "won": 13, "drawn": 6, "lost": 3, "gf": 35, "ga": 16, "gd": 19, "points": 45},
            {"rank": 3, "team_fa": "پرسپولیس", "team_en": "Persepolis", "code": "PRS", "played": 22, "won": 12, "drawn": 5, "lost": 5, "gf": 30, "ga": 18, "gd": 12, "points": 41},
        ],
    }
    card = build_pgpl_standings_card(payload)
    assert card is not None
    assert card["teams"][1]["rank"] == 2
    assert card["teams"][1]["mp"] == 22
    assert card["teams"][2]["rank"] == 3
    html_out = render_standings_html(card, fmt="4:5")
    assert "۲۲" in html_out
    assert "تراکتور" in html_out
    assert "سپاهان" in html_out


def test_wave1_special_poster_accepts_theme_and_modules():
    """G2-09: render_special_poster_html نباید روی theme/modules خطای TypeError بدهد."""
    html_out = render_special_poster_html(
        {"mode": "derby", "title_fa": "دربی تهران", "home": {"name": "استقلال"}, "away": {"name": "پرسپولیس"}},
        fmt="4:5",
        theme="classic",
        modules=[],
    )
    assert "دربی تهران" in html_out


def test_wave1_event_triggers_home_goals_and_home_score():
    """G1-01 / G2-08: رویداد برد پرگل باید هم home_goals و هم home_score را تشخیص دهد."""
    matches = [
        {"fixture_id": "f1", "home_team": "Arsenal", "away_team": "Luton", "home_goals": 5, "away_goals": 0, "status": "FT"},
        {"fixture_id": "f2", "home_team": "Chelsea", "away_team": "Fulham", "home_score": 1, "away_score": 0, "status": "FT"},
    ]
    hits = event_triggers.detect_big_win_or_record_events(matches)
    assert len(hits) == 1
    assert hits[0]["fixture_id"] == "f1"


def test_wave1_persian_tts_apad_prevents_music_truncation():
    """G8-01: فیلتر sidechaincompress باید روی شاخهٔ کلید صدا apad داشته باشد تا موزیک بریده نشود."""
    cmd = persian_tts.build_ducked_mix_ffmpeg_cmd(Path("m.wav"), Path("v.mp3"), Path("out.wav"))
    fc = cmd[cmd.index("-filter_complex") + 1]
    assert "apad" in fc
    assert "sidechaincompress" in fc


def test_wave1_circular_import_and_ai_video_lock():
    """G2-02 + ریویو ۴: نبود ایمپورت چرخه‌ای و وجود قفل کول‌داون در ai_video_providers."""
    import src.xgpedia.workflows.result_types as rt
    import src.xgpedia.workflows.studio_generators as sg

    assert hasattr(rt, "PostGenerationResult")
    assert hasattr(sg, "generate_special_poster_post_async")
    assert hasattr(ai_video_providers, "_COOLDOWN_LOCK")


def test_wave1_bot_ui_async_and_rerun_music_cycle():
    """ریویو ۴: /teach غیرمسدودکننده و دکمهٔ ساخت دوباره با موزیک دیگر در /video."""
    ebu_src = (ROOT / "src/xgpedia/publishers/encyclopedia_bot_ui.py").read_text(encoding="utf-8")
    vsb_src = (ROOT / "src/xgpedia/publishers/video_studio_bot_ui.py").read_text(encoding="utf-8")
    assert "asyncio.to_thread" in ebu_src
    assert "vs:rerun:" in vsb_src
    assert "def _safe_edit" in vsb_src
