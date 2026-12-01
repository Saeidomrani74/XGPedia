"""پوستهٔ واحد دیزاین‌سیستم XGPedia (`unified_shell.py` — فاز ۰).

تمام ۲۵ کارت XGPedia روی این پوستهٔ یگانه سوار می‌شوند تا کادر بیرونی، ۴ گوشهٔ قرمز،
Safe Zoneها، لوگو (`46px`)، هدر ۲ خطی، فوتر با خط گرادیان قرمز، پالت `--xg-*`،
نشان `نمونه استودیو • SAMPLE` و فونت‌های آفلاین کش‌شده در سراسر پروژه ۱۰۰٪ یکسان باشند.
"""
from __future__ import annotations

from typing import Any

from src.xgpedia.render.card_kit.design_tokens import (
    BRAND_LOGO_HEIGHT_PX,
    CORNER_BRACKET_ARM,
    CORNER_BRACKET_COLOR,
    CORNER_BRACKET_INSET,
    CORNER_BRACKET_OPACITY,
    CORNER_BRACKET_WIDTH,
    DESIGN_SYSTEM_ATTR,
    FOOTER_FONT_SIZE_PX,
    FOOTER_PADDING,
    FORMATS,
    HEADER_PADDING,
    MODULE_BAR_H_PX,
    MODULE_BAR_W_PX,
    MODULE_BORDER,
    MODULE_PADDING,
    MODULE_RADIUS_PX,
    MODULE_TAG_SIZE_PX,
    MODULE_TITLE_SIZE_PX,
    OUTER_BORDER_COLOR,
    OUTER_BORDER_INSET,
    OUTER_BORDER_OPACITY,
    OUTER_BORDER_RX,
    OUTER_BORDER_WIDTH,
    PALETTE,
    brand_logo_html,
    css_variables_block,
    get_cached_font_css,
    get_stage_padding,
)
from src.xgpedia.render.card_kit.brand_logos import subbrand_css, subbrand_logo_html
from src.xgpedia.render.card_kit.helpers import esc
from src.xgpedia.render.card_kit.icons import icon_svg


def build_canvas_svg(
    w: int,
    h: int,
    *,
    show_pitch: bool = True,
    accent: str = PALETTE["brand"],
) -> str:
    """ساخت SVG پس‌زمینهٔ واحد شامل گرید تاکتیکی، کادر بیرونی (تصمیم ۱) و ۴ گوشهٔ قرمز (تصمیم ۲)."""
    ins = OUTER_BORDER_INSET
    b_ins = CORNER_BRACKET_INSET
    b_arm = CORNER_BRACKET_ARM
    c_end = b_ins + b_arm
    rx1, rx2 = w - b_ins, w - c_end
    by1, by2 = h - b_ins, h - c_end
    cx = w // 2
    rx_box = w - 147

    pitch_block = ""
    if show_pitch:
        pitch_block = (
            f'<g stroke="#F8FAFC" stroke-opacity=".09" stroke-width="1.5">'
            f'<line x1="{cx}" y1="{ins}" x2="{cx}" y2="{h - ins}" stroke-dasharray="8 8"/>'
            f'<circle cx="{cx}" cy="315" r="145"/></g>'
            f'<g stroke="#F8FAFC" stroke-opacity=".07" stroke-width="1.5">'
            f'<rect x="{ins}" y="145" width="135" height="360"/>'
            f'<path d="M147 245A95 95 0 0 1 147 405"/>'
            f'<rect x="{rx_box}" y="145" width="135" height="360"/>'
            f'<path d="M{rx_box} 245A95 95 0 0 0 {rx_box} 405"/></g>'
            f'<circle cx="{cx}" cy="315" r="245" fill="url(#rf)"/>'
            f'<circle cx="{cx}" cy="315" r="215" stroke="{accent}" stroke-opacity=".18" stroke-width="1.2" stroke-dasharray="4 6"/>'
            f'<circle cx="{cx}" cy="315" r="295" stroke="#F8FAFC" stroke-opacity=".07"/>'
            f'<circle cx="{cx}" cy="315" r="375" stroke="#F8FAFC" stroke-opacity=".045"/>'
        )
    else:
        pitch_block = (
            f'<circle cx="{cx}" cy="{int(h * 0.28)}" r="260" fill="url(#rf)"/>'
            f'<circle cx="{cx}" cy="{int(h * 0.28)}" r="340" stroke="#F8FAFC" stroke-opacity=".05"/>'
        )

    brackets_d = (
        f"M{b_ins} {c_end}V{b_ins}H{c_end}"
        f"M{rx1} {c_end}V{b_ins}H{rx2}"
        f"M{b_ins} {by2}V{by1}H{c_end}"
        f"M{rx1} {by2}V{by1}H{rx2}"
    )

    return (
        f'<svg class="bg-layer" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
        f'preserveAspectRatio="xMidYMid slice" fill="none">'
        f"<defs>"
        f'<pattern id="tg" width="54" height="54" patternUnits="userSpaceOnUse">'
        f'<path d="M54 0H0v54" stroke="#F8FAFC" stroke-opacity=".055"/></pattern>'
        f'<radialGradient id="rf" cx="50%" cy="30%" r="44%">'
        f'<stop offset="0" stop-color="{accent}" stop-opacity=".22"/>'
        f'<stop offset=".55" stop-color="{accent}" stop-opacity=".06"/>'
        f'<stop offset="1" stop-color="{accent}" stop-opacity="0"/></radialGradient>'
        f"</defs>"
        f'<rect width="100%" height="100%" fill="url(#tg)"/>'
        f'<rect x="{ins}" y="{ins}" width="{w - ins * 2}" height="{h - ins * 2}" '
        f'rx="{OUTER_BORDER_RX}" stroke="{OUTER_BORDER_COLOR}" '
        f'stroke-opacity="{OUTER_BORDER_OPACITY}" stroke-width="{OUTER_BORDER_WIDTH}"/>'
        f"{pitch_block}"
        f'<path d="{brackets_d}" stroke="{CORNER_BRACKET_COLOR}" '
        f'stroke-opacity="{CORNER_BRACKET_OPACITY}" stroke-width="{CORNER_BRACKET_WIDTH}"/>'
        f"</svg>"
    )


