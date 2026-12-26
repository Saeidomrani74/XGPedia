"""موتور رندر فوتبالی همگام با ضرب طبل + صحنهٔ پایانی سینمایی اسلوموشن (`beat_sync_engine.py` — v0.99.3).

تغییرات اساسی v0.99.3:
  1. **حذف کامل باکس متن شلوغ زیر ضرب‌های سریع**: روی ضرب‌های سریع فقط یک واژهٔ درشت و کوبنده (۱–۲ کلمه)
     نمایش داده می‌شود تا چشم مخاطب کاملاً روی عکس بازیکنان، لوگوها و ضرب‌آهنگ باشد.
  2. **پس‌زمینهٔ ۱۰۰٪ فوتبالی و هم‌سبک کارت‌های XGPedia** (حذف پس‌زمینهٔ کنسرتی):
     - زمین فوتبال سه‌بعدی پرسپکتیو با چمن خط‌کشی‌شدهٔ تاریک (`#071426` / `#0A223A`)
     - پرتوهای نورافکن استادیوم (Stadium Floodlights) در حال چرخش
     - حلقه‌های رادار تاکتیکی و قوس‌های مسیر توپ (xG Arcs) هم‌سبک `transfer_radar` و `value_radar`
     - کادر چهارگوشهٔ قرمز امضادار XGPedia (`#E62E45`)
  3. **افکت‌های پرانرژی روی هر ضرب**:
     - فلاش برشی مورب + RGB Glitch Split + حلقهٔ موج راداری + زوم پانچ + خطوط سرعت (Speedlines)
  4. **صحنهٔ پایانی (ضرب آخر / Drop) سینمایی و چندلایه**:
     - انفجار نور استادیوم + موج شوک قرمز + خط برق مورب میانی + نشان فلزی درخشان `VS` / `#1`
     - روی‌هم افتادن لایه‌های بازیکنان و لوگوها با هالهٔ رنگی تیمی + حرکت آهستهٔ پارالاکس + ذرات درخشان استادیوم
     - نوار شیشه‌ای جمع‌وجور و شیک پایین تصویر (فقط تیتر اصلی + `@XGPedia`)
"""
from __future__ import annotations

import asyncio
import base64
import json
import math
import subprocess
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

from src.xgpedia.config import ROOT
from src.xgpedia.media.epic_drums_synth import BeatGrid, synthesize_epic_drum_track
from src.xgpedia.media.persian_tts import mix_music_with_narration, synthesize_persian_narration_async
from src.xgpedia.media.video_pipeline import find_ffmpeg
from src.xgpedia.render.card_kit.helpers import esc
from src.xgpedia.render.studio_engine import build_embedded_font_css


ASPECT_DIMENSIONS: dict[str, tuple[int, int]] = {
    "9:16": (1080, 1920),
    "4:5": (1080, 1350),
    "16:9": (1920, 1080),
}


@dataclass
class BeatSlide:
    """یک اسلاید ضرب‌آهنگ با تیتر فوق‌کوتاه (۱ تا ۲ کلمه) برای خوانایی آنی روی ضرب طبل."""

    title_fa: str
    subtitle_fa: str = ""
    kicker_fa: str = ""
    stat_badge: str = ""
    image_path: str | Path | None = None
    image_data_uri: str = ""
    crest_path: str | Path | None = None
    crest_data_uri: str = ""
    accent_hex: str = "#E62E45"
    secondary_hex: str = "#10B981"


@dataclass
class ClimaxLayer:
    """یک لایهٔ تصویری در صحنهٔ ضرب آخر (Drop) که روی هم قرار می‌گیرد و با حرکت آهسته جلو می‌رود."""

    label_fa: str = ""
    image_path: str | Path | None = None
    image_data_uri: str = ""
    role: str = "center"  # "backdrop" | "left" | "right" | "center" | "crest_left" | "crest_right"
    accent_hex: str = "#E62E45"
    drift_x: float = 22.0
    drift_y: float = -12.0
    scale_start: float = 0.96
    scale_end: float = 1.09


@dataclass
class VideoStoryboard:
    """سناریوی کامل ویدیو برای رندر توسط `beat_sync_engine`."""

    template_id: str
    title_fa: str
    subtitle_fa: str = ""
    climax_headline_fa: str = ""
    climax_subline_fa: str = ""
    climax_badge_text: str = "VS"  # "VS" | "#1" | "LIVE" | "xG" | "🔥"
    cta_fa: str = ""
    beat_slides: list[BeatSlide] = field(default_factory=list)
    climax_layers: list[ClimaxLayer] = field(default_factory=list)
    music_style: str = "epic_taiko"
    aspect: str = "9:16"
    accent_hex: str = "#E62E45"
    accent2_hex: str = "#10B981"
    narration_text: str = ""
    ai_bg_video_path: Path | None = None
    custom_audio_path: Path | None = None
    slowmo_duration_sec: float = 5.0
    outro_sec: float = 1.0
    fps: int = 24
    is_sample: bool = False
    meta: dict[str, Any] = field(default_factory=dict)


@dataclass
class VideoRenderResult:
    ok: bool
    video_path: Path | None = None
    template_id: str = ""
    engine: str = ""
    music_style: str = ""
    aspect: str = "9:16"
    duration_sec: float = 0.0
    beat_count: int = 0
    drop_time: float = 0.0
    used_narration: bool = False
    used_ai_bg: bool = False
    error: str = ""


def _short_punch_word(text: str, max_words: int = 2) -> str:
    """کوتاه‌سازی متن ضرب سریع به حداکثر ۱ یا ۲ کلمه برای خوانایی ۱۰۰٪ روی ضرب طبل."""
    words = [w for w in str(text or "").strip().split() if w not in ("•", "|", "-", "—")]
    return " ".join(words[:max_words])[:22]


def _file_to_data_uri(path: str | Path | None) -> str:
    if not path:
        return ""
    p = Path(path)
    if not p.exists() or not p.is_file():
        return ""
    ext = p.suffix.lower()
    mime = {
        ".png": "image/png",
        ".jpg": "image/jpeg",
        ".jpeg": "image/jpeg",
        ".webp": "image/webp",
        ".svg": "image/svg+xml",
    }.get(ext, "image/png")
    try:
        return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"
    except Exception:
        return ""


def _brand_emblem_uri() -> str:
    for rel in (
        "brand/logo/svg/logo-xg-white-full.svg",
        "brand/logo/svg/logo-xg-red.svg",
        "brand/logo/png/logo-xg-white.png",
    ):
        p = ROOT / rel
        if p.exists():
            return _file_to_data_uri(p)
    return ""


def _hex_to_rgb(hex_color: str, fallback: tuple[int, int, int] = (230, 46, 69)) -> tuple[int, int, int]:
    s = str(hex_color or "").strip().lstrip("#")
    if len(s) == 6:
        try:
            return (int(s[0:2], 16), int(s[2:4], 16), int(s[4:6], 16))
        except ValueError:
            pass
    return fallback


def _load_pil_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        ROOT / "brand" / "fonts" / ("Vazirmatn-Black.ttf" if bold else "Vazirmatn-Bold.ttf"),
        ROOT / "brand" / "fonts" / "Vazirmatn-Bold.ttf",
        ROOT / "brand" / "fonts" / "SpaceGrotesk-Bold.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        Path("C:/Windows/Fonts/arialbd.ttf"),
    ]
    for c in candidates:
        if c.exists():
            try:
                return ImageFont.truetype(str(c), size=size)
            except Exception:
                continue
    return ImageFont.load_default()


