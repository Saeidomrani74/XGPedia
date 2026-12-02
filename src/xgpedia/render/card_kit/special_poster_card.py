"""موتور رندر پوسترهای ویژهٔ اختصاصی XGPedia (`special_poster_card.py` — تکمیل فاز ۲، `v0.87.0`).

۵ قالب خودکار و ۱۰۰٪ منطبق با دیزاین‌سیستم یکپارچه (`unified_shell.py` + ۱۲ تصمیم قفل‌شده):
  1. `derby`    — پوستر دربی و نبرد کلاسیک (دو تیم + هاله دوگانه + آمار تقابل)
  2. `final`    — پوستر فینال و شب جام (طلایی `#F5C451` + تروفی مرکزی + دو ستاره)
  3. `matchday` — پوستر روز مسابقه (تایپوگرافی پس‌زمینه + ستاره محور + پیش‌نمایش تاکتیکی)
  4. `big_win`  — پوستر نتیجه سنگین و پرگل (اسکوربورد غول‌پیکر + گلزنان + برتری xG)
  5. `record`   — پوستر رکورد و نقطه عطف تاریخی (عدد طلایی رکورد + مقایسه با رکورددار قبلی)

پشتیبانی کامل از ۳ فرمت (`4:5`, `9:16`, `16:9`)، ماژول‌های قابل خاموش/روشن کردن (`.xm`)،
عکس آفلاین بازیکنان (`player_photo_data_uri`)، لوگوی آفلاین باشگاه‌ها و زیربرندها (`brand_mono`, `light`, `iran`).
"""
from __future__ import annotations

from src.xgpedia.config import current_season_label

import json
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.providers.player_photos_offline import player_photo_data_uri
from src.xgpedia.render.card_kit.brand_logos import get_subbrand_spec
from src.xgpedia.render.card_kit.design_tokens import FORMATS, PALETTE, ltr_num
from src.xgpedia.render.card_kit.helpers import (
    esc,
    fa,
    is_sample_preset,
    module_header,
    resolve_visible_team_colors,
    team_crest_svg_or_img,
    with_sample_badge,
)
from src.xgpedia.render.card_kit.icons import icon_svg
from src.xgpedia.render.card_kit.unified_shell import (
    build_unified_footer,
    build_unified_header,
    render_shell_document,
    shell_stage_sides_px,
)

SPECIAL_POSTER_FORMATS = FORMATS
PRESETS_PATH = ROOT / "config" / "special_poster_presets.json"
VALID_POSTER_MODES = ("derby", "final", "matchday", "big_win", "record")

_MODE_META: dict[str, dict[str, str]] = {
    "derby": {"badge": "DERBY CLASH", "icon": "whistle", "accent": "#E62E45"},
    "final": {"badge": "CHAMPIONSHIP FINAL", "icon": "trophy", "accent": "#F5C451"},
    "matchday": {"badge": "MATCHDAY", "icon": "stadium", "accent": "#38BDF8"},
    "big_win": {"badge": "FULL-TIME STORM", "icon": "ball", "accent": "#34D399"},
    "record": {"badge": "HISTORIC RECORD", "icon": "ev_crown", "accent": "#F5C451"},
}


def load_special_poster_presets() -> list[dict[str, Any]]:
    """بارگذاری ۵ پریست استاندارد پوسترهای ویژه از `config/special_poster_presets.json`."""
    if not PRESETS_PATH.exists():
        return []
    try:
        raw = json.loads(PRESETS_PATH.read_text(encoding="utf-8"))
        return list(raw.get("presets") or [])
    except Exception:
        return []


def _player_portrait_html(name_en: str, name_fa: str, accent: str, size: int = 136) -> str:
    uri = player_photo_data_uri(name_en) if name_en else None
    if uri:
        return (
            f'<div class="sp-avatar" style="width:{size}px;height:{size}px;border-color:{esc(accent)}88">'
            f'<img src="{uri}" alt="{esc(name_fa or name_en)}" />'
            f"</div>"
        )
    initials = "".join(w[0].upper() for w in str(name_en or "XG").split()[:2]) or "XG"
    return (
        f'<div class="sp-avatar sp-avatar-fallback fd" '
        f'style="width:{size}px;height:{size}px;border-color:{esc(accent)}88;color:{esc(accent)}">'
        f"{esc(initials)}"
        f"</div>"
    )