def build_unified_header(
    *,
    league_title: str,
    round_text: str = "",
    line2_html: str = "",
    extra_line1_html: str = "",
    extra_right_html: str = "",
    league_icon: str = "trophy",
    brand_mono: bool = False,
    subbrand: str = "main",
    subbrand_label: str = "",
    subbrand_accent: str = "",
    logo_uri: str | None = None,
) -> str:
    """سرصفحهٔ ۲ خطی یکپارچه (تصمیم ۴، ۵ و ۱۱): قرص رقابت + قرص قرمز وضعیت + زیرعنوان + لوگوی 46px."""
    ic_html = icon_svg(league_icon, size=20, color=PALETTE["brand"], css_class="xg-hd-ic")
    round_pill = f'<span class="pill-round">{esc(round_text)}</span>' if round_text else ""
    line2_block = f'<div class="hd-line2">{line2_html}</div>' if line2_html else ""
    logo_html = (
        subbrand_logo_html(
            subbrand=subbrand,
            mono=brand_mono,
            custom_label=subbrand_label,
            custom_accent=subbrand_accent,
            logo_uri_override=logo_uri,
        )
        if (subbrand and subbrand != "main") or subbrand_label
        else brand_logo_html(mono=brand_mono, logo_uri_override=logo_uri)
    )
    right_slot = (
        f'<div class="xg-hdr-left">{extra_right_html}<div id="bl" dir="ltr">{logo_html}</div></div>'
        if extra_right_html
        else f'<div id="bl" dir="ltr">{logo_html}</div>'
    )

    return (
        '<header id="cm" class="xg-header">'
        '<div class="hd-right">'
        '<div class="hd-line1">'
        f'<div class="pill-league">{ic_html}<span>{esc(league_title)}</span></div>'
        f"{round_pill}"
        f"{extra_line1_html}"
        "</div>"
        f"{line2_block}"
        "</div>"
        f"{right_slot}"
        "</header>"
    )


