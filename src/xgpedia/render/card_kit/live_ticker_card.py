"""کارت ماژولار «تیکر زندهٔ دقیقه‌به‌دقیقه + کارت بین دو نیمه» (`live_ticker` — فاز ۱، v0.82.0).

ویژگی‌های ۱۰۰٪ آفلاین روی سیستم طراحی XGPedia:
- پشتیبانی کامل ۳ نسبت تصویر `4:5` (`1080×1350`)، `9:16` (`1080×1920`) و `16:9` (`1920×1080`)
- ۴ ماژول مستقل (`scoreboard`، `timeline`، `ht_stats`، `verdict`) و ۵ اسلاید آماده (از جمله اسلاید ویژهٔ بین دو نیمه `HT`)
- دکوراتور `@with_sample_badge` برای نشان «نمونه استودیو • SAMPLE» روی پریست‌ها و رعایت اکید `null ≠ 0`
"""
from __future__ import annotations

from typing import Any

from src.xgpedia.render.card_kit.helpers import esc, f1, f2, fa, is_sample_preset, with_sample_badge

LIVE_TICKER_DEFAULT_SLIDE = "slide1"
LIVE_TICKER_DEFAULT_HEADER = "full"

LIVE_TICKER_FORMATS: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
}

LIVE_TICKER_SLIDES: list[tuple[str, str, list[str]]] = [
    ("slide1", "اسلاید ۱: کارت خلاصهٔ بین دو نیمه / زنده + تایم‌لاین + آمار (پیشنهادی)", ["scoreboard", "timeline", "ht_stats"]),
    ("slide2", "اسلاید ۲: تیکر کامل دقیقه‌به‌دقیقه + جمع‌بندی", ["scoreboard", "timeline", "verdict"]),
    ("slide3", "اسلاید ۳: نبرد آماری بین دو نیمه + جمع‌بندی", ["scoreboard", "ht_stats", "verdict"]),
    ("slide4", "اسلاید ۴: تایم‌لاین خالص رویدادهای حساس", ["scoreboard", "timeline"]),
    ("slide5", "اسلاید ۵: کارت فوری نتیجه و تحلیل کوتاه", ["scoreboard", "verdict"]),
]

_EV_STYLE = {
    "goal": ("#10B981", "⚽", "گل"),
    "red_card": ("#E62E45", "🟥", "کارت قرمز"),
    "yellow_card": ("#F59E0B", "🟨", "کارت زرد"),
    "substitution": ("#38BDF8", "🔄", "تعویض"),
    "big_chance": ("#A78BFA", "🎯", "موقعیت خطرناک"),
}


