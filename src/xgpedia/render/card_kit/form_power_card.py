"""کارت ماژولار «رتبه‌بندی قدرت فرم در برابر جایگاه جدول» (`form_power` — فاز ۱، v0.81.0).

ویژگی‌های ۱۰۰٪ آفلاین روی سیستم طراحی XGPedia:
- کادر چهارگوشهٔ قرمز (`#E62E45`)، پالت `#0D1730`، فونت‌های آفلاین `Vazirmatn`/`JetBrains Mono`/`Space Grotesk`
- پشتیبانی کامل ۳ نسبت تصویر `4:5` (`1080×1350`)، `9:16` (`1080×1920`) و `16:9` (`1920×1080`)
- ۴ ماژول مستقل (`ranking`، `risers_fallers`، `scatter`، `verdict`) و ۵ اسلاید آماده
- دکوراتور `@with_sample_badge` برای نمایش نشان «نمونه استودیو • SAMPLE» روی پریست‌ها و رعایت اکید `null ≠ 0`
"""
from __future__ import annotations

from src.xgpedia.config import current_season_label

from typing import Any

from src.xgpedia.render.card_kit.helpers import esc, f1, f2, fa, is_sample_preset, with_sample_badge

FORM_POWER_DEFAULT_SLIDE = "slide1"
FORM_POWER_DEFAULT_HEADER = "full"

FORM_POWER_FORMATS: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
}

FORM_POWER_SLIDES: list[tuple[str, str, list[str]]] = [
    ("slide1", "اسلاید ۱: رتبه‌بندی قدرت فرم + داغ‌ترین و سردترین‌ها (پیشنهادی)", ["ranking", "risers_fallers"]),
    ("slide2", "اسلاید ۲: نقشهٔ پراکندگی فرم در برابر جدول + جمع‌بندی", ["scatter", "verdict"]),
    ("slide3", "اسلاید ۳: جدول کامل قدرت فرم (Top 10)", ["ranking", "verdict"]),
    ("slide4", "اسلاید ۴: دوئل تیم‌های صعودی در برابر تیم‌های در حال افت", ["risers_fallers", "verdict"]),
    ("slide5", "اسلاید ۵: نمای جامع (نقشه + صعود/افت)", ["scatter", "risers_fallers"]),
]


def get_form_power_modules(item: dict[str, Any], slide: str = FORM_POWER_DEFAULT_SLIDE) -> tuple[list[dict[str, Any]], list[str]]:
    teams = item.get("teams") or []
    sl = next((s for s in FORM_POWER_SLIDES if s[0] == slide), FORM_POWER_SLIDES[0])
    defaults = set(sl[2])
    catalog = [
        ("ranking", "جدول قدرت فرم ۵ بازی اخیر", len(teams) >= 2, False),
        ("risers_fallers", "داغ‌ترین و سردترین تیم‌های فرم", len(teams) >= 2, False),
        ("scatter", "نمودار رتبهٔ جدول در برابر رتبهٔ فرم", len(teams) >= 4, False),
        ("verdict", "جمع‌بندی تحریریهٔ فرم لیگ", bool(item.get("editorial_verdict")), False),
    ]
    mods: list[dict[str, Any]] = []
    missing: list[str] = []
    for mid, label, avail, can_half in catalog:
        if not avail:
            missing.append(mid)
        mods.append({
            "id": mid,
            "label": label,
            "enabled": avail and (mid in defaults),
            "available": avail,
            "span": "full",
            "can_half": can_half,
        })
    return mods, missing


def _crest_html(team: dict[str, Any], size: int = 34) -> str:
    code = str(team.get("code") or "").upper()
    col = str(team.get("color") or "#E62E45")
    try:
        from src.xgpedia.providers.pl_badges_free import club_logo_data_uri
        uri = club_logo_data_uri(str(team.get("name_en") or team.get("name") or ""), code)
    except Exception:
        uri = None
    if uri:
        return (
            f'<img src="{uri}" width="{size}" height="{size}" '
            f'style="width:{size}px;height:{size}px;object-fit:contain;flex-shrink:0" alt="{esc(code)}">'
        )
    lbl = esc(code[:3] or "FC")
    return (
        f'<span style="width:{size}px;height:{size}px;border-radius:10px;background:{col}33;'
        f'border:1.5px solid {col};color:#fff;font-family:\'JetBrains Mono\',monospace;'
        f'font-size:{max(11, size // 3)}px;font-weight:900;display:inline-flex;'
        f'align-items:center;justify-content:center;flex-shrink:0">{lbl}</span>'
    )