def _safe_open_rgba(path: str | Path | None) -> Image.Image | None:
    if not path:
        return None
    p = Path(path)
    if not p.exists() or not p.is_file() or p.suffix.lower() == ".svg":
        return None
    try:
        with Image.open(p) as im:  # BUG-17: دستهٔ فایل بلافاصله بسته شود
            return im.convert("RGBA")
    except Exception:
        return None


def _cover_fit(img: Image.Image, target_w: int, target_h: int) -> Image.Image:
    iw, ih = img.size
    if iw <= 0 or ih <= 0:
        return img.resize((target_w, target_h))
    scale = max(target_w / iw, target_h / ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    resized = img.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = max(0, (nw - target_w) // 2)
    y0 = max(0, (nh - target_h) // 2)
    return resized.crop((x0, y0, x0 + target_w, y0 + target_h))


def _contain_fit(img: Image.Image, max_w: int, max_h: int) -> Image.Image:
    iw, ih = img.size
    if iw <= 0 or ih <= 0:
        return img
    scale = min(max_w / iw, max_h / ih)
    nw, nh = max(1, int(iw * scale)), max(1, int(ih * scale))
    return img.resize((nw, nh), Image.Resampling.LANCZOS)


def _draw_football_stadium_bg(width: int, height: int, accent: tuple[int, int, int]) -> Image.Image:
    """پس‌زمینهٔ ۱۰۰٪ فوتبالی و تاکتیکی XGPedia (زمین چمن شب + نورافکن استادیوم + حلقه‌های رادار)."""
    base = Image.new("RGBA", (width, height), (8, 16, 34, 255))
    draw = ImageDraw.Draw(base, "RGBA")

    # نوارهای چمن استادیوم در شب (افقی ملایم با تناژ سبز-سرمه‌ای فوتبالی)
    stripe_h = max(44, height // 18)
    for idx, y in enumerate(range(0, height, stripe_h)):
        if idx % 2 == 0:
            draw.rectangle((0, y, width, y + stripe_h), fill=(12, 34, 48, 110))
        else:
            draw.rectangle((0, y, width, y + stripe_h), fill=(7, 18, 36, 110))

    # دو پرتو نورافکن استادیوم از گوشه‌های بالا
    beams = Image.new("RGBA", (width, height), (0, 0, 0, 0))
    bd = ImageDraw.Draw(beams, "RGBA")
    bd.polygon([(0, 0), (int(width * 0.28), 0), (int(width * 0.85), height), (int(width * 0.25), height)], fill=(220, 240, 255, 22))
    bd.polygon([(width, 0), (int(width * 0.72), 0), (int(width * 0.75), height), (int(width * 0.15), height)], fill=(*accent, 26))
    beams = beams.filter(ImageFilter.GaussianBlur(radius=30))
    base = Image.alpha_composite(base, beams)
    draw = ImageDraw.Draw(base, "RGBA")

    # خطوط دقیق زمین فوتبال + محوطه جریمه + دایره مرکزی + حلقه‌های رادار XGPedia
    pad = max(36, width // 26)
    line_col = (255, 255, 255, 26)
    draw.rectangle((pad, pad, width - pad, height - pad), outline=line_col, width=2)
    draw.line((pad, height // 2, width - pad, height // 2), fill=line_col, width=2)
    # محوطه جریمه بالا و پایین
    box_w = int((width - 2 * pad) * 0.56)
    box_h = int(height * 0.13)
    bx0 = (width - box_w) // 2
    draw.rectangle((bx0, pad, bx0 + box_w, pad + box_h), outline=line_col, width=2)
    draw.rectangle((bx0, height - pad - box_h, bx0 + box_w, height - pad), outline=line_col, width=2)
    # دایره مرکز و حلقه‌های رادار تاکتیکی
    cx, cy = width // 2, int(height * 0.48)
    for r_mul, al in ((0.14, 34), (0.26, 20), (0.38, 12)):
        rr = int(min(width, height) * r_mul)
        draw.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), outline=(16, 185, 129, al), width=2)

    # کادر چهارگوشهٔ قرمز یکپارچه XGPedia
    br = max(32, width // 24)
    bw = max(5, width // 190)
    red = (*accent, 240)
    for (kx, ky, dx, dy) in (
        (pad, pad, 1, 1),
        (width - pad, pad, -1, 1),
        (pad, height - pad, 1, -1),
        (width - pad, height - pad, -1, -1),
    ):
        draw.line((kx, ky, kx + dx * br, ky), fill=red, width=bw)
        draw.line((kx, ky, kx, ky + dy * br), fill=red, width=bw)
    return base


def _active_beat_index(t: float, beat_times: tuple[float, ...]) -> tuple[int, float]:
    idx = 0
    for i, bt in enumerate(beat_times):
        if t >= bt:
            idx = i
        else:
            break
    return idx, max(0.0, t - beat_times[idx])


def _build_native_beat_card(
    slide: BeatSlide,
    width: int,
    height: int,
    logo_img: Image.Image | None,
    step_num: int,
    total_steps: int,
) -> Image.Image:
    """فریم ضرب سریع: تصویر/ستاره بزرگ + فقط یک واژهٔ درشت (بدون باکس متن شلوغ)."""
    accent = _hex_to_rgb(slide.accent_hex, (230, 46, 69))
    canvas = _draw_football_stadium_bg(width, height, accent)

    img = _safe_open_rgba(slide.image_path)
    if img is not None:
        # پس‌زمینهٔ محو فوتبالی
        bg_photo = _cover_fit(img, width, height)
        bg_photo = ImageEnhance.Brightness(bg_photo).enhance(0.26).filter(ImageFilter.GaussianBlur(radius=14))
        canvas = Image.alpha_composite(canvas, bg_photo)

        # پرتره/لوگو بزرگ در مرکز صحنه با نور پشت
        fg = _contain_fit(img, int(width * 0.84), int(height * 0.62))
        fx = (width - fg.width) // 2
        fy = int(height * 0.14) + (int(height * 0.62) - fg.height) // 2
        halo = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        hd = ImageDraw.Draw(halo, "RGBA")
        hd.ellipse((fx - 30, fy - 30, fx + fg.width + 30, fy + fg.height + 30), fill=(*accent, 90))
        canvas = Image.alpha_composite(canvas, halo.filter(ImageFilter.GaussianBlur(radius=42)))
        canvas.alpha_composite(fg, (fx, fy))

    crest = _safe_open_rgba(slide.crest_path)
    if crest is not None:
        cr_fit = _contain_fit(crest, max(108, width // 8), max(108, width // 8))
        canvas.alpha_composite(cr_fit, (width - cr_fit.width - 56, 60))

    draw = ImageDraw.Draw(canvas, "RGBA")
    # نوار ضرب‌های بالا
    seg_gap = 10
    margin_x = 56
    seg_w = max(12, (width - margin_x * 2 - seg_gap * max(0, total_steps - 1)) // max(1, total_steps))
    for i in range(total_steps):
        sx = margin_x + i * (seg_w + seg_gap)
        col = (*accent, 245) if i <= step_num else (255, 255, 255, 50)
        draw.rounded_rectangle((sx, 26, sx + seg_w, 35), radius=4, fill=col)

    # فقط ۱ کلمهٔ درشت و کوبنده (کاملاً خوانا روی سرعت ضرب!)
    word = _short_punch_word(slide.stat_badge or slide.title_fa, max_words=2)
    if word:
        f_big = _load_pil_font(max(78, width // 11), bold=True)
        y_txt = int(height * 0.84)
        # سایهٔ تیره + خط زیرین قرمز
        draw.text((width // 2 + 4, y_txt + 4), word, fill=(0, 0, 0, 210), font=f_big, anchor="mm")
        draw.text((width // 2, y_txt), word, fill=(255, 255, 255, 255), font=f_big, anchor="mm")
        draw.rounded_rectangle((width // 2 - 140, y_txt + 56, width // 2 + 140, y_txt + 66), radius=5, fill=(*accent, 240))

    if logo_img is not None:
        lm = _contain_fit(logo_img, 140, 48)
        canvas.alpha_composite(lm, (56, 58))
    return canvas


def build_beat_motion_html(storyboard: VideoStoryboard, beat_grid: BeatGrid) -> str:
    """موتور HTML5/CSS3/SVG سینمایی فوتبالی با زمین چمن سه‌بعدی، نورافکن استادیوم، افکت گلیچ و ضرب آخر چندلایه."""
    width, height = ASPECT_DIMENSIONS.get(storyboard.aspect, (1080, 1920))
    font_css = build_embedded_font_css()
    emblem = _brand_emblem_uri()

    slides_payload: list[dict[str, Any]] = []
    for sl in storyboard.beat_slides:
        img_uri = sl.image_data_uri or _file_to_data_uri(sl.image_path)
        crest_uri = sl.crest_data_uri or _file_to_data_uri(sl.crest_path)
        # فقط ۱–۲ کلمهٔ انفجاری روی هر ضرب!
        punch = _short_punch_word(sl.stat_badge or sl.title_fa, max_words=2)
        slides_payload.append({
            "word": punch,
            "image": img_uri,
            "crest": crest_uri,
            "accent": sl.accent_hex or storyboard.accent_hex,
        })

    layers_payload: list[dict[str, Any]] = []
    for ly in storyboard.climax_layers:
        uri = ly.image_data_uri or _file_to_data_uri(ly.image_path)
        layers_payload.append({
            "label": _short_punch_word(ly.label_fa, max_words=2),
            "image": uri,
            "role": ly.role,
            "accent": ly.accent_hex or storyboard.accent_hex,
            "driftX": ly.drift_x,
            "driftY": ly.drift_y,
            "scaleStart": ly.scale_start,
            "scaleEnd": ly.scale_end,
        })

    cfg = {
        "width": width,
        "height": height,
        "duration": beat_grid.duration_sec,
        "beatTimes": list(beat_grid.beat_times),
        "dropTime": beat_grid.drop_time,
        "outroTime": beat_grid.outro_time,
        "climaxHeadline": storyboard.climax_headline_fa or storyboard.title_fa,
        "climaxBadge": storyboard.climax_badge_text or "VS",
        "accent": storyboard.accent_hex,
        "accent2": storyboard.accent2_hex,
        "slides": slides_payload,
        "layers": layers_payload,
    }
    cfg_json = json.dumps(cfg, ensure_ascii=False).replace("</", "<\\/")

    layer_divs = []
    for i, ly in enumerate(layers_payload):
        role = esc(ly["role"])
        img_html = f'<img src="{ly["image"]}" alt="" />' if ly["image"] else ""
        if img_html:
            layer_divs.append(f'<div id="clx_{i}" class="clx-layer role-{role}">{img_html}</div>')
    layers_markup = "\n".join(layer_divs)

    bars_markup = "\n".join(f'<div id="bseg_{i}" class="bseg"></div>' for i in range(max(1, len(slides_payload))))
    # ۱۸ ذرهٔ درخشان استادیوم (Embers / Stadium Sparks) برای صحنهٔ پایانی
    sparks_markup = "\n".join(
        f'<div class="spark" id="sp_{i}" style="left:{(i * 59) % 94 + 3}%; top:{(i * 43) % 86 + 7}%; width:{6 + (i % 4) * 3}px; height:{6 + (i % 4) * 3}px;"></div>'
        for i in range(18)
    )

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8" />
<style>
{font_css}
* {{ box-sizing: border-box; margin: 0; padding: 0; }}
html, body {{
  width: {width}px; height: {height}px; overflow: hidden;
  background: #071022; color: #F8FAFC;
  font-family: 'Vazirmatn', 'Space Grotesk', system-ui, sans-serif;
}}
#stage {{
  position: relative; width: {width}px; height: {height}px; overflow: hidden;
  background: #071022;
}}

/* پس‌زمینهٔ ۱۰۰٪ فوتبالی: چمن شب استادیوم + خطوط زمین تاکتیکی + نورافکن‌ها */
#turfBg {{
  position: absolute; inset: -60px; z-index: 1;
  background:
    repeating-linear-gradient(0deg, rgba(16,185,129,0.065) 0px, rgba(16,185,129,0.065) 74px, rgba(7,16,34,0.0) 74px, rgba(7,16,34,0.0) 148px),
    radial-gradient(ellipse at 50% 42%, rgba(16,185,129,0.16) 0%, rgba(13,23,48,0.92) 58%, #050B18 100%);
}}
#pitchSvg {{
  position: absolute; inset: 0; width: 100%; height: 100%; z-index: 2; opacity: 0.75; pointer-events: none;
}}
.floodlight {{
  position: absolute; top: -120px; width: 620px; height: 1500px; z-index: 3; pointer-events: none;
  transform-origin: top center; filter: blur(28px);
}}
#flLeft {{
  left: -140px;
  background: conic-gradient(from 155deg at 50% 0%, transparent 0deg, rgba(226,242,255,0.22) 18deg, rgba(16,185,129,0.10) 32deg, transparent 48deg);
}}
#flRight {{
  right: -140px;
  background: conic-gradient(from 160deg at 50% 0%, transparent 0deg, rgba(230,46,69,0.22) 18deg, rgba(226,242,255,0.14) 32deg, transparent 48deg);
}}
#scanlines {{
  position: absolute; inset: 0; z-index: 42; pointer-events: none; opacity: 0.14;
  background: repeating-linear-gradient(180deg, rgba(255,255,255,0.06) 0px, rgba(255,255,255,0.06) 1px, transparent 1px, transparent 5px);
}}

/* کادر چهارگوشه قرمز یکپارچه XGPedia */
.corner {{ position: absolute; width: 46px; height: 46px; border: 5px solid {esc(storyboard.accent_hex)}; pointer-events: none; z-index: 46; }}
.c-tl {{ top: 34px; left: 34px; border-right: 0; border-bottom: 0; }}
.c-tr {{ top: 34px; right: 34px; border-left: 0; border-bottom: 0; }}
.c-bl {{ bottom: 34px; left: 34px; border-right: 0; border-top: 0; }}
.c-br {{ bottom: 34px; right: 34px; border-left: 0; border-top: 0; }}

#beatBar {{ position: absolute; top: 22px; left: 56px; right: 56px; display: flex; gap: 8px; z-index: 48; }}
.bseg {{ flex: 1; height: 7px; border-radius: 99px; background: rgba(255,255,255,0.16); }}
.bseg.on {{ background: {esc(storyboard.accent_hex)}; box-shadow: 0 0 14px {esc(storyboard.accent_hex)}; }}
#wmTop {{ position: absolute; top: 52px; left: 56px; height: 44px; z-index: 48; opacity: 0.94; }}

/* افکت‌های ضرب (فلاش، موج راداری، خطوط سرعت، برش نوری) */
#flashOverlay {{ position: absolute; inset: 0; background: #FFFFFF; opacity: 0; pointer-events: none; z-index: 55; }}
#radarPulse {{
  position: absolute; left: 50%; top: 45%; width: 220px; height: 220px; margin: -110px 0 0 -110px;
  border-radius: 50%; border: 6px solid #10B981; opacity: 0; pointer-events: none; z-index: 22;
}}
#shockwave {{
  position: absolute; left: 50%; top: 46%; width: 140px; height: 140px; margin: -70px 0 0 -70px;
  border-radius: 50%; border: 12px solid {esc(storyboard.accent_hex)}; box-shadow: 0 0 60px {esc(storyboard.accent_hex)};
  opacity: 0; pointer-events: none; z-index: 50;
}}
#slashBeam {{
  position: absolute; left: -20%; top: 44%; width: 140%; height: 18px;
  background: linear-gradient(90deg, transparent, #FFFFFF, {esc(storyboard.accent_hex)}, transparent);
  transform: rotate(-18deg); filter: blur(3px); opacity: 0; pointer-events: none; z-index: 52;
}}

/* فاز ۱: ضرب‌های سریع — تمیز، بدون باکس شلوغ، فقط عکس بزرگ + ۱ واژه کوبنده */
#beatScene {{ position: absolute; inset: 0; z-index: 20; perspective: 1200px; }}
#beatBg {{
  position: absolute; inset: -50px; background-size: cover; background-position: center;
  filter: blur(18px) brightness(0.24) saturate(1.25); transform-origin: center;
}}
#beatCrest {{
  position: absolute; top: 52px; right: 56px; width: 118px; height: 118px; object-fit: contain;
  filter: drop-shadow(0 12px 26px rgba(0,0,0,0.65)); z-index: 30;
}}
#beatHeroWrap {{
  position: absolute; left: 50%; top: 10%; width: 88%; height: 64%; transform: translateX(-50%);
  display: flex; align-items: center; justify-content: center;
}}
#beatHeroImg {{
  max-width: 100%; max-height: 100%; object-fit: contain;
  filter: drop-shadow(0 28px 52px rgba(0,0,0,0.78)) drop-shadow(0 0 36px rgba(230,46,69,0.42));
}}
#beatWordWrap {{
  position: absolute; left: 40px; right: 40px; bottom: 110px; text-align: center; z-index: 32;
}}
#beatWord {{
  display: inline-block; font-size: 98px; font-weight: 900; line-height: 1.05; color: #FFFFFF;
  text-shadow: 0 12px 34px rgba(0,0,0,0.88), 0 0 32px rgba(230,46,69,0.55);
  letter-spacing: -1px;
}}
#beatUnderline {{
  width: 220px; height: 8px; margin: 16px auto 0; border-radius: 99px;
  background: linear-gradient(90deg, transparent, {esc(storyboard.accent_hex)}, #FFFFFF, {esc(storyboard.accent_hex)}, transparent);
}}

