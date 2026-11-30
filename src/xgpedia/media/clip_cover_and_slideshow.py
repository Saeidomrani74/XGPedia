"""فاز ۶ (`v0.90.0`) — قالب کاور و واترمارک خودکار روی کلیپ‌های گل/خلاصه + اسلایدشوی خودکار کارت‌های تحریریه.

قابلیت‌ها:
  1. `render_clip_cover_html`: رندر کاور رسمی ۱۰۰٪ منطبق با دیزاین‌سیستم یکپارچه (`unified_shell.py`)
     برای کلیپ‌های گل، خلاصه بازی و هایلایت در فرمت‌های `9:16`، `4:5` و `16:9`
  2. `default_watermark_png_path`: انتخاب خودکار فایل PNG واترمارک سفید رسمی از `brand/logo/png/`
  3. `build_cover_watermark_ffmpeg_cmd`: دستور امن FFmpeg (بدون shell=True) برای الصاق کاور آغازین + واترمارک
  4. `build_card_slideshow_htmls` و `build_slideshow_reel_plan`: تولید خودکار توالی اسلایدهای HTML
     برای کارت‌های `quote` (۵ اسلاید)، `debate` (۵ اسلاید)، `number_of_day` (۵ اسلاید) و `pre_match` (۳ اسلاید)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.render.card_kit.brand_logos import get_subbrand_spec
from src.xgpedia.render.card_kit.design_tokens import FORMATS, PALETTE, ltr_num
from src.xgpedia.render.card_kit.helpers import esc
from src.xgpedia.render.card_kit.icons import icon_svg
from src.xgpedia.render.card_kit.unified_shell import (
    build_unified_footer,
    build_unified_header,
    render_shell_document,
    shell_stage_sides_px,
)

LOGO_PNG_DIR = ROOT / "brand" / "logo" / "png"


def default_watermark_png_path(*, mono: bool = True) -> Path | None:
    """بازگرداندن مسیر فایل PNG واترمارک رسمی XGPedia از `brand/logo/png/`."""
    candidates = (
        ("logo-watermark-white.png", "logo-xg-watermark-white.png", "logo-white.png", "logo.png")
        if mono
        else ("logo-watermark.png", "logo.png", "logo-watermark-white.png")
    )
    for fn in candidates:
        p = LOGO_PNG_DIR / fn
        if p.exists() and p.is_file():
            return p
    return None


def render_clip_cover_html(
    *,
    title: str,
    subtitle: str = "",
    competition: str = "هایلایت و گل‌های هفته",
    tag_en: str = "GOAL HIGHLIGHT",
    score_text: str = "",
    minute: str = "",
    fmt: str = "9:16",
    subbrand: str = "main",
    brand_mono: bool = False,
    source: str = "XGPedia Video Studio",
) -> str:
    """رندر کارت کاور رسمی ۱۰۰٪ آفلاین روی پوستهٔ واحد برای پیش‌نمایش/اینترو کلیپ‌های گل و خلاصه."""
    eff_fmt = fmt if fmt in FORMATS else "9:16"
    sb_spec = get_subbrand_spec(subbrand, mono=brand_mono)
    accent = PALETTE["brand"]

    line2_parts: list[str] = []
    if minute:
        line2_parts.append(f'<span class="pill-bcast">{icon_svg("clock", size=14, color=PALETTE["pos"])} {esc(minute)}</span>')
    if subtitle:
        line2_parts.append(f"<span>{esc(subtitle)}</span>")

    header_html = build_unified_header(
        league_title=competition,
        round_text=tag_en,
        line2_html="".join(line2_parts),
        league_icon="ball",
        brand_mono=brand_mono,
        subbrand=subbrand,
    )
    footer_html = build_unified_footer(
        micro_tag=f"VIDEO COVER • {tag_en}",
        source=source,
        handle=str(sb_spec.get("handle") or "@XGPedia"),
    )

    score_pill = (
        f'<div class="vc-score fd" dir="ltr">{ltr_num(esc(score_text))}</div>'
        if score_text
        else ""
    )
    sides = shell_stage_sides_px(eff_fmt)
    body_html = (
        f'<main class="vc-stage" style="padding:0 {sides}px">'
        f'<section class="xm vc-hero" data-mod="cover_hero">'
        f'<div class="vc-play-ring">{icon_svg("ball", size=54, color=PALETTE["brand"])}</div>'
        f'<div class="vc-kicker fm" dir="ltr">{esc(tag_en)}</div>'
        f'<h1 class="vc-title">{esc(title)}</h1>'
        f"{score_pill}"
        f'<p class="vc-sub">{esc(subtitle)}</p>'
        f"</section>"
        f"</main>"
    )

    extra_css = """