def _form_dots(form: list[str] | None) -> str:
    colors = {"W": ("#10B981", "ب"), "D": ("#F59E0B", "ت"), "L": ("#E62E45", "ش")}
    out = []
    for ch in (form or [])[-5:]:
        c, fa_ch = colors.get(str(ch).upper(), ("#64748B", "—"))
        out.append(
            f'<span style="width:22px;height:22px;border-radius:6px;background:{c}29;'
            f'border:1px solid {c};color:{c};font-size:12px;font-weight:900;'
            f'display:inline-flex;align-items:center;justify-content:center">{fa_ch}</span>'
        )
    return "".join(out)


def _delta_pill(delta: int) -> str:
    if delta > 0:
        return f'<span class="fm" dir="ltr" style="padding:3px 10px;border-radius:999px;background:rgba(16,185,129,.2);border:1px solid rgba(52,211,153,.55);color:#6EE7B7;font-size:15px;font-weight:900">▲ +{fa(delta)}</span>'
    if delta < 0:
        return f'<span class="fm" dir="ltr" style="padding:3px 10px;border-radius:999px;background:rgba(230,46,69,.2);border:1px solid rgba(251,113,133,.55);color:#FDA4AF;font-size:15px;font-weight:900">▼ −{fa(abs(delta))}</span>'
    return '<span class="fm" dir="ltr" style="padding:3px 10px;border-radius:999px;background:rgba(148,163,184,.16);border:1px solid rgba(148,163,184,.35);color:#CBD5E1;font-size:14px;font-weight:800">• ۰</span>'


def _render_ranking_module(teams: list[dict[str, Any]], max_rows: int = 8) -> str:
    rows = []
    for t in teams[:max_rows]:
        f_rank = int(t.get("form_rank") or 0)
        t_rank = int(t.get("table_rank") or 0)
        delta = int(t.get("rank_delta") or (t_rank - f_rank))
        f_pts = t.get("form_pts")
        s_ppg = t.get("season_ppg")
        f_ppg = t.get("form_ppg")
        s_ppg_txt = fa(f2(s_ppg)) if s_ppg is not None else "—"
        f_ppg_txt = fa(f2(f_ppg)) if f_ppg is not None else "—"
        f_pts_txt = fa(int(f_pts)) if f_pts is not None else "—"
        rows.append(
            '<div class="fp-row">'
            f'<span class="fm fp-rk">{fa(f_rank)}</span>'
            f'<div class="fi fp-g10" style="min-width:0">{_crest_html(t, 34)}'
            f'<div style="min-width:0"><div class="fp-tn">{esc(t.get("name", ""))}</div>'
            f'<div class="fp-sub">رتبهٔ جدول: {fa(t_rank)} · میانگین فصل: {s_ppg_txt}</div></div></div>'
            f'<div class="fi fp-g4" dir="ltr">{_form_dots(t.get("form"))}</div>'
            f'<div class="tc"><div class="fm" style="font-size:19px;font-weight:900;color:#fff">{f_pts_txt} <small style="font-size:12px;color:#94A3B8">/ ۱۵</small></div>'
            f'<div style="font-size:12px;color:#7DD3FC;font-weight:700">{f_ppg_txt} امتیاز/بازی</div></div>'
            f'<div class="tc">{_delta_pill(delta)}</div>'
            '</div>'
        )
    return (
        '<div class="fp-card">'
        '<div class="fp-mh"><span class="fp-bar"></span><span class="fp-mt">رتبه‌بندی قدرت فرم ۵ بازی اخیر در برابر جایگاه جدول</span>'
        '<span class="fm fp-tag" dir="ltr">FORM RANK VS TABLE</span></div>'
        '<div class="fp-th"><span>فرم</span><span>تیم و جایگاه فصل</span><span>۵ بازی اخیر</span><span class="tc">امتیاز فرم</span><span class="tc">اختلاف رتبه</span></div>'
        f'<div class="fp-rows">{"".join(rows)}</div></div>'
    )