def build_unified_footer(
    *,
    micro_tag: str,
    source: str = "",
    handle: str = "@XGPedia",
) -> str:
    """پانویس یکپارچه (تصمیم ۶): خط گرادیان قرمز 1px + تگ رقابت/فصل + @XGPedia | Source."""
    src_clean = (source or "").strip()
    src_block = (
        f'<span class="cf-sep">|</span><span class="cf-src">{esc(src_clean)}</span>'
        if src_clean
        else ""
    )
    return (
        '<footer id="cf" class="xg-footer">'
        '<div class="cf-line"></div>'
        '<div class="cf-row">'
        f'<div class="cf-left"><span class="cf-dot"></span><span dir="ltr" class="cf-tag fm">{esc(micro_tag)}</span></div>'
        f'<div class="cf-right fm" dir="ltr"><span class="cf-handle">{esc(handle)}</span>{src_block}</div>'
        "</div>"
        "</footer>"
    )


def build_sample_pill_html(fmt: str) -> str:
    """نشان استاندارد `نمونه استودیو • SAMPLE` در بالای مرکز بدون تداخل با Safe Zone (تصمیم ۱۰)."""
    top_px = 96 if fmt == "9:16" else 14
    return (
        f'<div class="xg-sample-pill" dir="rtl" style="top:{top_px}px;">'
        "نمونه • SAMPLE"
        "</div>"
    )