/* فاز ۲: ضرب آخر (Drop) — کلاژ چندلایه سینمایی با حرکت آهسته و نشان VS درخشان */
#climaxScene {{ position: absolute; inset: 0; z-index: 25; opacity: 0; overflow: hidden; }}
#climaxWatermark {{
  position: absolute; left: -10%; top: 24%; width: 120%; text-align: center;
  font-family: 'Space Grotesk', sans-serif; font-size: 240px; font-weight: 900;
  color: rgba(255,255,255,0.055); letter-spacing: 18px; pointer-events: none; z-index: 2;
}}
#centerBolt {{
  position: absolute; left: 50%; top: 8%; bottom: 18%; width: 6px; margin-left: -3px; z-index: 9;
  background: linear-gradient(180deg, transparent, #FFFFFF, {esc(storyboard.accent_hex)}, #10B981, transparent);
  box-shadow: 0 0 34px {esc(storyboard.accent_hex)}, 0 0 14px #FFFFFF;
  transform: skewX(-7deg); opacity: 0.9;
}}
.clx-layer {{ position: absolute; display: flex; align-items: center; justify-content: center; will-change: transform, opacity; }}
.clx-layer img {{ max-width: 100%; max-height: 100%; object-fit: contain; }}
.role-backdrop {{ inset: -60px; z-index: 1; opacity: 0.34; }}
.role-backdrop img {{ width: 100%; height: 100%; object-fit: cover; filter: blur(6px) brightness(0.45) contrast(1.2); }}
.role-left {{ left: -2%; top: 14%; width: 58%; height: 64%; z-index: 6; }}
.role-left img {{ filter: drop-shadow(0 28px 50px rgba(0,0,0,0.85)) drop-shadow(-14px 0 36px rgba(230,46,69,0.55)); }}
.role-right {{ right: -2%; top: 14%; width: 58%; height: 64%; z-index: 7; }}
.role-right img {{ filter: drop-shadow(0 28px 50px rgba(0,0,0,0.85)) drop-shadow(14px 0 36px rgba(16,185,129,0.55)); }}
.role-center {{ left: 10%; top: 11%; width: 80%; height: 66%; z-index: 8; }}
.role-center img {{ filter: drop-shadow(0 30px 58px rgba(0,0,0,0.85)) drop-shadow(0 0 42px rgba(230,46,69,0.5)); }}
.role-crest_left {{ left: 6%; top: 9%; width: 165px; height: 165px; z-index: 12; }}
.role-crest_left img {{ filter: drop-shadow(0 14px 30px rgba(0,0,0,0.75)); }}
.role-crest_right {{ right: 6%; top: 9%; width: 165px; height: 165px; z-index: 12; }}
.role-crest_right img {{ filter: drop-shadow(0 14px 30px rgba(0,0,0,0.75)); }}