def _render_risers_fallers_module(teams: list[dict[str, Any]]) -> str:
    risers = sorted(teams, key=lambda x: (-int(x.get("rank_delta") or 0), -(float(x.get("ppg_delta") or 0.0))))[:3]
    fallers = sorted(teams, key=lambda x: (int(x.get("rank_delta") or 0), (float(x.get("ppg_delta") or 0.0))))[:3]

    def _box(title: str, tag: str, accent: str, subset: list[dict[str, Any]]) -> str:
        items_html = []
        for t in subset:
            d = int(t.get("rank_delta") or 0)
            pd = t.get("ppg_delta")
            pd_txt = (f"+{fa(f2(pd))}" if pd > 0 else f"−{fa(f2(abs(pd)))}") if pd is not None else "—"
            items_html.append(
                '<div class="fp-mini">'
                f'<div class="fi fp-g10" style="min-width:0">{_crest_html(t, 30)}'
                f'<div style="min-width:0"><div style="font-size:17px;font-weight:900;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(t.get("name", ""))}</div>'
                f'<div style="font-size:12.5px;color:#94A3B8;font-weight:700">جدول #{fa(t.get("table_rank", ""))} ← فرم #{fa(t.get("form_rank", ""))} · تغییر PPG: {pd_txt}</div></div></div>'
                f'{_delta_pill(d)}</div>'
            )
        return (
            f'<div class="fp-rf-box" style="border-right:5px solid {accent}">'
            f'<div class="fbw" style="margin-bottom:8px"><span style="font-size:18px;font-weight:900;color:{accent}">{esc(title)}</span>'
            f'<span class="fm" dir="ltr" style="font-size:11.5px;font-weight:800;color:#94A3B8">{tag}</span></div>'
            f'<div class="fcol fp-g6">{"".join(items_html)}</div></div>'
        )

    return (
        '<div class="fp-rf-grid">'
        + _box("داغ‌ترین تیم‌های فرم (فراتر از جدول)", "OVERPERFORMING FORM", "#34D399", risers)
        + _box("سردترین تیم‌های فرم (افت نسبت به جدول)", "COLD / SLUMPING", "#FB7185", fallers)
        + "</div>"
    )