def build_unified_base_css(w: int, h: int, fmt: str) -> str:
    """تولید CSS پایهٔ مشترک دیزاین‌سیستم برای تمام ۲۵ کارت (تصمیم‌های ۱ تا ۱۱)."""
    pad = get_stage_padding(fmt)
    return f"""
{css_variables_block()}
*{{box-sizing:border-box;margin:0;padding:0}}
html,body{{width:{w}px;height:{h}px;overflow:hidden;background:#0D1730;background:var(--xg-bg);color:var(--xg-text);
  font-family:var(--xg-font-fa);font-feature-settings:"tnum";font-variant-numeric:tabular-nums}}
.fm{{font-family:var(--xg-font-mono);font-variant-numeric:tabular-nums}}
.fd{{font-family:var(--xg-font-display)}}
.xg-num{{display:inline-block;direction:ltr;unicode-bidi:isolate;font-family:var(--xg-font-mono);font-variant-numeric:tabular-nums}}
#ea{{position:relative;width:{w}px;height:{h}px;background:#0D1730;background:var(--xg-bg);overflow:hidden;
  display:flex;flex-direction:column;justify-content:space-between;padding:{pad.top}px 0 {pad.bottom}px}}
.bg-layer{{position:absolute;inset:0;pointer-events:none;z-index:0}}
.scanlines{{position:absolute;inset:0;pointer-events:none;z-index:0;
  background:repeating-linear-gradient(to bottom,rgba(255,255,255,0.015) 0 1px,transparent 1px 4px)}}

/* ─── Unified Header (Decisions 4 & 5) ─── */
#cm,.xg-header{{position:relative;z-index:10;padding:{HEADER_PADDING};display:flex;align-items:center;justify-content:space-between;gap:12px;flex-shrink:0}}
.hd-right{{display:flex;flex-direction:column;align-items:flex-start;gap:7px;min-width:0;flex:1}}
.hd-line1,.hd-line2{{display:flex;align-items:center;flex-wrap:nowrap;gap:9px;max-width:100%;white-space:nowrap;overflow:hidden}}
.pill-league{{display:inline-flex;align-items:center;gap:8px;padding:5px 14px;border-radius:999px;flex-shrink:0;
  background:rgba(21,35,71,0.92);border:1px solid rgba(248,250,252,0.16);font-size:20px;font-weight:900;color:var(--xg-text)}}
.xg-hd-ic{{flex-shrink:0;display:inline-block}}
.pill-round{{display:inline-flex;align-items:center;padding:5px 14px;border-radius:999px;min-width:0;overflow:hidden;text-overflow:ellipsis;
  background:rgba(230,46,69,0.18);border:1px solid rgba(230,46,69,0.52);color:#FF6B7F;font-size:18px;font-weight:800}}
.hd-line2{{font-size:16px;font-weight:700;color:var(--xg-text-secondary)}}
.hd-sep{{color:var(--xg-text-muted);flex-shrink:0}}
.hd-stadium{{display:inline-flex;align-items:center;gap:6px;color:var(--xg-text);min-width:0;overflow:hidden;text-overflow:ellipsis}}
.pill-bcast{{display:inline-flex;align-items:center;gap:6px;padding:2px 11px;border-radius:999px;flex-shrink:0;
  background:rgba(16,185,129,0.18);border:1px solid rgba(52,211,153,0.46);color:var(--xg-pos);font-size:15px;font-weight:800}}
.xg-hdr-left{{display:flex;align-items:center;gap:12px;flex-shrink:0}}
#bl{{display:flex;align-items:center;gap:10px;flex-shrink:0}}
.bl-img,.xg-brand-logo{{height:{BRAND_LOGO_HEIGHT_PX}px;width:auto;display:block;object-fit:contain;filter:drop-shadow(0 4px 12px rgba(0,0,0,0.35))}}
.bl-word{{font-size:32px;font-weight:800;line-height:1;letter-spacing:-0.02em}}
{subbrand_css()}

/* ─── Unified Inner Module Cards (.xm / .xe — Decision 8) ─── */
.xm,.xe{{position:relative;border-radius:{MODULE_RADIUS_PX}px;
  background:linear-gradient(165deg,var(--xg-surface),var(--xg-surface-deep));
  border:{MODULE_BORDER};padding:{MODULE_PADDING};
  display:flex;flex-direction:column;min-height:0;min-width:0;overflow:hidden;
  box-shadow:0 14px 34px -10px rgba(0,0,0,0.58),inset 0 1px 0 rgba(255,255,255,0.08)}}
.mod-full{{grid-column:1 / -1}}
.mod-half{{grid-column:span 1;padding:12px 16px 14px;border-radius:{MODULE_RADIUS_PX}px}}
.mh{{display:flex;align-items:center;justify-content:space-between;gap:10px;padding-bottom:8px;margin-bottom:8px;
  border-bottom:1px solid var(--xg-border);flex-shrink:0}}
.mh-left{{display:flex;align-items:center;gap:10px;min-width:0}}
.mh-bar{{width:{MODULE_BAR_W_PX}px;height:{MODULE_BAR_H_PX}px;border-radius:99px;flex-shrink:0}}
.mh-title{{font-size:{MODULE_TITLE_SIZE_PX}px;font-weight:900;color:var(--xg-text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.mh-half .mh-title{{font-size:19px}}.mh-half .mh-bar{{width:6px;height:20px}}
.mh-right{{flex-shrink:0}}
.mod-tag{{font-family:var(--xg-font-mono);font-size:{MODULE_TAG_SIZE_PX}px;font-weight:800;color:var(--xg-text-secondary);
  background:rgba(255,255,255,0.05);border:1px solid var(--xg-border);padding:2px 8px;border-radius:7px}}
.mh-half .mod-tag{{font-size:12px;padding:2px 7px}}

/* ─── Unified Footer (Decision 6) ─── */
#cf,.xg-footer{{position:relative;z-index:10;padding:{FOOTER_PADDING};flex-shrink:0}}
/* کپسول قطعه‌قطعهٔ واحد XGPedia (هم‌سبک میدان نبرد h2h_players در کل ۲۶ کارت و فایل‌های HTML گالری) */
.xg-seg-bar,.tt-st-bars>div>div,.in-bar-r>div,.in-bar-l>div,.ou-fill,.m-bars>div>div{{position:relative;overflow:hidden}}
.xg-seg-bar::after,.tt-st-bars>div>div::after,.in-bar-r>div::after,.in-bar-l>div::after,.ou-fill::after,.m-bars>div>div::after{{content:"";position:absolute;inset:0;pointer-events:none;background:repeating-linear-gradient(90deg,transparent 0 11px,rgba(7,13,29,.60) 11px 14px)}}
.cf-line{{height:1px;border:none;background:linear-gradient(90deg,rgba(230,46,69,0.55),rgba(248,250,252,0.14) 50%,rgba(230,46,69,0.55));margin-bottom:8px}}
.cf-row{{display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:nowrap!important;white-space:nowrap!important;min-width:0!important}}
.cf-left{{display:flex;align-items:center;gap:8px;min-width:0!important;flex-wrap:nowrap!important;white-space:nowrap!important}}
.cf-dot{{width:8px;height:8px;border-radius:99px;background:var(--xg-brand);flex-shrink:0}}
.cf-tag{{font-family:var(--xg-font-mono);font-size:{FOOTER_FONT_SIZE_PX};font-weight:800;letter-spacing:0.10em;text-transform:uppercase;
  color:var(--xg-text-secondary);white-space:nowrap!important;overflow:hidden!important;text-overflow:ellipsis!important;min-width:0!important}}
.cf-right{{display:flex;align-items:center;gap:8px;flex-shrink:0;flex-wrap:nowrap!important;white-space:nowrap!important;
  font-family:var(--xg-font-mono);font-size:{FOOTER_FONT_SIZE_PX}}}
.cf-handle{{font-weight:800;color:var(--xg-text)}}
.cf-sep{{color:var(--xg-text-muted)}}
.cf-src{{font-weight:600;color:var(--xg-text-secondary);max-width:260px;overflow:hidden;text-overflow:ellipsis}}

/* ─── Unified Sample Badge (Decision 10) ─── */
.xg-sample-pill{{position:absolute;left:50%;transform:translateX(-50%);z-index:9999;
  display:inline-flex;align-items:center;gap:6px;padding:4px 15px;border-radius:999px;
  font-family:var(--xg-font-fa);font-size:14px;font-weight:900;
  background:rgba(15,23,42,0.92);border:1.5px solid rgba(245,196,81,0.85);color:#FDE68A;
  box-shadow:0 8px 24px rgba(0,0,0,0.45);letter-spacing:0.03em;pointer-events:none;white-space:nowrap}}
"""