#vsMedal {{
  position: absolute; left: 50%; top: 44%; width: 158px; height: 158px; margin: -79px 0 0 -79px; z-index: 15;
  border-radius: 50%; display: flex; align-items: center; justify-content: center;
  background: radial-gradient(circle at 32% 30%, #FF4D63, #B91C1C 62%, #450A0A 100%);
  border: 5px solid rgba(255,255,255,0.85);
  box-shadow: 0 0 55px rgba(230,46,69,0.9), 0 18px 40px rgba(0,0,0,0.75);
  font-family: 'Space Grotesk', 'Vazirmatn', sans-serif; font-size: 56px; font-weight: 900; color: #FFFFFF;
}}
#vsRing {{
  position: absolute; left: 50%; top: 44%; width: 224px; height: 224px; margin: -112px 0 0 -112px; z-index: 14;
  border-radius: 50%; border: 3px dashed rgba(255,255,255,0.55);
}}
.spark {{
  position: absolute; border-radius: 50%; z-index: 18; pointer-events: none;
  background: radial-gradient(circle, #FFFFFF 0%, {esc(storyboard.accent_hex)} 65%, transparent 100%);
  box-shadow: 0 0 14px {esc(storyboard.accent_hex)};
}}

/* نوار شیشه‌ای مدرن پایین در صحنه پایانی (تمیز، بدون شلوغی) */
#climaxRibbon {{
  position: absolute; left: 48px; right: 48px; bottom: 82px; z-index: 22;
  padding: 26px 32px; border-radius: 24px; text-align: center;
  background: linear-gradient(90deg, rgba(7,16,34,0.88), rgba(13,26,52,0.92), rgba(7,16,34,0.88));
  border-top: 3px solid {esc(storyboard.accent_hex)};
  border-bottom: 2px solid rgba(255,255,255,0.14);
  box-shadow: 0 24px 60px rgba(0,0,0,0.78);
}}
#climaxTitle {{ font-size: 54px; font-weight: 900; color: #FFFFFF; letter-spacing: -0.5px; }}
#climaxBrand {{
  margin-top: 10px; font-family: 'Space Grotesk', sans-serif; font-size: 24px; font-weight: 800;
  color: #10B981; letter-spacing: 3px;
}}