def _form_pills_html(form_str: str) -> str:
    tokens = [t.strip().upper() for t in str(form_str or "").split() if t.strip()]
    if not tokens:
        return ""
    color_map = {"W": "#34D399", "D": "#F5C451", "L": "#FB7185"}
    pills = []
    for t in tokens[:5]:
        c = color_map.get(t, "#94A3B8")
        pills.append(
            f'<span class="sp-fpill fm" style="color:{c};border-color:{c}66;background:{c}1a">{esc(t)}</span>'
        )
    return f'<div class="sp-form-row" dir="ltr">{"".join(pills)}</div>'


def _hero_stage_html(data: dict[str, Any], mode: str, hc: str, ac: str, accent: str, fmt: str) -> str:
    home = data.get("home") or {}
    away = data.get("away") or {}
    title_fa = str(data.get("title_fa") or "پوستر ویژه XGPedia")
    subtitle_en = str(data.get("subtitle_en") or _MODE_META[mode]["badge"])
    tagline = str(data.get("tagline") or "")
    is_wide = fmt == "16:9"
    crest_sz = 112 if is_wide else 132

    if mode == "record":
        num_txt = str(data.get("milestone_number") or "100+")
        unit_txt = str(data.get("milestone_unit") or "نقطه عطف تاریخی")
        h_crest = team_crest_svg_or_img(home, "home", 84)
        avatar = _player_portrait_html(
            str(home.get("star_player") or ""),
            str(home.get("star_fa") or ""),
            accent,
            size=156 if not is_wide else 128,
        )
        return (
            f'<section class="xm sp-hero sp-hero-record" data-mod="hero" style="border-color:{esc(accent)}55">'
            f'<div class="sp-watermark fd" dir="ltr">{esc(subtitle_en)}</div>'
            f'<div class="sp-rec-grid">'
            f'<div class="sp-rec-visual">{avatar}<div class="sp-rec-crest">{h_crest}</div></div>'
            f'<div class="sp-rec-copy">'
            f'<div class="sp-kicker fm" dir="ltr" style="color:{esc(accent)}">{esc(subtitle_en)}</div>'
            f'<div class="sp-milestone fd" dir="ltr" style="color:{esc(accent)}">{esc(num_txt)}</div>'
            f'<div class="sp-milestone-unit">{esc(unit_txt)}</div>'
            f'<h1 class="sp-title">{esc(title_fa)}</h1>'
            f'<p class="sp-tagline">{esc(tagline)}</p>'
            f"</div></div></section>"
        )

    h_crest = team_crest_svg_or_img(home, "home", crest_sz)
    a_crest = team_crest_svg_or_img(away, "away", crest_sz) if away.get("name") else ""
    h_name = str(home.get("name_fa") or home.get("name") or "")
    a_name = str(away.get("name_fa") or away.get("name") or "")

    if mode == "big_win":
        sh = data.get("score_home")
        sa = data.get("score_away")
        score_str = f"{sh} - {sa}" if (sh is not None and sa is not None) else "FT"
        xg_h = data.get("xg_home")
        xg_a = data.get("xg_away")
        xg_pill = (
            f'<div class="sp-xg-pill fm" dir="ltr">xG {xg_h:.2f} — {xg_a:.2f}</div>'
            if (xg_h is not None and xg_a is not None)
            else ""
        )
        center_block = (
            f'<div class="sp-center-score">'
            f'<div class="sp-kicker fm" dir="ltr" style="color:{esc(accent)}">{esc(subtitle_en)}</div>'
            f'<div class="sp-big-score fd" dir="ltr">{esc(score_str)}</div>'
            f"{xg_pill}"
            f"</div>"
        )
    elif mode == "final":
        trophy = icon_svg("trophy", size=54, color=PALETTE["gold"])
        center_block = (
            f'<div class="sp-center-vs">'
            f'<div class="sp-trophy-ring">{trophy}</div>'
            f'<div class="sp-vs-badge fd" dir="ltr" style="color:{PALETTE["gold"]}">FINAL</div>'
            f"</div>"
        )
    else:
        center_block = (
            f'<div class="sp-center-vs">'
            f'<div class="sp-vs-circle fd" dir="ltr">VS</div>'
            f'<div class="sp-kickoff-chip">{esc(str(data.get("kickoff") or ""))}</div>'
            f"</div>"
        )

    return (
        f'<section class="xm sp-hero sp-hero-clash" data-mod="hero" style="border-color:{esc(accent)}44">'
        f'<div class="sp-watermark fd" dir="ltr">{esc(subtitle_en)}</div>'
        f'<div class="sp-hero-top">'
        f'<span class="sp-kicker fm" dir="ltr" style="color:{esc(accent)}">{esc(subtitle_en)}</span>'
        f'<h1 class="sp-title">{esc(title_fa)}</h1>'
        f'<p class="sp-tagline">{esc(tagline)}</p>'
        f"</div>"
        f'<div class="sp-clash-row">'
        f'<div class="sp-team-col">'
        f'<div class="sp-crest-wrap" style="box-shadow:0 0 42px {esc(hc)}38">{h_crest}</div>'
        f'<div class="sp-team-name">{esc(h_name)}</div>'
        f'{_form_pills_html(str(home.get("form") or ""))}'
        f"</div>"
        f"{center_block}"
        f'<div class="sp-team-col">'
        f'<div class="sp-crest-wrap" style="box-shadow:0 0 42px {esc(ac)}38">{a_crest}</div>'
        f'<div class="sp-team-name">{esc(a_name)}</div>'
        f'{_form_pills_html(str(away.get("form") or ""))}'
        f"</div>"
        f"</div>"
        f"</section>"
    )