def _render_scatter_module(teams: list[dict[str, Any]]) -> str:
    n_max = max(max(int(t.get("table_rank") or 1), int(t.get("form_rank") or 1)) for t in teams)
    n_max = max(n_max, 6)
    W, H = 940, 420
    pad_l, pad_r, pad_t, pad_b = 70, 40, 36, 56
    pw, ph = W - pad_l - pad_r, H - pad_t - pad_b

    def _x(tr: int) -> float:
        return pad_l + ((tr - 1) / max(1, n_max - 1)) * pw

    def _y(fr: int) -> float:
        return pad_t + ((fr - 1) / max(1, n_max - 1)) * ph

    dots = []
    for t in teams[:16]:
        tr = int(t.get("table_rank") or 1)
        fr = int(t.get("form_rank") or 1)
        d = tr - fr
        col = "#34D399" if d >= 2 else ("#FB7185" if d <= -2 else "#38BDF8")
        cx, cy = _x(tr), _y(fr)
        code = esc(str(t.get("code") or t.get("name", ""))[:3])
        dots.append(
            f'<circle cx="{f1(cx)}" cy="{f1(cy)}" r="15" fill="{col}" fill-opacity=".24" stroke="{col}" stroke-width="2.2"/>'
            f'<text x="{f1(cx)}" y="{f1(cy + 4)}" text-anchor="middle" fill="#fff" font-family="JetBrains Mono,monospace" font-size="11" font-weight="900">{code}</text>'
        )

    return (
        '<div class="fp-card">'
        '<div class="fp-mh"><span class="fp-bar" style="background:#38BDF8"></span>'
        '<span class="fp-mt">نقشهٔ تعادل فرم و جایگاه جدول (بالای خط = داغ‌تر از رتبه)</span>'
        '<span class="fm fp-tag" dir="ltr">TABLE vs FORM MATRIX</span></div>'
        f'<svg viewBox="0 0 {W} {H}" style="width:100%;height:auto;display:block" fill="none">'
        f'<rect x="{pad_l}" y="{pad_t}" width="{pw}" height="{ph}" rx="12" fill="rgba(7,14,32,.72)" stroke="rgba(255,255,255,.12)"/>'
        f'<line x1="{pad_l}" y1="{pad_t}" x2="{pad_l + pw}" y2="{pad_t + ph}" stroke="#F5C451" stroke-opacity=".55" stroke-width="2" stroke-dasharray="7 6"/>'
        f'<text x="{pad_l + pw - 16}" y="{pad_t + 26}" text-anchor="end" fill="#6EE7B7" font-family="Vazirmatn" font-size="15" font-weight="800">▲ فرم داغ‌تر از جایگاه جدول</text>'
        f'<text x="{pad_l + 16}" y="{pad_t + ph - 14}" text-anchor="start" fill="#FDA4AF" font-family="Vazirmatn" font-size="15" font-weight="800">▼ افت فرم نسبت به جایگاه جدول</text>'
        f'<text x="{pad_l + pw / 2}" y="{H - 12}" text-anchor="middle" fill="#94A3B8" font-family="Vazirmatn" font-size="15" font-weight="700">رتبهٔ فعلی جدول (۱ تا {fa(n_max)}) →</text>'
        f'{"".join(dots)}</svg></div>'
    )


def _render_verdict_module(item: dict[str, Any]) -> str:
    txt = str(item.get("editorial_verdict") or "").strip()
    if not txt:
        return ""
    return (
        '<div class="fp-card" style="border-right:5px solid #E62E45;background:linear-gradient(155deg,#181936f2,#0a1226f8)">'
        '<div class="fp-mh" style="margin-bottom:8px"><span class="fp-bar"></span>'
        '<span class="fp-mt">جمع‌بندی تحریریهٔ XGPedia</span>'
        '<span class="fm fp-tag" dir="ltr">FORM VERDICT</span></div>'
        f'<p style="font-size:18px;font-weight:700;color:#E2E8F0;line-height:1.6">{esc(txt)}</p></div>'
    )