.vc-stage{position:relative;z-index:5;flex:1;display:flex;flex-direction:column;justify-content:center;min-height:0}
.vc-hero{padding:38px 34px;align-items:center;text-align:center;gap:18px;border-color:rgba(230,46,69,0.45)}
.vc-play-ring{width:112px;height:112px;border-radius:999px;border:2px solid rgba(230,46,69,0.65);
  background:radial-gradient(circle,rgba(230,46,69,0.24),rgba(13,23,48,0.88));
  display:flex;align-items:center;justify-content:center;box-shadow:0 16px 40px rgba(0,0,0,0.5)}
.vc-kicker{font-size:16px;font-weight:800;letter-spacing:0.2em;color:var(--xg-gold);text-transform:uppercase}
.vc-title{font-size:52px;font-weight:900;line-height:1.18;color:var(--xg-text)}
.vc-score{font-size:68px;font-weight:900;color:var(--xg-text);padding:6px 26px;border-radius:20px;
  background:rgba(230,46,69,0.18);border:1.5px solid rgba(230,46,69,0.55)}
.vc-sub{font-size:22px;font-weight:700;color:var(--xg-text-secondary);max-width:820px;line-height:1.45}
"""
    ambient = (
        "radial-gradient(60% 45% at 50% 35%, rgba(230,46,69,0.28) 0%, transparent 72%),"
        "radial-gradient(50% 40% at 80% 75%, rgba(245,196,81,0.16) 0%, transparent 72%)"
    )

    return render_shell_document(
        title=f"XGPedia Video Cover — {title}",
        fmt=eff_fmt,
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=extra_css,
        ambient_css=ambient,
        show_pitch=True,
        accent=accent,
        card_id="video_cover",
    )


def build_cover_watermark_ffmpeg_cmd(
    input_mp4: Path,
    output_mp4: Path,
    *,
    watermark_png: Path | None = None,
    cover_png: Path | None = None,
    cover_duration: float = 1.8,
    width: int = 1080,
    height: int = 1920,
    fps: int = 30,
    position: str = "top-left",
    scale_width: int = 160,
    opacity: float = 0.85,
    ffmpeg_bin: str = "ffmpeg",
) -> list[str]:
    """ساخت دستور امن FFmpeg (بدون shell) برای الصاق کاور آغازین (اختیاری) و واترمارک رسمی روی کلیپ."""
    pos_map = {
        "top-left": "28:28",
        "top-right": "W-w-28:28",
        "bottom-left": "28:H-h-28",
        "bottom-right": "W-w-28:H-h-28",
    }
    xy = pos_map.get(position, "28:28")
    dur = max(0.5, float(cover_duration))

    # حالت ۱: کاور آغازین + کلیپ (+ واترمارک اختیاری روی کلیپ)
    if cover_png is not None:
        cmd: list[str] = [
            ffmpeg_bin, "-y",
            "-loop", "1", "-t", f"{dur:.2f}", "-i", str(cover_png),
            "-i", str(input_mp4),
        ]
        filters = [
            f"[0:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=#0D1730,fps={fps},format=yuv420p,setsar=1[cov]",
            f"[1:v]scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:color=#0D1730,fps={fps},format=yuv420p,setsar=1[mainv]",
        ]
        main_label = "[mainv]"
        if watermark_png is not None:
            cmd.extend(["-i", str(watermark_png)])
            filters.append(
                f"[2:v]scale={scale_width}:-1,format=rgba,colorchannelmixer=aa={opacity:.2f}[wm]"
            )
            filters.append(f"[mainv][wm]overlay={xy}[mainwm]")
            main_label = "[mainwm]"
        filters.append(f"[cov]{main_label}concat=n=2:v=1:a=0[vout]")
        cmd.extend([
            "-filter_complex", ";".join(filters),
            "-map", "[vout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart",
            str(output_mp4),
        ])
        return cmd

    # حالت ۲: فقط واترمارک روی کلیپ (با حفظ صدای اصلی کلیپ)
    if watermark_png is not None:
        filt = f"[1:v]scale={scale_width}:-1,format=rgba,colorchannelmixer=aa={opacity:.2f}[wm];[0:v][wm]overlay={xy}"
        return [
            ffmpeg_bin, "-y",
            "-i", str(input_mp4),
            "-i", str(watermark_png),
            "-filter_complex", filt,
            "-c:v", "libx264", "-preset", "medium", "-crf", "20",
            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
            str(output_mp4),
        ]

    # حالت ۳: بدون کاور و واترمارک — کپی ایمن با faststart
    return [
        ffmpeg_bin, "-y",
        "-i", str(input_mp4),
        "-c", "copy", "-movflags", "+faststart",
        str(output_mp4),
    ]


def build_card_slideshow_htmls(
    card_kind: str,
    item: dict[str, Any],
    *,
    fmt: str = "9:16",
    max_slides: int = 5,
) -> list[str]:
    """تولید خودکار توالی اسلایدهای HTML برای اسلایدشوی کارت‌های نقل‌قول، مناظره، عدد روز و پیش‌بازی."""
    kind = str(card_kind or "").strip().lower()
    eff_fmt = fmt if fmt in FORMATS else "9:16"
    lim = max(1, min(int(max_slides), 5))
    data = dict(item or {})

    if kind == "quote":
        from src.xgpedia.render.card_kit.quote_card import QUOTE_SLIDES, render_quote_html

        slides = [s[0] for s in QUOTE_SLIDES[:lim]]
        return [render_quote_html(data, slide=sid, fmt=eff_fmt) for sid in slides]

    if kind == "debate":
        from src.xgpedia.render.card_kit.debate_card import DEBATE_SLIDES, render_debate_html

        slides = [s[0] for s in DEBATE_SLIDES[:lim]]
        return [render_debate_html(data, slide=sid, fmt=eff_fmt) for sid in slides]

    if kind == "number_of_day":
        from src.xgpedia.render.card_kit.number_of_day_card import NOD_SLIDES, render_number_of_day_html

        slides = [s[0] for s in NOD_SLIDES[:lim]]
        return [render_number_of_day_html(data, slide=sid, fmt=eff_fmt) for sid in slides]

    if kind in ("pre_match", "preview"):
        from src.xgpedia.render.card_kit.special_poster_card import render_special_poster_html
        from src.xgpedia.render.cards import render_preview_html

        htmls: list[str] = []
        # اسلاید ۱: پوستر روز مسابقه (Matchday Intro)
        home = data.get("home") or {}
        away = data.get("away") or {}
        poster_item = {
            "mode": "matchday",
            "competition": str((data.get("competition") or {}).get("name_fa") or data.get("competition") or "پیش‌ازبازی"),
            "round": str(data.get("round") or "پیش‌ازبازی"),
            "kickoff": str(data.get("kickoff") or ""),
            "stadium": str(data.get("stadium") or ""),
            "title_fa": f"{home.get('name_fa') or home.get('name') or 'میزبان'} × {away.get('name_fa') or away.get('name') or 'میهمان'}",
            "subtitle_en": "MATCHDAY PREVIEW",
            "tagline": str(data.get("tagline") or "تحلیل داده‌محور پیش‌ازبازی در XGPedia"),
            "home": home,
            "away": away,
            "is_preset": False,
        }
        htmls.append(render_special_poster_html(poster_item, fmt=eff_fmt))
        # اسلاید ۲: کارت کامل پیش‌ازبازی
        if lim >= 2:
            htmls.append(render_preview_html(data, {}, fmt=eff_fmt))
        # اسلاید ۳: کاور پایانی CTA / نظرسنجی
        if lim >= 3:
            htmls.append(
                render_clip_cover_html(
                    title="پیش‌بینی شما از این بازی چیست؟",
                    subtitle=poster_item["title_fa"],
                    competition=poster_item["competition"],
                    tag_en="MATCH PREDICTION",
                    fmt=eff_fmt,
                )
            )
        return htmls[:lim]

    raise ValueError(f"Unsupported slideshow card_kind: {card_kind}")


def build_slideshow_reel_plan(
    card_kind: str,
    item: dict[str, Any],
    *,
    fmt: str = "9:16",
    slide_duration: float = 3.2,
    max_slides: int = 5,
) -> dict[str, Any]:
    """آماده‌سازی بستهٔ کامل اسلایدشو (توالی HTML + مدت زمان + واترمارک پیش‌فرض) آمادهٔ رندر Playwright → FFmpeg."""
    htmls = build_card_slideshow_htmls(card_kind, item, fmt=fmt, max_slides=max_slides)
    total_dur = round(len(htmls) * float(slide_duration), 2)
    wm = default_watermark_png_path(mono=True)
    return {
        "card_kind": card_kind,
        "fmt": fmt if fmt in FORMATS else "9:16",
        "slides_count": len(htmls),
        "slide_duration": float(slide_duration),
        "total_duration_sec": total_dur,
        "htmls": htmls,
        "default_watermark": str(wm) if wm else None,
    }
