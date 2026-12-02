"""تست‌های فاز ۶ — اتصال دیتای زندهٔ روز به ۱۲ قالب استودیو ویدیو، موزیک سفارشی و ریلز دوخروجی (v0.99.14)."""
from __future__ import annotations

import asyncio

from src.xgpedia.config import ROOT
from src.xgpedia.media import video_live_feeder as vlf
from src.xgpedia.media import video_studio as vs


def test_phase6_live_feeder_today_match_templates():
    """پیشنهاد ۳۵: ساخت payload زنده برای derby_beat_hype، this_or_that_flash و ai_hybrid_epic_reel."""
    matches = [
        {"competition": "Premier League", "home_en": "Fulham", "away_en": "Brentford", "home_fa": "فولام", "away_fa": "برنتفورد", "kickoff_tehran": "17:30"},
        {"competition": "UEFA Champions League", "home_en": "Real Madrid", "away_en": "Arsenal", "home_fa": "رئال مادرید", "away_fa": "آرسنال", "kickoff_tehran": "22:30"},
    ]
    p_derby = vlf.build_live_payload_from_today_match("derby_beat_hype", matches)
    assert p_derby is not None and p_derby["is_sample"] is False
    # باید بازی Tier 1 (لیگ قهرمانان) را به عنوان بازی شاخص انتخاب کند
    assert p_derby["home_fa"] == "رئال مادرید"
    sb = vs.build_storyboard_for_template("derby_beat_hype", payload=p_derby)
    assert sb.is_sample is False

    p_tot = vlf.build_live_payload_from_today_match("this_or_that_flash", matches)
    assert p_tot is not None and p_tot["a_fa"] == "رئال مادرید"

    p_ai = vlf.build_live_payload_from_today_match("ai_hybrid_epic_reel", matches)
    assert p_ai is not None and "رئال مادرید" in p_ai["title_fa"]


def test_phase6_live_feeder_news_transfers_scorers_and_xg_match():
    """پیشنهاد ۳۵: تبدیل اخبار، نقل‌وانتقالات، گلزنان و بازی پایان‌یافته با حفظ قانون null≠0."""
    p_news = vlf.build_live_payload_from_news([{"headline": "برد بزرگ آرسنال در لندن", "source": "BBC Sport"}])
    assert p_news is not None and p_news["is_sample"] is False and len(p_news["headlines"]) == 1

    # شایعه مبدأ=مقصد رد می‌شود و مورد معتبر انتخاب می‌گردد
    p_tr = vlf.build_live_payload_from_transfers([
        {"player_fa": "بازیکن الف", "from": {"name": "چلسی"}, "to": {"name": "چلسی"}},
        {"player_fa": "ویکتور گیوکرس", "from": {"name": "اسپورتینگ"}, "to": {"name": "آرسنال"}},
    ])
    assert p_tr is not None and p_tr["player_fa"] == "ویکتور گیوکرس" and p_tr["to_fa"] == "آرسنال"

    scorers = [
        {"name_fa": "محمد صلاح", "name_en": "Mohamed Salah", "club_en": "Liverpool", "goals": 24, "assists": 12},
        {"name_fa": "ارلینگ هالند", "name_en": "Erling Haaland", "club_en": "Manchester City", "goals": 22, "assists": 4},
        {"name_fa": "کول پالمر", "name_en": "Cole Palmer", "club_en": "Chelsea", "goals": 18, "assists": 9},
    ]
    p_top5 = vlf.build_live_payload_from_scorers("top5_countdown_beat", scorers)
    assert p_top5 is not None and p_top5["items"][-1]["rank"] == 1 and p_top5["items"][-1]["name_fa"] == "محمد صلاح"
    sb_top5 = vs.build_storyboard_for_template("top5_countdown_beat", payload=p_top5)
    assert sb_top5.is_sample is False

    # بازی پایان‌یافته بدون دیتای Opta نباید xG ساختگی تولید کند
    p_xg = vlf.build_live_payload_from_finished_match(
        [{"home_fa": "آرسنال", "away_fa": "چلسی", "home_goals": 3, "away_goals": 1}],
        opta_lookup=None,
    )
    assert p_xg is not None and p_xg["score_fa"] == "3 - 1" and p_xg["xg_line"] == ""


def test_phase6_custom_audio_bed_discovery_and_dual_reel_gate(monkeypatch, tmp_path):
    """پیشنهاد ۳۶ و ۳۰: کشف خودکار موزیک سفارشی در assets/audio/beds و گیت ریلز دوخروجی."""
    beds = tmp_path / "beds"
    beds.mkdir()
    bed_file = beds / "trailer_sub_boom.mp3"
    bed_file.write_bytes(b"ID3" + b"0" * 2048)
    monkeypatch.setattr(vs, "CUSTOM_AUDIO_BEDS_DIR", beds)
    assert vs.find_custom_audio_track("trailer_sub_boom") == bed_file
    assert vs.find_custom_audio_track("nonexistent_style") is None

    # وقتی XGPEDIA_ROUTINE_DUAL_REEL خاموش است، None برمی‌گرداند و روتین عادی کند نمی‌شود
    monkeypatch.delenv("XGPEDIA_ROUTINE_DUAL_REEL", raising=False)
    res = asyncio.run(vs.maybe_build_dual_format_reel_for_routine_async("pre_match", tmp_path / "f.png", title_fa="تست"))
    assert res is None


def test_phase6_cli_live_flag_and_bot_ui_live_toggle():
    """بررسی وجود فلگ --live در run.py و دکمهٔ دادهٔ زنده در video_studio_bot_ui.py."""
    run_src = (ROOT / "run.py").read_text(encoding="utf-8")
    vsb_src = (ROOT / "src/xgpedia/publishers/video_studio_bot_ui.py").read_text(encoding="utf-8")
    assert '"--live"' in run_src
    assert "use_live_data=" in run_src
    assert "vs:cyc:live" in vsb_src