@with_sample_badge
def render_form_power_html(
    item: dict[str, Any],
    *,
    slide: str = FORM_POWER_DEFAULT_SLIDE,
    header_mode: str = FORM_POWER_DEFAULT_HEADER,
    fmt: str = "4:5",
    theme: str = "classic",
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    modules: list[dict[str, Any]] | None = None,
) -> str:
    """تولید HTML کامل و ۱۰۰٪ آفلاین کارت ماژولار «رتبه‌بندی قدرت فرم در برابر جدول» روی پوستهٔ واحد."""
    from src.xgpedia.render.card_kit.unified_shell import (
        build_unified_footer,
        build_unified_header,
        render_shell_document,
        shell_stage_sides_px,
    )

    is_story = fmt == "9:16"
    is_wide = fmt == "16:9"
    teams = item.get("teams") or []

    if custom_modules is None and modules is not None:
        custom_modules = modules
    if custom_modules is not None:
        mods = [dict(m) for m in custom_modules if m.get("enabled")]
    else:
        all_mods, _ = get_form_power_modules(item, slide)
        if enabled_modules is not None:
            eset = set(enabled_modules)
            mods = [m for m in all_mods if m["id"] in eset]
        else:
            mods = [m for m in all_mods if m["enabled"]]

    max_rows = 10 if (is_story or len(mods) == 1) else (6 if is_wide else 7)
    blocks: list[str] = []
    for m in mods:
        mid = m["id"]
        if mid == "ranking":
            blocks.append(_render_ranking_module(teams, max_rows=max_rows))
        elif mid == "risers_fallers":
            blocks.append(_render_risers_fallers_module(teams))
        elif mid == "scatter":
            blocks.append(_render_scatter_module(teams))
        elif mid == "verdict":
            v = _render_verdict_module(item)
            if v:
                blocks.append(v)

    src_lbl = (
        "نمونه استودیو • XGPedia Sample"
        if is_sample_preset(item)
        else str(item.get("source") or "ESPN / Understat / XGPedia")
    )
    sides = shell_stage_sides_px(fmt)
    extra_css = f"""
.fi{{display:flex;align-items:center}}.fbw{{display:flex;align-items:center;justify-content:space-between}}.fcol{{display:flex;flex-direction:column}}.tc{{text-align:center}}
.fp-g4{{gap:4px}}.fp-g6{{gap:6px}}.fp-g10{{gap:10px}}
.fp-stage{{position:relative;z-index:10;flex:1;padding:10px {sides}px;display:flex;flex-direction:column;gap:14px;overflow:hidden;min-height:0}}
.fp-card{{background:linear-gradient(165deg,var(--xg-surface),var(--xg-surface-deep));border:1px solid var(--xg-border);border-radius:var(--xg-card-radius);padding:var(--xg-card-pad);box-shadow:0 16px 36px -10px rgba(0,0,0,.55)}}
.fp-mh{{display:flex;align-items:center;gap:10px;padding-bottom:8px;margin-bottom:10px;border-bottom:1px solid var(--xg-border)}}
.fp-bar{{width:7px;height:22px;border-radius:99px;background:var(--xg-brand);display:inline-block}}
.fp-mt{{font-size:21px;font-weight:900;color:var(--xg-text);flex:1}}
.fp-tag{{font-size:13px;font-weight:800;color:var(--xg-text-muted);letter-spacing:.08em}}
.fp-th{{display:grid;grid-template-columns:46px minmax(0,1.7fr) 136px 118px 104px;align-items:center;padding:0 10px 6px;font-size:13.5px;font-weight:800;color:var(--xg-text-muted)}}
.fp-rows{{display:flex;flex-direction:column;gap:6px}}
.fp-row{{display:grid;grid-template-columns:46px minmax(0,1.7fr) 136px 118px 104px;align-items:center;padding:8px 10px;border-radius:13px;background:rgba(15,28,56,.82);border:1px solid rgba(255,255,255,.07)}}
.fp-rk{{font-size:20px;font-weight:900;color:var(--xg-info);text-align:center}}
.fp-tn{{font-size:18px;font-weight:900;color:var(--xg-text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.fp-sub{{font-size:12.5px;font-weight:700;color:var(--xg-text-muted)}}
.fp-rf-grid{{display:grid;grid-template-columns:1fr 1fr;gap:14px}}
.fp-rf-box{{background:linear-gradient(160deg,#112040ee,#091024f8);border:1px solid var(--xg-border);border-radius:20px;padding:14px 16px}}
.fp-mini{{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:8px 10px;border-radius:12px;background:rgba(7,14,32,.72);border:1px solid rgba(255,255,255,.07)}}
"""
    header_html = build_unified_header(
        league_title=str(item.get("league_fa") or "لیگ اروپا"),
        round_text="قدرت فرم در برابر جدول",
        line2_html=f'<span>{esc(fa(item.get("subtitle") or "مقایسهٔ فرم ۵ بازی اخیر با جایگاه فصل"))}</span>',
        league_icon="radar",
    )
    footer_html = build_unified_footer(
        micro_tag=f"{str(item.get('league_en') or 'LEAGUE').upper()} {item.get('season', current_season_label())} • FORM POWER INDEX",
        source=src_lbl,
    )
    body_html = f'<main class="fp-stage">{"".join(blocks)}</main>'

    return render_shell_document(
        title="XGPedia • Form Power Index",
        fmt=fmt,
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=extra_css,
        show_pitch=False,
        is_sample=is_sample_preset(item),
        card_id="form_power",
    )