def render_shell_document(
    *,
    title: str,
    fmt: str,
    header_html: str,
    body_html: str,
    footer_html: str,
    extra_css: str = "",
    ambient_css: str = "",
    show_pitch: bool = True,
    accent: str = PALETTE["brand"],
    is_sample: bool = False,
    card_id: str = "",
    bg_overlay_html: str = "",
    canvas_class: str = "",
) -> str:
    """تولید سند HTML کامل و ۱۰۰٪ آفلاین کارت روی پوستهٔ واحد دیزاین‌سیستم."""
    if card_id:
        try:
            from src.xgpedia.core.capability_telemetry import record_card_render_modules as _rec_mods
            _rec_mods(card_id, body_html, is_sample=is_sample)
        except Exception:
            pass
    w, h = FORMATS.get(fmt, FORMATS["4:5"])
    font_css = get_cached_font_css()
    base_css = build_unified_base_css(w, h, fmt)
    canvas_svg = build_canvas_svg(w, h, show_pitch=show_pitch, accent=accent)
    ambient_div = f'<div class="bg-layer" style="background:{ambient_css};"></div>' if ambient_css else ""
    sample_div = build_sample_pill_html(fmt) if is_sample else ""
    extra_style = f'<style id="xgpedia-card-css">{extra_css}</style>' if extra_css else ""
    cls_attr = f' class="{esc(canvas_class)}"' if canvas_class else ""

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" {DESIGN_SYSTEM_ATTR} data-xg-card="{esc(card_id)}" data-xg-fmt="{esc(fmt)}">
<head>
<meta charset="UTF-8">
<title>{esc(title)}</title>
<style id="xgpedia-fonts">{font_css}</style>
<style id="xgpedia-unified">{base_css}</style>
{extra_style}
</head>
<body>
<div id="ea" dir="rtl"{cls_attr}>
  {ambient_div}
  {bg_overlay_html}
  {canvas_svg}
  <div class="scanlines"></div>
  {sample_div}
  {header_html}
  {body_html}
  {footer_html}
</div>
</body>
</html>"""


def shell_stage_sides_px(fmt: str) -> int:
    """بازگرداندن پدینگ افقی استاندارد محتوا (38px) برای هم‌ترازی کامل با هدر و فوتر."""
    return get_stage_padding(fmt).sides


def format_dimensions(fmt: str) -> tuple[int, int]:
    """ابعاد `(width, height)` فرمت درخواستی."""
    return FORMATS.get(fmt, FORMATS["4:5"])


def normalize_shell_meta(meta: dict[str, Any] | None) -> dict[str, str]:
    """نرمال‌سازی امن متادیتای اختیاری کارت."""
    src = meta or {}
    return {k: str(v).strip() for k, v in src.items() if v is not None}