def get_live_ticker_modules(item: dict[str, Any], slide: str = LIVE_TICKER_DEFAULT_SLIDE) -> tuple[list[dict[str, Any]], list[str]]:
    sl = next((s for s in LIVE_TICKER_SLIDES if s[0] == slide), LIVE_TICKER_SLIDES[0])
    defaults = set(sl[2])
    catalog = [
        ("scoreboard", "اسکوربورد زنده / بین دو نیمه", bool(item.get("home") and item.get("away")), False),
        ("timeline", "تایم‌لاین دقیقه‌به‌دقیقهٔ رویدادها", bool(item.get("events")), False),
        ("ht_stats", "آمار کلیدی مسابقه تا این لحظه", bool(item.get("stats")), False),
        ("verdict", "جمع‌بندی فوری تحریریه", bool(item.get("editorial_verdict")), False),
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


def _crest_html(team: dict[str, Any], size: int = 64) -> str:
    code = str(team.get("code") or "").upper()
    col = str(team.get("color") or "#E62E45")
    try:
        from src.xgpedia.providers.pl_badges_free import club_logo_data_uri
        uri = club_logo_data_uri(str(team.get("name_en") or team.get("name") or ""), code)
    except Exception:
        uri = None
    if uri:
        return f'<img src="{uri}" width="{size}" height="{size}" style="width:{size}px;height:{size}px;object-fit:contain;flex-shrink:0" alt="{esc(code)}">'
    lbl = esc(code[:3] or "FC")
    return (
        f'<span style="width:{size}px;height:{size}px;border-radius:16px;background:{col}33;'
        f'border:2px solid {col};color:#fff;font-family:\'JetBrains Mono\',monospace;'
        f'font-size:{max(14, size // 3)}px;font-weight:900;display:inline-flex;'
        f'align-items:center;justify-content:center;flex-shrink:0">{lbl}</span>'
    )


def _render_scoreboard_module(item: dict[str, Any]) -> str:
    h = item.get("home") or {}
    a = item.get("away") or {}
    hs = fa(int(h["score"])) if h.get("score") is not None else "—"
    as_ = fa(int(a["score"])) if a.get("score") is not None else "—"
    phase = str(item.get("phase") or "LIVE").upper()
    clock = str(item.get("clock") or "زنده")
    p_col = "#F59E0B" if phase == "HT" else ("#10B981" if phase == "FT" else "#E62E45")
    p_tag = "HALF-TIME SUMMARY" if phase == "HT" else ("FULL-TIME TICKER" if phase == "FT" else "LIVE MATCH TICKER")
    h_sc = f'<div class="lt-scorers">⚽ {esc(fa(h.get("scorers") or ""))}</div>' if h.get("scorers") else ""
    a_sc = f'<div class="lt-scorers">⚽ {esc(fa(a.get("scorers") or ""))}</div>' if a.get("scorers") else ""

    return (
        '<div class="lt-card lt-hero">'
        f'<div class="lt-phase-row"><span class="lt-phase-pill" style="border-color:{p_col};color:{p_col};background:{p_col}24">● {esc(fa(clock))}</span>'
        f'<span class="fm" dir="ltr" style="font-size:13px;font-weight:800;color:#94A3B8;letter-spacing:.08em">{p_tag}</span></div>'
        '<div class="lt-sb-grid">'
        f'<div class="lt-team">{_crest_html(h, 78)}<div class="lt-tname">{esc(h.get("name", ""))}</div>{h_sc}</div>'
        f'<div class="lt-score-box" dir="ltr"><span class="fm lt-score">{hs}</span><span class="lt-sep">-</span><span class="fm lt-score">{as_}</span></div>'
        f'<div class="lt-team">{_crest_html(a, 78)}<div class="lt-tname">{esc(a.get("name", ""))}</div>{a_sc}</div>'
        '</div></div>'
    )


def _render_timeline_module(item: dict[str, Any], max_events: int = 6) -> str:
    events = (item.get("events") or [])[-max_events:]
    if not events:
        return ""
    h_nm = str((item.get("home") or {}).get("name") or "")
    a_nm = str((item.get("away") or {}).get("name") or "")
    rows = []
    for ev in events:
        col, emo, lbl = _EV_STYLE.get(str(ev.get("type") or ""), ("#94A3B8", "•", "رویداد"))
        side = str(ev.get("side") or "neutral")
        side_txt = h_nm if side == "home" else (a_nm if side == "away" else "")
        rows.append(
            f'<div class="lt-ev" style="border-right:4px solid {col}">'
            f'<span class="fm lt-min" dir="ltr" style="color:{col}">{esc(fa(ev.get("minute") or "—"))}</span>'
            f'<span style="font-size:20px;line-height:1">{emo}</span>'
            f'<div style="min-width:0;flex:1"><div class="fbw"><span style="font-size:17px;font-weight:900;color:#fff">{esc(ev.get("player", ""))}</span>'
            f'<span style="font-size:12.5px;font-weight:800;color:{col}">{esc(lbl)}{f" · {esc(side_txt)}" if side_txt else ""}</span></div>'
            f'<div style="font-size:14px;font-weight:600;color:#CBD5E1;white-space:nowrap;overflow:hidden;text-overflow:ellipsis">{esc(ev.get("detail", ""))}</div></div></div>'
        )
    return (
        '<div class="lt-card">'
        '<div class="lt-mh"><span class="lt-bar"></span><span class="lt-mt">تایم‌لاین دقیقه‌به‌دقیقهٔ رویدادهای کلیدی</span>'
        '<span class="fm lt-tag" dir="ltr">KEY PLAYS</span></div>'
        f'<div class="fcol lt-g8">{"".join(rows)}</div></div>'
    )


def _render_stats_module(item: dict[str, Any]) -> str:
    st = item.get("stats") or {}
    if not st:
        return ""
    hc = str((item.get("home") or {}).get("color") or "#E62E45")
    ac = str((item.get("away") or {}).get("color") or "#38BDF8")
    specs = [
        ("xg", "امید گل (xG)", True),
        ("possession", "مالکیت توپ (٪)", False),
        ("shots", "کل شوت‌ها", False),
        ("sot", "شوت در چارچوب", False),
        ("corners", "کرنرها", False),
    ]
    rows = []
    for key, label, is_float in specs:
        pair = st.get(key)
        if not (isinstance(pair, (list, tuple)) and len(pair) == 2 and pair[0] is not None and pair[1] is not None):
            continue
        hv, av = float(pair[0]), float(pair[1])
        tot = hv + av
        hp = round((hv / tot) * 100.0, 1) if tot > 0 else 50.0
        ap = round(100.0 - hp, 1)
        ht = fa(f2(hv)) if is_float else fa(int(round(hv)))
        at = fa(f2(av)) if is_float else fa(int(round(av)))
        rows.append(
            '<div class="lt-srow">'
            f'<div class="fbw" style="margin-bottom:5px"><span class="fm" style="font-size:17px;font-weight:900;color:#fff">{ht}</span>'
            f'<span style="font-size:15px;font-weight:800;color:#CBD5E1">{esc(label)}</span>'
            f'<span class="fm" style="font-size:17px;font-weight:900;color:#fff">{at}</span></div>'
            f'<div class="lt-vbars"><div class="lt-vtrack hs"><div class="lt-vfill" style="width:{f1(hp)}%;background:{hc}"><div class="lt-vseg"></div></div></div><div class="lt-vtrack as"><div class="lt-vfill" style="width:{f1(ap)}%;background:{ac}"><div class="lt-vseg"></div></div></div></div>'
            '</div>'
        )
    if not rows:
        return ""
    return (
        '<div class="lt-card">'
        '<div class="lt-mh"><span class="lt-bar" style="background:#38BDF8"></span><span class="lt-mt">مقایسهٔ آماری مسابقه تا این لحظه</span>'
        '<span class="fm lt-tag" dir="ltr">LIVE STATS</span></div>'
        f'<div class="fcol lt-g10">{"".join(rows)}</div></div>'
    )


def _render_verdict_module(item: dict[str, Any]) -> str:
    txt = str(item.get("editorial_verdict") or "").strip()
    if not txt:
        return ""
    return (
        '<div class="lt-card" style="border-right:5px solid #E62E45;background:linear-gradient(155deg,#181936f2,#0a1226f8)">'
        '<div class="lt-mh" style="margin-bottom:8px"><span class="lt-bar"></span><span class="lt-mt">جمع‌بندی فوری XGPedia</span>'
        '<span class="fm lt-tag" dir="ltr">MATCH PULSE</span></div>'
        f'<p style="font-size:18px;font-weight:700;color:#E2E8F0;line-height:1.58">{esc(txt)}</p></div>'
    )


@with_sample_badge
def render_live_ticker_html(
    item: dict[str, Any],
    *,
    slide: str = LIVE_TICKER_DEFAULT_SLIDE,
    header_mode: str = LIVE_TICKER_DEFAULT_HEADER,
    fmt: str = "4:5",
    theme: str = "classic",
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
    modules: list[dict[str, Any]] | None = None,
) -> str:
    """تولید HTML کامل و ۱۰۰٪ آفلاین کارت «تیکر زنده + بین دو نیمه» روی پوستهٔ واحد."""
    from src.xgpedia.render.card_kit.unified_shell import (
        build_unified_footer,
        build_unified_header,
        render_shell_document,
        shell_stage_sides_px,
    )

    is_story = fmt == "9:16"
    is_wide = fmt == "16:9"

    if custom_modules is None and modules is not None:
        custom_modules = modules
    if custom_modules is not None:
        mods = [dict(m) for m in custom_modules if m.get("enabled")]
    else:
        all_mods, _ = get_live_ticker_modules(item, slide)
        if enabled_modules is not None:
            eset = set(enabled_modules)
            mods = [m for m in all_mods if m["id"] in eset]
        else:
            mods = [m for m in all_mods if m["enabled"]]

    max_ev = 7 if is_story else (4 if is_wide else 5)
    blocks: list[str] = []
    for m in mods:
        mid = m["id"]
        if mid == "scoreboard":
            blocks.append(_render_scoreboard_module(item))
        elif mid == "timeline":
            t_html = _render_timeline_module(item, max_events=max_ev)
            if t_html:
                blocks.append(t_html)
        elif mid == "ht_stats":
            s_html = _render_stats_module(item)
            if s_html:
                blocks.append(s_html)
        elif mid == "verdict":
            v_html = _render_verdict_module(item)
            if v_html:
                blocks.append(v_html)

    src_lbl = (
        "نمونه استودیو • XGPedia Sample"
        if is_sample_preset(item)
        else str(item.get("source") or "worldcup26.ir / ESPN Live")
    )
    sides = shell_stage_sides_px(fmt)
    header_html = build_unified_header(
        league_title=str(item.get("competition_fa") or "فوتبال اروپا"),
        round_text="تیکر زنده و بین دو نیمه",
        league_icon="clock",
    )
    footer_html = build_unified_footer(
        micro_tag=f"{str(item.get('competition_en') or 'LIVE MATCH').upper()} • LIVE TICKER",
        source=src_lbl,
    )
    body_html = f'<main class="lt-stage">{"".join(blocks)}</main>'
    extra_css = f"""
.fi{{display:flex;align-items:center}}.fbw{{display:flex;align-items:center;justify-content:space-between}}.fcol{{display:flex;flex-direction:column}}
.lt-g8{{gap:8px}}.lt-g10{{gap:10px}}
.lt-stage{{position:relative;z-index:10;flex:1;padding:8px {sides}px;display:flex;flex-direction:column;gap:12px;overflow:hidden;min-height:0}}
.lt-card{{background:linear-gradient(165deg,var(--xg-surface),var(--xg-surface-deep));border:1px solid var(--xg-border);border-radius:var(--xg-card-radius);padding:15px 20px;box-shadow:0 16px 36px -10px rgba(0,0,0,.55)}}
.lt-hero{{background:linear-gradient(135deg,#142347f5,#0a1228fa 60%,#1c1127f2)}}
.lt-phase-row{{display:flex;align-items:center;justify-content:space-between;margin-bottom:10px}}
.lt-phase-pill{{padding:4px 14px;border-radius:999px;font-size:16px;font-weight:900;border:1.5px solid}}
.lt-sb-grid{{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:18px}}
.lt-team{{display:flex;flex-direction:column;align-items:center;gap:6px;text-align:center}}
.lt-tname{{font-size:24px;font-weight:900;color:#fff}}
.lt-scorers{{font-size:13.5px;font-weight:700;color:var(--xg-text-muted)}}
.lt-score-box{{display:flex;align-items:center;gap:14px;padding:12px 30px;border-radius:20px;background:linear-gradient(180deg,rgba(15,28,58,.95),rgba(7,14,32,.95));border:1.5px solid rgba(230,46,69,.42);box-shadow:0 12px 30px rgba(0,0,0,.48)}}
.lt-score{{font-size:52px;font-weight:900;color:#fff;line-height:1}}
.lt-sep{{font-size:38px;font-weight:900;color:var(--xg-brand);line-height:1}}
.lt-mh{{display:flex;align-items:center;gap:10px;padding-bottom:8px;margin-bottom:10px;border-bottom:1px solid var(--xg-border)}}
.lt-bar{{width:7px;height:22px;border-radius:99px;background:var(--xg-brand);display:inline-block}}
.lt-mt{{font-size:21px;font-weight:900;color:#fff;flex:1}}
.lt-tag{{font-size:13px;font-weight:800;color:var(--xg-text-muted);letter-spacing:.08em}}
.lt-ev{{display:flex;align-items:center;gap:12px;padding:8px 12px;border-radius:12px;background:rgba(15,28,56,.82);border:1px solid rgba(255,255,255,.07)}}
.lt-min{{width:52px;text-align:center;font-size:17px;font-weight:900;flex-shrink:0}}
.lt-srow{{display:flex;flex-direction:column}}
.lt-vbars{{display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-top:4px}}.lt-vtrack{{height:12px;border-radius:999px;background:rgba(255,255,255,.08);overflow:hidden;display:flex}}.lt-vtrack.hs{{justify-content:flex-end}}.lt-vtrack.as{{justify-content:flex-start}}.lt-vfill{{position:relative;height:100%;border-radius:999px;overflow:hidden}}.lt-vseg{{position:absolute;inset:0;background:repeating-linear-gradient(90deg,transparent 0 11px,rgba(7,13,29,.60) 11px 14px)}}
"""
    return render_shell_document(
        title="XGPedia • Live Ticker",
        fmt=fmt,
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=extra_css,
        show_pitch=True,
        is_sample=is_sample_preset(item),
        card_id="live_ticker",
    )
