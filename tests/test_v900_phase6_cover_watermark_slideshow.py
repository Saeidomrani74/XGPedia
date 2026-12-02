"""تست‌های تکمیل فاز ۶ (`v0.90.0`): کاور و واترمارک خودکار کلیپ‌ها + اسلایدشوی خودکار نقل‌قول/مناظره/پیش‌بازی."""
from __future__ import annotations

from pathlib import Path

from src.xgpedia.media.clip_cover_and_slideshow import (
    build_card_slideshow_htmls,
    build_cover_watermark_ffmpeg_cmd,
    build_slideshow_reel_plan,
    default_watermark_png_path,
    render_clip_cover_html,
)
from src.xgpedia.render.card_kit.design_tokens import check_design_system_compliance

ROOT = Path(__file__).resolve().parents[1]


def test_v900_clip_cover_html_compliant_across_all_3_formats_and_subbrands():
    for fmt in ("9:16", "4:5", "16:9"):
        html = render_clip_cover_html(
            title="سوپرگل بوکایو ساکا در دقیقه ۸۸",
            subtitle="آرسنال ۲ - ۱ لیورپول • ورزشگاه امارات",
            competition="لیگ برتر انگلیس",
            tag_en="GOAL HIGHLIGHT",
            score_text="2 - 1",
            minute="88'",
            fmt=fmt,
            subbrand="iran" if fmt == "4:5" else "main",
        )
        issues = check_design_system_compliance(html, f"video_cover:{fmt}", fmt=fmt)
        assert not issues, f"Cover compliance failures: {issues}"
        assert "سوپرگل بوکایو ساکا" in html


def test_v900_default_watermark_and_cover_watermark_ffmpeg_cmd_safe():
    wm = default_watermark_png_path(mono=True)
    assert wm is not None and wm.exists() and wm.suffix == ".png"

    cmd_both = build_cover_watermark_ffmpeg_cmd(
        Path("clip.mp4"),
        Path("out.mp4"),
        watermark_png=wm,
        cover_png=Path("cover.png"),
        cover_duration=1.8,
    )
    assert isinstance(cmd_both, list)
    assert cmd_both[0] == "ffmpeg"
    assert "-filter_complex" in cmd_both
    fc = cmd_both[cmd_both.index("-filter_complex") + 1]
    assert "concat=n=2:v=1:a=0" in fc
    assert "overlay=" in fc

    cmd_wm_only = build_cover_watermark_ffmpeg_cmd(
        Path("clip.mp4"),
        Path("out.mp4"),
        watermark_png=wm,
        cover_png=None,
    )
    assert "-c:a" in cmd_wm_only and "copy" in cmd_wm_only


def test_v900_auto_slideshow_plans_for_quote_debate_and_pre_match():
    from src.xgpedia.providers.debate_free import load_debate_presets
    from src.xgpedia.providers.quote_free import load_quote_presets

    q_plan = build_slideshow_reel_plan("quote", load_quote_presets()[0], fmt="9:16")
    assert q_plan["slides_count"] == 5
    assert q_plan["total_duration_sec"] == 16.0
    assert q_plan["default_watermark"] is not None
    for idx, h in enumerate(q_plan["htmls"]):
        assert not check_design_system_compliance(h, f"quote_slide_{idx}", fmt="9:16")

    d_plan = build_slideshow_reel_plan("debate", load_debate_presets()[0], fmt="9:16")
    assert d_plan["slides_count"] == 5
    for idx, h in enumerate(d_plan["htmls"]):
        assert not check_design_system_compliance(h, f"debate_slide_{idx}", fmt="9:16")

    pre_htmls = build_card_slideshow_htmls(
        "pre_match",
        {
            "fixture_id": "test_pre_slide",
            "competition": {"name_fa": "لیگ برتر انگلیس", "name": "Premier League", "season": "26/27"},
            "home": {"name": "Arsenal", "name_en": "Arsenal", "name_fa": "آرسنال", "color": "#EF0107"},
            "away": {"name": "Chelsea", "name_en": "Chelsea", "name_fa": "چلسی", "color": "#034694"},
        },
        fmt="9:16",
        max_slides=3,
    )
    assert len(pre_htmls) == 3
    for idx, h in enumerate(pre_htmls):
        assert not check_design_system_compliance(h, f"pre_match_slide_{idx}", fmt="9:16")


def test_v900_phase6_marked_complete_in_roadmap():
    pb = (ROOT / "PROJECT_BIBLE_AND_ROADMAP.md").read_text(encoding="utf-8")
    assert "- [x] موتور کینتیک قبلی (`motion_reel.py`) + کاور و واترمارک" in pb