/* اوترو امضادار */
#outroScene {{
  position: absolute; inset: 0; z-index: 40; opacity: 0;
  background: radial-gradient(circle at center, rgba(230,46,69,0.22), #050B18 70%);
  display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 22px;
}}
#outroLogo {{ width: 260px; height: auto; object-fit: contain; }}
#outroHandle {{ font-family: 'Space Grotesk', sans-serif; font-size: 46px; font-weight: 900; letter-spacing: 4px; color: #FFFFFF; }}
</style>
</head>
<body>
<div id="stage">
  <div id="turfBg"></div>
  <svg id="pitchSvg" viewBox="0 0 {width} {height}" preserveAspectRatio="none">
    <rect x="44" y="44" width="{width - 88}" height="{height - 88}" rx="12" fill="none" stroke="rgba(255,255,255,0.11)" stroke-width="2.5"/>
    <line x1="44" y1="{height // 2}" x2="{width - 44}" y2="{height // 2}" stroke="rgba(255,255,255,0.11)" stroke-width="2.5"/>
    <circle cx="{width // 2}" cy="{height // 2}" r="{int(min(width, height) * 0.16)}" fill="none" stroke="rgba(255,255,255,0.12)" stroke-width="2.5"/>
    <circle cx="{width // 2}" cy="{height // 2}" r="{int(min(width, height) * 0.29)}" fill="none" stroke="rgba(16,185,129,0.14)" stroke-width="2" stroke-dasharray="10 12"/>
    <rect x="{int(width * 0.22)}" y="44" width="{int(width * 0.56)}" height="{int(height * 0.12)}" fill="none" stroke="rgba(255,255,255,0.10)" stroke-width="2"/>
    <rect x="{int(width * 0.22)}" y="{height - 44 - int(height * 0.12)}" width="{int(width * 0.56)}" height="{int(height * 0.12)}" fill="none" stroke="rgba(255,255,255,0.10)" stroke-width="2"/>
    <path d="M 110 {int(height * 0.72)} Q {width // 2} {int(height * 0.28)} {width - 110} {int(height * 0.62)}" fill="none" stroke="rgba(230,46,69,0.22)" stroke-width="3" stroke-dasharray="12 10"/>
  </svg>
  <div class="floodlight" id="flLeft"></div>
  <div class="floodlight" id="flRight"></div>
  <div id="scanlines"></div>

  <div class="corner c-tl"></div><div class="corner c-tr"></div>
  <div class="corner c-bl"></div><div class="corner c-br"></div>
  <div id="beatBar">{bars_markup}</div>
  {f'<img id="wmTop" src="{emblem}" alt="XGPedia" />' if emblem else ''}

  <div id="beatScene">
    <div id="beatBg"></div>
    <div id="radarPulse"></div>
    <img id="beatCrest" alt="" style="display:none;" />
    <div id="beatHeroWrap"><img id="beatHeroImg" alt="" style="display:none;" /></div>
    <div id="beatWordWrap">
      <div id="beatWord"></div>
      <div id="beatUnderline"></div>
    </div>
  </div>

  <div id="climaxScene">
    <div id="climaxWatermark">XGPEDIA</div>
    {layers_markup}
    <div id="centerBolt"></div>
    <div id="vsRing"></div>
    <div id="vsMedal">{esc(cfg['climaxBadge'])}</div>
    {sparks_markup}
    <div id="climaxRibbon">
      <div id="climaxTitle">{esc(cfg['climaxHeadline'])}</div>
      <div id="climaxBrand">@XGPEDIA • FOOTBALL ANALYTICS</div>
    </div>
  </div>

  <div id="outroScene">
    {f'<img id="outroLogo" src="{emblem}" alt="XGPedia" />' if emblem else ''}
    <div id="outroHandle">@XGPedia</div>
  </div>

  <div id="slashBeam"></div>
  <div id="shockwave"></div>
  <div id="flashOverlay"></div>
</div>
<script>
const CFG = {cfg_json};
const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
const easeOutExpo = (x) => (x >= 1 ? 1 : 1 - Math.pow(2, -10 * x));
const easeOutBack = (x) => {{ const c1 = 1.70158, c3 = c1 + 1; return 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2); }};

let lastSlideIdx = -1;
function applySlide(idx) {{
  if (idx === lastSlideIdx || !CFG.slides.length) return;
  lastSlideIdx = idx;
  const s = CFG.slides[idx % CFG.slides.length];
  document.getElementById('beatWord').textContent = s.word || '';
  const hi = document.getElementById('beatHeroImg');
  const bg = document.getElementById('beatBg');
  if (s.image) {{
    hi.src = s.image; hi.style.display = 'block';
    bg.style.backgroundImage = `url("${{s.image}}")`;
  }} else {{
    hi.style.display = 'none';
    bg.style.backgroundImage = 'none';
  }}
  const cr = document.getElementById('beatCrest');
  if (s.crest) {{ cr.src = s.crest; cr.style.display = 'block'; }} else {{ cr.style.display = 'none'; }}
  for (let i = 0; i < CFG.slides.length; i++) {{
    const el = document.getElementById(`bseg_${{i}}`);
    if (el) el.className = i <= idx ? 'bseg on' : 'bseg';
  }}
}}