def _spotlight_module_html(data: dict[str, Any], mode: str, hc: str, ac: str, accent: str) -> str:
    home = data.get("home") or {}
    away = data.get("away") or {}

    if mode == "big_win" and data.get("scorers"):
        chips = "".join(
            f'<span class="sp-scorer-chip">{icon_svg("ball", size=14, color=PALETTE["pos"])}<span>{esc(s)}</span></span>'
            for s in (data.get("scorers") or [])[:6]
        )
        star_html = ""
        if home.get("star_player") or home.get("star_fa"):
            star_html = (
                f'<div class="sp-mvp-bar">'
                f'{_player_portrait_html(str(home.get("star_player") or ""), str(home.get("star_fa") or ""), hc, size=72)}'
                f'<div class="sp-mvp-txt">'
                f'<div class="sp-mvp-name">ستاره میدان: {esc(str(home.get("star_fa") or home.get("star_player")))}</div>'
                f'<div class="sp-mvp-stat">{esc(str(home.get("star_stat") or ""))}</div>'
                f"</div></div>"
            )
        hdr = module_header("گلزنان و ستارهٔ میدان", '<span class="mod-tag">SCORERS</span>', accent=accent)
        return (
            f'<section class="xm sp-mod" data-mod="spotlight">{hdr}'
            f'<div class="sp-scorers-row">{chips}</div>'
            f"{star_html}"
            f"</section>"
        )

    cards: list[str] = []
    for side_obj, col in ((home, hc), (away, ac)):
        sp_en = str(side_obj.get("star_player") or "").strip()
        sp_fa = str(side_obj.get("star_fa") or sp_en).strip()
        if not sp_en and not sp_fa:
            continue
        stat = str(side_obj.get("star_stat") or "").strip()
        club = str(side_obj.get("name_fa") or side_obj.get("name") or "").strip()
        cards.append(
            f'<div class="sp-star-card" style="border-color:{esc(col)}44">'
            f"{_player_portrait_html(sp_en, sp_fa, col, size=82)}"
            f'<div class="sp-star-info">'
            f'<div class="sp-star-name">{esc(sp_fa)}</div>'
            f'<div class="sp-star-club" style="color:{esc(col)}">{esc(club)}</div>'
            f'<div class="sp-star-stat">{ltr_num(esc(stat)) if any(ch.isdigit() for ch in stat) else esc(stat)}</div>'
            f"</div></div>"
        )
    if not cards:
        return ""
    title = "دوئل ستاره‌های کلیدی" if len(cards) == 2 else "ستارهٔ محور پوستر"
    tag = "KEY DUEL" if len(cards) == 2 else "SPOTLIGHT"
    hdr = module_header(title, f'<span class="mod-tag">{tag}</span>', accent=accent)
    return (
        f'<section class="xm sp-mod" data-mod="spotlight">{hdr}'
        f'<div class="sp-stars-grid {"sp-stars-single" if len(cards) == 1 else ""}">{"".join(cards)}</div>'
        f"</section>"
    )


