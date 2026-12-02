"""تست‌های رگرسیون موج ۳ (ثبات ربات، match_tier/leagues، خلوص خط و استودیو ویدیو)."""
from __future__ import annotations

import asyncio
import json
import sqlite3

from src.xgpedia.core import leagues, match_tier
from src.xgpedia.editorial.llm_provider import DraftOutput
from src.xgpedia.editorial.validate import validate
from src.xgpedia.media import video_studio
from src.xgpedia.normalization.models import MatchFacts
from src.xgpedia.publishers import telegram_publish as tp


def test_wave3_league_by_name_no_greedy_substring():
    """G1-04: رشته‌های کوتاه یا نام‌های نامرتبط نباید به‌اشتباه به لیگ دیگری نگاشت شوند."""
    assert leagues.league_by_name("a") is None
    assert leagues.league_by_name("usa") is None
    pl = leagues.league_by_name("Premier League")
    cl = leagues.league_by_name("UEFA Champions League")
    assert pl is not None and pl.code == "PL"
    assert cl is not None and cl.code == "CL"


def test_wave3_match_tier_display_name_and_empty_db(tmp_path):
    """G1-02 & G1-03: تشخیص Tier با نام نمایشی رقابت + جلوگیری از fifa_break روی DB خالی."""
    t_cl, _ = match_tier.classify_match_tier({"competition": "UEFA Champions League", "home_team": "Porto", "away_team": "Benfica"})
    assert t_cl == 1
    t_pl, _ = match_tier.classify_match_tier({"competition": "Premier League", "home_team": "Fulham", "away_team": "Brentford"})
    assert t_pl == 2

    dbp = tmp_path / "empty.sqlite"
    con = sqlite3.connect(dbp)
    con.execute("CREATE TABLE fixtures (fixture_id TEXT, competition TEXT, kickoff_utc TEXT)")
    con.commit()
    con.close()
    ctx = match_tier.detect_calendar_mode_from_fixtures(db_path=dbp)
    assert ctx["month_mode"] == "normal"


def test_wave3_fit_caption_preserves_source_link_on_overflow():
    """G7-02: هنگام سرریز کپشن، خط منبع بولد و هایپرلینک نباید حذف شود."""
    long_text = "تحلیل تاکتیکی بازی بسیار مهم امشب " * 60
    post = {
        "post_type": "news",
        "title": "تحلیل بازی",
        "caption": long_text,
        "draft_json": json.dumps({
            "title": "تحلیل بازی",
            "caption": long_text,
            "bullets": [],
            "source_note": "ESPN", "source": "ESPN",
            "source_url": "https://theanalyst.com/match",
        }, ensure_ascii=False),
        "facts_json": json.dumps({"source": "ESPN", "source_url": "https://theanalyst.com/match"}, ensure_ascii=False),
    }
    cap = tp.fit_caption("پیشنمایش", post, limit=400)
    assert "📰 <b>منبع:</b>" in cap
    assert "<a href=" in cap and "منبع:" in cap


def test_wave3_stale_reject_and_edit_ignore_published_post(monkeypatch):
    """G7-03: دکمهٔ رد یا ویرایش کهنه روی پست منتشرشده نباید وضعیت آن را تغییر دهد."""
    called = []
    monkeypatch.setattr(tp, "is_admin", lambda uid: True)
    monkeypatch.setattr(tp, "load_post", lambda pid: {"post_id": pid, "status": "published"})
    monkeypatch.setattr(tp, "already_published", lambda pid: {"id": 1})
    monkeypatch.setattr(tp, "_set_status", lambda pid, st: called.append((pid, st)))
    monkeypatch.setattr(tp, "_log_moderation", lambda *a, **k: called.append(("log",)))

    asyncio.run(tp.reject_post(42, 1))
    asyncio.run(tp.back_to_draft(42, 1))
    assert called == []


def test_wave3_validate_checks_uncertainties_and_hangul():
    """G5-08: بخش uncertainties و کاراکترهای کره‌ای باید در گیت persian_script بررسی شوند."""
    _validate = getattr(MatchFacts, "model_validate", MatchFacts.parse_obj)
    mf = _validate({
        "fixture_id": "f1",
        "competition": {"name": "Premier League", "name_fa": "لیگ برتر انگلیس", "season": "26/27"},
        "kickoff_utc": "2026-10-01T15:00:00Z",
        "home": {"name_en": "Arsenal", "name_fa": "آرسنال"},
        "away": {"name_en": "Chelsea", "name_fa": "چلسی"},
        "source": {"provider": "test", "collected_at": "2026-10-01T12:00:00Z"},
    })
    draft = DraftOutput(
        status="ok",
        title="پیش‌بازی آرسنال و چلسی",
        caption="نبرد حساس لندن.",
        bullets=["بررسی آماری بازی"],
        uncertainties=["وضعیت موری뉴 نامشخص است"],
        source_note="Opta",
    )
    rep = validate(draft, mf, set())
    assert (not rep.passed) and any("persian_script" in str(f) for f in rep.failures)


def test_wave3_video_studio_no_random_player_photo_and_rank1_winner(tmp_path):
    """G8-06 & G8-07: بازیکن ناشناخته عکس بازیکن دیگری نگیرد و نفر اول بر اساس rank=1 انتخاب شود."""
    fake_pool = [tmp_path / "other_player.png"]
    assert video_studio._pick_photo_or_fallback(["Nonexistent Player XYZ 999"], fake_pool, 0) is None
    assert video_studio._pick_photo_or_fallback([], fake_pool, 0) == fake_pool[0]

    sb = video_studio.build_storyboard_for_template(
        "top5_countdown_beat",
        payload={
            "items": [
                {"rank": 1, "name_fa": "محمد صلاح", "name_en": "Mohamed Salah", "club_en": "Liverpool"},
                {"rank": 2, "name_fa": "بوکایو ساکا", "name_en": "Bukayo Saka", "club_en": "Arsenal"},
                {"rank": 3, "name_fa": "کول پالمر", "name_en": "Cole Palmer", "club_en": "Chelsea"},
            ]
        },
    )
    center_layers = [ly for ly in sb.climax_layers if ly.role == "center"]
    assert center_layers and center_layers[0].label_fa == "محمد صلاح"
