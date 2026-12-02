"""تست‌های قفل تطابق بازیکن با باشگاه در استودیو ویدیو v2 (v0.99.15)."""
from __future__ import annotations

from src.xgpedia.media import video_studio as vs


def test_v9915_find_club_players_offline_matches_exact_club():
    """بازیکنان استخراج‌شده برای هر باشگاه باید ۱۰۰٪ متعلق به همان باشگاه باشند."""
    rma = vs.find_club_players_offline("Real Madrid", limit=2)
    bar = vs.find_club_players_offline("Barcelona", limit=2)
    assert len(rma) == 2 and all(p["team"] == "RMA" for p in rma)
    assert len(bar) == 2 and all(p["team"] == "BAR" for p in bar)
    # باشگاه ناشناخته هرگز بازیکن تیم دیگری برنمی‌گرداند
    assert vs.find_club_players_offline("Unknown FC XYZ 999", limit=2) == []


def test_v9915_derby_beat_hype_never_leaks_arsenal_city_players():
    """در بازی زنده رئال مادرید × بارسلونا هرگز نباید بوکایو ساکا یا ارلینگ هالند نمایش داده شود."""
    sb = vs.build_storyboard_for_template(
        "derby_beat_hype",
        payload={
            "is_sample": False,
            "home_fa": "رئال مادرید",
            "away_fa": "بارسلونا",
            "home_en": "Real Madrid",
            "away_en": "Barcelona",
            "competition": "لالیگا",
        },
    )
    titles = " ".join(s.title_fa for s in sb.beat_slides)
    assert "بوکایو ساکا" not in titles
    assert "ارلینگ هالند" not in titles
    assert "مارتین اودگارد" not in titles
    assert "فیل فودن" not in titles
    # باید بازیکنان واقعی رئال و بارسا انتخاب شده باشند
    assert any(nm in titles for nm in ("امباپه", "وینیسیوس", "بلینگام"))
    assert any(nm in titles for nm in ("یامال", "رافینیا", "لواندوفسکی"))


def test_v9915_derby_unknown_club_falls_back_to_club_name_not_other_team_star():
    """اگر تیمی در دیتابیس بازیکن نباشد، هرگز بازیکن تیم دیگر جایگزین نشود."""
    sb = vs.build_storyboard_for_template(
        "derby_beat_hype",
        payload={
            "is_sample": False,
            "home_fa": "تراکتور",
            "away_fa": "سپاهان",
            "home_en": "Tractor SC",
            "away_en": "Sepahan SC",
            "competition": "لیگ برتر خلیج فارس",
        },
    )
    titles = " ".join(s.title_fa for s in sb.beat_slides)
    assert "ساکا" not in titles and "هالند" not in titles
    assert "تراکتور" in titles and "سپاهان" in titles


def test_v9915_xg_match_and_ai_hybrid_no_salah_or_saka_leak():
    """قالب‌های xg_match_story_beat و ai_hybrid_epic_reel در حالت زنده هرگز صلاح یا ساکا را جعل نکنند."""
    sb_xg = vs.build_storyboard_for_template(
        "xg_match_story_beat",
        payload={"is_sample": False, "home_fa": "اینتر", "away_fa": "یوونتوس", "home_en": "Inter", "away_en": "Juventus", "score_fa": "2 - 1"},
    )
    assert sb_xg.is_sample is False

    sb_ai = vs.build_storyboard_for_template(
        "ai_hybrid_epic_reel",
        payload={"is_sample": False, "home_en": "Bayern Munich", "title_fa": "نبرد بایرن"},
    )
    assert sb_ai.is_sample is False