window.__setTime = function(t) {{
  const stage = document.getElementById('stage');
  const beatScene = document.getElementById('beatScene');
  const climaxScene = document.getElementById('climaxScene');
  const outroScene = document.getElementById('outroScene');
  const flash = document.getElementById('flashOverlay');
  const shock = document.getElementById('shockwave');
  const slash = document.getElementById('slashBeam');
  const pulse = document.getElementById('radarPulse');

  // چرخش آرام نورافکن‌های استادیوم در کل ویدیو
  document.getElementById('flLeft').style.transform = `rotate(${{(Math.sin(t * 1.1) * 14 - 8).toFixed(2)}}deg)`;
  document.getElementById('flRight').style.transform = `rotate(${{(Math.cos(t * 0.95) * 14 + 8).toFixed(2)}}deg)`;

  if (t < CFG.dropTime) {{
    beatScene.style.opacity = 1;
    climaxScene.style.opacity = 0;
    outroScene.style.opacity = 0;
    shock.style.opacity = 0;

    let idx = 0;
    for (let i = 0; i < CFG.beatTimes.length; i++) {{
      if (t >= CFG.beatTimes[i]) idx = i;
    }}
    applySlide(idx);
    const lt = Math.max(0, t - (CFG.beatTimes[idx] || 0));
    // افکت پانچ سه‌بعدی + چرخش زاویه دوربین روی هر ضرب
    const punch = 1.22 - 0.20 * easeOutExpo(clamp(lt / 0.26, 0, 1));
    const tilt = ((idx % 2 === 0 ? 1 : -1) * 9.0) * (1 - easeOutExpo(clamp(lt / 0.28, 0, 1)));
    const shakeX = Math.sin(lt * 95) * Math.exp(-lt * 19) * 14;
    const shakeY = Math.cos(lt * 80) * Math.exp(-lt * 19) * 9;
    stage.style.transform = `translate(${{shakeX.toFixed(1)}}px, ${{shakeY.toFixed(1)}}px)`;
    document.getElementById('beatHeroWrap').style.transform = `translateX(-50%) scale(${{punch.toFixed(4)}}) rotateY(${{tilt.toFixed(2)}}deg)`;
    document.getElementById('beatBg').style.transform = `scale(${{(1.06 + lt * 0.14).toFixed(4)}})`;

    // ضربه کلمه تک‌واژه‌ای
    const wp = easeOutBack(clamp(lt / 0.22, 0, 1));
    document.getElementById('beatWordWrap').style.transform = `scale(${{(0.75 + 0.25 * wp).toFixed(4)}})`;

    // حلقه رادار فوتبالی روی هر ضرب
    const rp = clamp(lt / 0.42, 0, 1);
    pulse.style.opacity = ((1 - rp) * 0.72).toFixed(3);
    pulse.style.transform = `scale(${{(0.8 + rp * 4.2).toFixed(2)}})`;

    // برش نوری مورب + فلاش
    const slP = clamp(lt / 0.20, 0, 1);
    slash.style.opacity = ((1 - slP) * 0.85).toFixed(3);
    slash.style.transform = `translateY(${{((slP - 0.5) * 420).toFixed(1)}}px) rotate(-18deg)`;
    flash.style.opacity = clamp(0.48 * Math.exp(-lt * 20), 0, 0.55);
  }} else {{
    beatScene.style.opacity = 0;
    pulse.style.opacity = 0;
    const dt = t - CFG.dropTime;
    const slowDur = Math.max(1.2, CFG.outroTime - CFG.dropTime);
    const pSlow = clamp(dt / slowDur, 0, 1);

    const shake = Math.sin(dt * 65) * Math.exp(-dt * 11) * 18;
    stage.style.transform = `translate(${{shake.toFixed(1)}}px, ${{(shake * 0.55).toFixed(1)}}px)`;
    flash.style.opacity = clamp(0.85 * Math.exp(-dt * 9.5), 0, 0.9);

    const swP = clamp(dt / 0.75, 0, 1);
    shock.style.opacity = ((1 - swP) * 0.92).toFixed(3);
    shock.style.transform = `scale(${{(1 + swP * 15).toFixed(2)}})`;
    slash.style.opacity = clamp(0.95 * Math.exp(-dt * 8), 0, 1);
    slash.style.transform = `rotate(-18deg) scaleY(${{(1 + Math.exp(-dt * 6) * 2.5).toFixed(2)}})`;

    climaxScene.style.opacity = t < CFG.outroTime ? 1 : clamp(1 - (t - CFG.outroTime) / 0.35, 0, 1);

    // حرکت آرام واترمارک پس‌زمینه + چرخش حلقه VS
    document.getElementById('climaxWatermark').style.transform = `translateX(${{((pSlow - 0.5) * 120).toFixed(1)}}px)`;
    const vmP = easeOutBack(clamp(dt / 0.45, 0, 1));
    const vmPulse = 1 + Math.sin(dt * 4.2) * 0.045;
    document.getElementById('vsMedal').style.transform = `scale(${{(vmP * vmPulse).toFixed(4)}})`;
    document.getElementById('vsRing').style.transform = `rotate(${{(dt * 38).toFixed(1)}}deg) scale(${{(0.85 + 0.15 * vmP).toFixed(4)}})`;

    // لایه‌های بازیکنان و لوگوها روی هم با حرکت اسلوموشن پارالاکس
    CFG.layers.forEach((ly, i) => {{
      const el = document.getElementById(`clx_${{i}}`);
      if (!el) return;
      const enterP = easeOutBack(clamp((dt - i * 0.05) / 0.48, 0, 1));
      const sc = ly.scaleStart + (ly.scaleEnd - ly.scaleStart) * pSlow;
      const dx = ly.driftX * pSlow;
      const dy = ly.driftY * pSlow + Math.sin(dt * 1.5 + i * 1.2) * 8;
      el.style.opacity = clamp((dt - i * 0.04) / 0.20, 0, 1);
      el.style.transform = `translate(${{dx.toFixed(1)}}px, ${{dy.toFixed(1)}}px) scale(${{(sc * (0.86 + 0.14 * clamp(enterP, 0, 1))).toFixed(4)}})`;
    }});

    // ذرات درخشان شناور استادیوم در اسلوموشن
    for (let i = 0; i < 18; i++) {{
      const sp = document.getElementById(`sp_${{i}}`);
      if (!sp) continue;
      const driftY = -dt * (22 + (i % 5) * 10);
      const driftX = Math.sin(dt * 1.8 + i) * 24;
      sp.style.transform = `translate(${{driftX.toFixed(1)}}px, ${{driftY.toFixed(1)}}px)`;
      sp.style.opacity = (0.35 + 0.55 * Math.abs(Math.sin(dt * 2.5 + i))).toFixed(2);
    }}

    const rp = easeOutExpo(clamp(dt / 0.45, 0, 1));
    document.getElementById('climaxRibbon').style.transform = `translateY(${{((1 - rp) * 70).toFixed(1)}}px)`;

    outroScene.style.opacity = t >= CFG.outroTime ? clamp((t - CFG.outroTime) / 0.35, 0, 1) : 0;
  }}
}};
window.__setTime(0);
</script>
</body>
</html>"""


def render_beat_video_native(
    storyboard: VideoStoryboard,
    output_mp4: Path | str,
    *,
    beat_grid: BeatGrid | None = None,
    audio_wav: Path | None = None,
) -> VideoRenderResult:
    """موتور سریع و ۱۰۰٪ آفلاین (PIL + FFmpeg) بدون بن‌بست Pipe روی ویندوز."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return VideoRenderResult(ok=False, template_id=storyboard.template_id, engine="native", error="FFmpeg نصب نیست.")

    width, height = ASPECT_DIMENSIONS.get(storyboard.aspect, (1080, 1920))
    fps = max(15, min(30, int(storyboard.fps or 24)))
    slides = storyboard.beat_slides or [BeatSlide(title_fa=storyboard.title_fa)]
    out_p = Path(output_mp4)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="xgp_beatsync_") as tmpdir:
        tmp = Path(tmpdir)
        grid = beat_grid or synthesize_epic_drum_track(
            tmp / "epic_drums.wav",
            num_beat_cuts=len(slides),
            style=storyboard.music_style,
            slowmo_duration_sec=storyboard.slowmo_duration_sec,
            outro_sec=storyboard.outro_sec,
        )
        final_audio = audio_wav or storyboard.custom_audio_path or grid.wav_path

        logo_img = _safe_open_rgba(ROOT / "brand" / "logo" / "png" / "logo-xg-white.png")
        pre_cards = [
            _build_native_beat_card(sl, width, height, logo_img, i, len(slides))
            for i, sl in enumerate(slides)
        ]

        accent = _hex_to_rgb(storyboard.accent_hex, (230, 46, 69))
        climax_bg = _draw_football_stadium_bg(width, height, accent)
        loaded_layers: list[tuple[ClimaxLayer, Image.Image]] = []
        for ly in storyboard.climax_layers:
            im = _safe_open_rgba(ly.image_path)
            if im is None:
                continue
            if ly.role == "backdrop":
                fitted = _cover_fit(im, int(width * 1.15), int(height * 1.15))
                fitted = ImageEnhance.Brightness(fitted).enhance(0.40).filter(ImageFilter.GaussianBlur(radius=6))
            elif ly.role in ("crest_left", "crest_right"):
                fitted = _contain_fit(im, max(135, width // 7), max(135, width // 7))
            elif ly.role in ("left", "right"):
                fitted = _contain_fit(im, int(width * 0.56), int(height * 0.58))
            else:
                fitted = _contain_fit(im, int(width * 0.72), int(height * 0.60))
            loaded_layers.append((ly, fitted))

        # نوار شیشه‌ای مدرن پایین + مدال VS درخشان در مرکز صحنه پایانی
        overlay_hud = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        hd = ImageDraw.Draw(overlay_hud, "RGBA")
        # خط نوری میانی
        hd.line((width // 2, int(height * 0.12), width // 2, int(height * 0.78)), fill=(*accent, 190), width=5)
        # مدال VS مرکزی
        mcx, mcy, mr = width // 2, int(height * 0.44), max(64, width // 14)
        hd.ellipse((mcx - mr - 10, mcy - mr - 10, mcx + mr + 10, mcy + mr + 10), fill=(*accent, 80))
        hd.ellipse((mcx - mr, mcy - mr, mcx + mr, mcy + mr), fill=(*accent, 245), outline=(255, 255, 255, 230), width=4)
        f_vs = _load_pil_font(max(44, width // 21), bold=True)
        hd.text((mcx, mcy), (storyboard.climax_badge_text or "VS")[:4], fill=(255, 255, 255, 255), font=f_vs, anchor="mm")

        b_top = int(height * 0.80)
        hd.rounded_rectangle((44, b_top, width - 44, height - 68), radius=24, fill=(8, 16, 34, 232), outline=(*accent, 225), width=3)
        f_ct = _load_pil_font(max(46, width // 20), bold=True)
        f_sub = _load_pil_font(max(22, width // 42), bold=True)
        hd.text((width // 2, b_top + 56), (storyboard.climax_headline_fa or storyboard.title_fa)[:40], fill=(255, 255, 255, 255), font=f_ct, anchor="mm")
        hd.text((width // 2, b_top + 114), "@XGPEDIA  •  FOOTBALL ANALYTICS", fill=(16, 185, 129, 245), font=f_sub, anchor="mm")
        if logo_img is not None:
            lm = _contain_fit(logo_img, 140, 48)
            overlay_hud.alpha_composite(lm, (56, 54))

        outro_frame = _draw_football_stadium_bg(width, height, accent)
        od = ImageDraw.Draw(outro_frame, "RGBA")
        if logo_img is not None:
            big_l = _contain_fit(logo_img, int(width * 0.44), int(height * 0.16))
            outro_frame.alpha_composite(big_l, ((width - big_l.width) // 2, height // 2 - big_l.height - 16))
        od.text((width // 2, height // 2 + 44), "@XGPedia", fill=(255, 255, 255, 255), font=f_ct, anchor="mm")

        total_frames = max(fps * 3, int(math.ceil(grid.duration_sec * fps)))
        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "rawvideo",
            "-vcodec",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{width}x{height}",
            "-r",
            str(fps),
            "-i",
            "pipe:0",
            "-i",
            str(final_audio),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "21",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_p),
        ]

        ff_log = tmp / "ffmpeg_stderr.log"
        ff_err_f = ff_log.open("wb")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_err_f)
        assert proc.stdin is not None
        try:
            slow_span = max(1.0, grid.outro_time - grid.drop_time)
            for fidx in range(total_frames):
                t = fidx / float(fps)
                if t < grid.drop_time:
                    s_idx, lt = _active_beat_index(t, grid.beat_times)
                    base_card = pre_cards[s_idx % len(pre_cards)]
                    zoom = 1.0 + 0.16 * math.exp(-lt * 10.0)
                    zw, zh = int(width * zoom), int(height * zoom)
                    if zoom > 1.005:
                        z_img = base_card.resize((zw, zh), Image.Resampling.BILINEAR)
                        x0 = (zw - width) // 2
                        y0 = (zh - height) // 2
                        frame = z_img.crop((x0, y0, x0 + width, y0 + height))
                    else:
                        frame = base_card.copy()
                    flash_a = int(125 * math.exp(-lt * 19.0))
                    if flash_a > 6:
                        frame = Image.alpha_composite(frame, Image.new("RGBA", (width, height), (255, 255, 255, flash_a)))
                elif t < grid.outro_time:
                    dt = t - grid.drop_time
                    p = min(1.0, max(0.0, dt / slow_span))
                    frame = climax_bg.copy()
                    for idx_l, (ly, im_l) in enumerate(loaded_layers):
                        sc = ly.scale_start + (ly.scale_end - ly.scale_start) * p
                        nw = max(4, int(im_l.width * sc))
                        nh = max(4, int(im_l.height * sc))
                        scaled = im_l.resize((nw, nh), Image.Resampling.BILINEAR)
                        dx = int(ly.drift_x * p)
                        dy = int(ly.drift_y * p + math.sin(dt * 1.5 + idx_l) * 6.0)
                        if ly.role == "backdrop":
                            px, py = (width - nw) // 2 + dx, (height - nh) // 2 + dy
                        elif ly.role == "left":
                            px, py = int(width * 0.02) + dx, int(height * 0.15) + dy
                        elif ly.role == "right":
                            px, py = width - nw - int(width * 0.02) - dx, int(height * 0.15) + dy
                        elif ly.role == "crest_left":
                            px, py = int(width * 0.06) + dx, int(height * 0.09) + dy
                        elif ly.role == "crest_right":
                            px, py = width - nw - int(width * 0.06) - dx, int(height * 0.09) + dy
                        else:
                            px, py = (width - nw) // 2 + dx, int(height * 0.12) + dy
                        frame.alpha_composite(scaled, (px, py))
                    frame = Image.alpha_composite(frame, overlay_hud)
                    flash_a = int(190 * math.exp(-dt * 8.5))
                    if flash_a > 6:
                        frame = Image.alpha_composite(frame, Image.new("RGBA", (width, height), (255, 255, 255, flash_a)))
                else:
                    ot = min(1.0, (t - grid.outro_time) / 0.35)
                    frame = Image.blend(climax_bg, outro_frame, ot)

                proc.stdin.write(frame.convert("RGB").tobytes())
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            proc.wait(timeout=90)
            ff_err_f.close()
            stderr_bytes = ff_log.read_bytes() if ff_log.exists() else b""

        if proc.returncode != 0 or not out_p.exists() or out_p.stat().st_size < 2048:
            if out_p.exists():
                try:
                    out_p.unlink(missing_ok=True)
                except Exception:
                    pass
            err = stderr_bytes.decode("utf-8", errors="ignore")[-400:]
            return VideoRenderResult(ok=False, template_id=storyboard.template_id, engine="native", error=f"FFmpeg error: {err}")

        return VideoRenderResult(
            ok=True,
            video_path=out_p,
            template_id=storyboard.template_id,
            engine="native",
            music_style=grid.style,
            aspect=storyboard.aspect,
            duration_sec=grid.duration_sec,
            beat_count=len(grid.beat_times),
            drop_time=grid.drop_time,
        )


async def render_beat_video_html_async(
    storyboard: VideoStoryboard,
    output_mp4: Path | str,
    *,
    beat_grid: BeatGrid | None = None,
    audio_wav: Path | None = None,
) -> VideoRenderResult:
    """موتور HTML5/CSS3/SVG سینمایی با Playwright (تایپوگرافی فارسی بی‌نقص + افکت‌های فوتبالی)."""
    ffmpeg = find_ffmpeg()
    if not ffmpeg:
        return VideoRenderResult(ok=False, template_id=storyboard.template_id, engine="html", error="FFmpeg نصب نیست.")

    width, height = ASPECT_DIMENSIONS.get(storyboard.aspect, (1080, 1920))
    fps = max(18, min(30, int(storyboard.fps or 24)))
    slides = storyboard.beat_slides or [BeatSlide(title_fa=storyboard.title_fa)]
    out_p = Path(output_mp4)
    out_p.parent.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix="xgp_htmlbeat_") as tmpdir:
        tmp = Path(tmpdir)
        grid = beat_grid or synthesize_epic_drum_track(
            tmp / "epic_drums.wav",
            num_beat_cuts=len(slides),
            style=storyboard.music_style,
            slowmo_duration_sec=storyboard.slowmo_duration_sec,
            outro_sec=storyboard.outro_sec,
        )
        final_audio = audio_wav or storyboard.custom_audio_path or grid.wav_path
        used_narr = False
        if storyboard.narration_text:
            nr = await synthesize_persian_narration_async(storyboard.narration_text, tmp / "voice.mp3")
            if nr.ok and nr.audio_path:
                mixed = mix_music_with_narration(final_audio, nr.audio_path, tmp / "mixed.wav")
                if mixed:
                    final_audio = mixed
                    used_narr = True

        html_doc = build_beat_motion_html(storyboard, grid)
        total_frames = max(fps * 3, int(math.ceil(grid.duration_sec * fps)))

        try:
            from playwright.async_api import async_playwright
        except Exception as exc:
            return VideoRenderResult(ok=False, template_id=storyboard.template_id, engine="html", error=f"Playwright unavailable: {exc}")

        cmd = [
            ffmpeg,
            "-y",
            "-loglevel",
            "error",
            "-f",
            "image2pipe",
            "-vcodec",
            "mjpeg",
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
            "-i",
            str(final_audio),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "160k",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_p),
        ]

        ff_log = tmp / "ffmpeg_stderr.log"
        ff_err_f = ff_log.open("wb")
        proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=ff_err_f)
        assert proc.stdin is not None
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                try:
                    page = await browser.new_page(viewport={"width": width, "height": height}, device_scale_factor=1)
                    await page.set_content(html_doc, wait_until="load")
                    for fidx in range(total_frames):
                        t = fidx / float(fps)
                        await page.evaluate(f"window.__setTime({t:.4f})")
                        shot = await page.screenshot(type="jpeg", quality=90)
                        proc.stdin.write(shot)
                finally:
                    await browser.close()
        finally:
            try:
                proc.stdin.close()
            except Exception:
                pass
            proc.wait(timeout=120)
            ff_err_f.close()
            stderr_bytes = ff_log.read_bytes() if ff_log.exists() else b""

        if proc.returncode != 0 or not out_p.exists() or out_p.stat().st_size < 2048:
            if out_p.exists():
                try:
                    out_p.unlink(missing_ok=True)
                except Exception:
                    pass
            err = stderr_bytes.decode("utf-8", errors="ignore")[-400:]
            return VideoRenderResult(ok=False, template_id=storyboard.template_id, engine="html", error=f"FFmpeg error: {err}")

        return VideoRenderResult(
            ok=True,
            video_path=out_p,
            template_id=storyboard.template_id,
            engine="html",
            music_style=grid.style,
            aspect=storyboard.aspect,
            duration_sec=grid.duration_sec,
            beat_count=len(grid.beat_times),
            drop_time=grid.drop_time,
            used_narration=used_narr,
        )


def composite_ai_broll_with_overlay(
    bg_video_mp4: Path | str,
    overlay_mp4: Path | str,
    output_mp4: Path | str,
    *,
    width: int = 1080,
    height: int = 1920,
    bg_opacity: float = 0.35,
    timeout_sec: float = 120.0,
) -> bool:
    """ترکیب ویدیوی هوش مصنوعی/فوتیج B-Roll با لایهٔ گرافیکی و موزیک طبل XGPedia."""
    ffmpeg = find_ffmpeg()
    bg_p, ov_p, out_p = Path(bg_video_mp4), Path(overlay_mp4), Path(output_mp4)
    if not ffmpeg or not bg_p.exists() or not ov_p.exists():
        return False
    out_p.parent.mkdir(parents=True, exist_ok=True)
    filt = (
        f"[0:v]scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},"
        f"eq=brightness=-0.12:contrast=1.12,format=rgba[bg];"
        f"[1:v]scale={width}:{height},format=rgba,colorchannelmixer=aa={1.0 - bg_opacity:.2f}[ov];"
        f"[bg][ov]overlay=0:0:shortest=1,format=yuv420p[vout]"
    )
    cmd = [
        ffmpeg,
        "-y",
        "-loglevel",
        "error",
        "-stream_loop",
        "-1",
        "-i",
        str(bg_p),
        "-i",
        str(ov_p),
        "-filter_complex",
        filt,
        "-map",
        "[vout]",
        "-map",
        "1:a?",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "20",
        "-c:a",
        "copy",
        "-shortest",
        "-movflags",
        "+faststart",
        str(out_p),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_sec)
        return proc.returncode == 0 and out_p.exists() and out_p.stat().st_size > 2048
    except Exception:
        return False


async def render_storyboard_async(
    storyboard: VideoStoryboard,
    output_mp4: Path | str,
    *,
    engine: str = "auto",
) -> VideoRenderResult:
    """رندر هوشمند سناریو: ابتدا Playwright HTML و در نبود مرورگر fallback به `native`."""
    out_p = Path(output_mp4)
    res: VideoRenderResult
    if engine in ("auto", "html"):
        res = await render_beat_video_html_async(storyboard, out_p)
        if res.ok or engine == "html":
            return _maybe_blend_ai_bg(storyboard, res)
    res = await asyncio.to_thread(render_beat_video_native, storyboard, out_p)
    return _maybe_blend_ai_bg(storyboard, res)


def _maybe_blend_ai_bg(storyboard: VideoStoryboard, res: VideoRenderResult) -> VideoRenderResult:
    if res.ok and res.video_path and storyboard.ai_bg_video_path and Path(storyboard.ai_bg_video_path).exists():
        w, h = ASPECT_DIMENSIONS.get(storyboard.aspect, (1080, 1920))
        blended = res.video_path.with_name(res.video_path.stem + "_ai_blend.mp4")
        if composite_ai_broll_with_overlay(storyboard.ai_bg_video_path, res.video_path, blended, width=w, height=h):
            blended.replace(res.video_path)
            res.used_ai_bg = True
    return res