def _metrics_module_html(data: dict[str, Any], accent: str) -> str:
    metrics = [m for m in (data.get("metrics") or []) if isinstance(m, dict) and m.get("label")]
    if not metrics:
        return ""
    items = "".join(
        f'<div class="sp-metric-box">'
        f'<div class="sp-metric-lbl">{esc(str(m["label"]))}</div>'
        f'<div class="sp-metric-val">{esc(fa(str(m.get("value") or "—")))}</div>'
        f"</div>"
        for m in metrics[:3]
    )
    hdr = module_header("نمای عددی و نکات کلیدی", '<span class="mod-tag">KEY FACTS</span>', accent=accent)
    return (
        f'<section class="xm sp-mod" data-mod="metrics">{hdr}'
        f'<div class="sp-metrics-grid">{items}</div>'
        f"</section>"
    )


@with_sample_badge
def render_special_poster_html(
    data: dict[str, Any],
    *,
    fmt: str = "4:5",
    mode: str | None = None,
    subbrand: str | None = None,
    brand_mono: bool | None = None,
    custom_subbrand_label: str = "",
    theme: str | None = None,
    modules: list[dict[str, Any]] | None = None,
) -> str:
    """رندر HTML کامل و ۱۰۰٪ آفلاین پوستر ویژه روی پوستهٔ یکپارچه `unified_shell.py`."""
    eff_mode = str(mode or data.get("mode") or "matchday").strip().lower()
    if eff_mode not in VALID_POSTER_MODES:
        eff_mode = "matchday"
    m_meta = _MODE_META[eff_mode]

    home = data.get("home") or {}
    away = data.get("away") or {}
    hc, ac = resolve_visible_team_colors(home, away)
    accent = m_meta["accent"]

    eff_subbrand = str(subbrand if subbrand is not None else (data.get("subbrand") or "main")).strip().lower()
    eff_mono = bool(brand_mono if brand_mono is not None else data.get("brand_mono", False))
    sb_spec = get_subbrand_spec(eff_subbrand, mono=eff_mono, custom_label=custom_subbrand_label)

    # خط دوم هدر: ورزشگاه + ساعت + پخش زنده
    line2_parts: list[str] = []
    if data.get("stadium"):
        line2_parts.append(
            f'<span class="hd-stadium">{icon_svg("stadium", size=16, color=PALETTE.get("text_sec", "#94A3B8"))}'
            f'{esc(str(data["stadium"]))}</span>'
        )
    if data.get("kickoff"):
        if line2_parts:
            line2_parts.append('<span class="hd-sep">•</span>')
        line2_parts.append(f'<span>{esc(str(data["kickoff"]))}</span>')
    if data.get("broadcast"):
        line2_parts.append(f'<span class="pill-bcast">{esc(str(data["broadcast"]))}</span>')

    header_html = build_unified_header(
        league_title=str(data.get("competition") or "پوستر ویژه XGPedia"),
        round_text=str(data.get("round") or m_meta["badge"]),
        line2_html="".join(line2_parts),
        league_icon=m_meta["icon"],
        brand_mono=eff_mono,
        subbrand=eff_subbrand,
        subbrand_label=custom_subbrand_label,
    )

    footer_html = build_unified_footer(
        micro_tag=str(data.get("micro_tag") or f"SPECIAL POSTER • {eff_mode.upper()} • {current_season_label()}"),
        source=str(data.get("source") or "XGPedia Studio"),
        handle=str(sb_spec.get("handle") or "@XGPedia"),
    )

    hero_html = _hero_stage_html(data, eff_mode, hc, ac, accent, fmt)
    spot_html = _spotlight_module_html(data, eff_mode, hc, ac, accent)
    met_html = ""  # نمای عددی به درخواست مالک حذف شد؛ فقط نکات کلیدی (spotlight) نمایش داده می‌شود

    sides = shell_stage_sides_px(fmt)
    is_wide = fmt == "16:9"
    if is_wide:
        body_html = (
            f'<main class="sp-stage sp-stage-wide" style="padding:0 {sides}px">'
            f'<div class="sp-wide-main">{hero_html}</div>'
            f'<div class="sp-wide-side">{spot_html}{met_html}</div>'
            f"</main>"
        )
    else:
        body_html = (
            f'<main class="sp-stage" style="padding:0 {sides}px">'
            f"{hero_html}{spot_html}{met_html}"
            f"</main>"
        )

    ambient = (
        f"radial-gradient(62% 48% at 18% 36%, {hc}33 0%, transparent 70%),"
        f"radial-gradient(62% 48% at 82% 36%, {ac}2e 0%, transparent 70%),"
        f"radial-gradient(50% 42% at 50% 18%, {accent}22 0%, transparent 72%)"
    )

    extra_css = """
.sp-stage{position:relative;z-index:5;flex:1;display:flex;flex-direction:column;justify-content:center;gap:16px;min-height:0}
.sp-stage-wide{flex-direction:row;align-items:stretch;gap:18px}
.sp-wide-main{flex:1.25;display:flex;flex-direction:column;min-width:0}
.sp-wide-main .sp-hero{flex:1;justify-content:center}
.sp-wide-side{flex:0.95;display:flex;flex-direction:column;justify-content:center;gap:14px;min-width:0}
.sp-hero{padding:24px 26px 22px;position:relative;overflow:hidden;gap:14px}
.sp-watermark{position:absolute;inset:0;display:flex;align-items:center;justify-content:center;
  font-size:112px;font-weight:900;letter-spacing:0.12em;color:rgba(248,250,252,0.035);pointer-events:none;user-select:none;white-space:nowrap}
.sp-hero-top{position:relative;z-index:2;text-align:center;display:flex;flex-direction:column;align-items:center;gap:6px}
.sp-kicker{font-size:14px;font-weight:800;letter-spacing:0.18em;text-transform:uppercase}
.sp-title{font-size:44px;font-weight:900;line-height:1.15;color:var(--xg-text);letter-spacing:-0.01em}
.sp-tagline{font-size:18px;font-weight:600;color:var(--xg-text-secondary);max-width:780px;line-height:1.45}
.sp-clash-row{position:relative;z-index:2;display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:18px;margin-top:8px}
.sp-team-col{display:flex;flex-direction:column;align-items:center;gap:10px;min-width:0}
.sp-crest-wrap{width:154px;height:154px;border-radius:28px;background:rgba(13,23,48,0.65);border:1px solid rgba(248,250,252,0.12);
  display:flex;align-items:center;justify-content:center;padding:12px}
.sp-team-name{font-size:26px;font-weight:900;color:var(--xg-text);text-align:center}
.sp-form-row{display:flex;gap:5px;justify-content:center}
.sp-fpill{width:24px;height:24px;border-radius:7px;border:1px solid;font-size:12px;font-weight:800;display:inline-flex;align-items:center;justify-content:center}
.sp-center-vs,.sp-center-score{display:flex;flex-direction:column;align-items:center;gap:10px}
.sp-vs-circle{width:76px;height:76px;border-radius:20px;transform:rotate(0deg);background:radial-gradient(circle,rgba(230,46,69,0.28),rgba(13,23,48,0.94));border:2px solid #E62E45;box-shadow:0 0 24px rgba(230,46,69,0.42),inset 0 0 14px rgba(230,46,69,0.22);display:flex;align-items:center;justify-content:center;font-size:28px;font-weight:900;letter-spacing:0.08em;color:#FFFFFF}
.sp-trophy-ring{width:92px;height:92px;border-radius:999px;border:2px solid rgba(245,196,81,0.55);
  background:radial-gradient(circle,rgba(245,196,81,0.22),rgba(13,23,48,0.85));display:flex;align-items:center;justify-content:center}
.sp-vs-badge{font-size:20px;font-weight:900;letter-spacing:0.16em}
.sp-kickoff-chip{font-size:16px;font-weight:800;padding:4px 14px;border-radius:999px;background:rgba(248,250,252,0.08);
  border:1px solid rgba(248,250,252,0.16);color:var(--xg-text)}
.sp-big-score{font-size:84px;font-weight:900;line-height:1;color:var(--xg-text);text-shadow:0 10px 34px rgba(0,0,0,0.55)}
.sp-xg-pill{font-size:15px;font-weight:800;padding:4px 14px;border-radius:999px;background:rgba(52,211,153,0.16);
  border:1px solid rgba(52,211,153,0.45);color:var(--xg-pos)}
.sp-rec-grid{position:relative;z-index:2;display:grid;grid-template-columns:auto 1fr;gap:26px;align-items:center}
.sp-rec-visual{position:relative;display:flex;align-items:center;justify-content:center}
.sp-rec-crest{position:absolute;bottom:-10px;left:-10px;background:rgba(13,23,48,0.92);border:1px solid rgba(245,196,81,0.5);
  border-radius:18px;padding:6px}
.sp-rec-copy{display:flex;flex-direction:column;align-items:flex-start;gap:6px;min-width:0}
.sp-milestone{font-size:96px;font-weight:900;line-height:0.95;letter-spacing:-0.02em}
.sp-milestone-unit{font-size:22px;font-weight:800;color:var(--xg-text)}
.sp-avatar{border-radius:20px;border:2px solid;overflow:hidden;background:rgba(13,23,48,0.75);flex-shrink:0;
  display:flex;align-items:center;justify-content:center}
.sp-avatar img{width:100%;height:100%;object-fit:cover;object-position:top center;display:block}
.sp-avatar-fallback{font-size:32px;font-weight:900}
.sp-mod{gap:10px}
.sp-stars-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
.sp-stars-single{grid-template-columns:1fr}
.sp-star-card{display:flex;align-items:center;gap:14px;padding:10px 14px;border-radius:14px;
  background:rgba(13,23,48,0.55);border:1px solid}
.sp-star-info{display:flex;flex-direction:column;gap:3px;min-width:0}
.sp-star-name{font-size:20px;font-weight:900;color:var(--xg-text)}
.sp-star-club{font-size:14px;font-weight:800}
.sp-star-stat{font-size:15px;font-weight:700;color:var(--xg-text-secondary)}
.sp-scorers-row{display:flex;flex-wrap:wrap;gap:8px}
.sp-scorer-chip{display:inline-flex;align-items:center;gap:6px;padding:5px 12px;border-radius:999px;
  background:rgba(52,211,153,0.12);border:1px solid rgba(52,211,153,0.35);font-size:15px;font-weight:800;color:var(--xg-text)}
.sp-mvp-bar{display:flex;align-items:center;gap:14px;padding:8px 12px;border-radius:14px;
  background:rgba(245,196,81,0.08);border:1px solid rgba(245,196,81,0.32)}
.sp-mvp-name{font-size:18px;font-weight:900;color:var(--xg-gold)}
.sp-mvp-stat{font-size:14px;font-weight:700;color:var(--xg-text-secondary)}
.sp-metrics-grid{display:grid;grid-template-columns:repeat(3,1fr);gap:12px}
.sp-metric-box{padding:10px 14px;border-radius:14px;background:rgba(13,23,48,0.52);border:1px solid var(--xg-border);
  display:flex;flex-direction:column;gap:4px}
.sp-metric-lbl{font-size:13px;font-weight:700;color:var(--xg-text-secondary)}
.sp-metric-val{font-size:17px;font-weight:900;color:var(--xg-text)}
"""

    return render_shell_document(
        title=f"XGPedia — {data.get('title_fa') or 'پوستر ویژه'}",
        fmt=fmt if fmt in FORMATS else "4:5",
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=extra_css,
        ambient_css=ambient,
        show_pitch=(eff_mode != "record"),
        accent=accent,
        is_sample=is_sample_preset(data),
        card_id="special_poster",
    )
