"""قالب یکپارچهٔ کارت‌های مسابقه‌ای XGPedia (`pre_match` و `post_match`) روی پوستهٔ واحد `unified_shell.py`.

در فاز ۰ دیزاین‌سیستم، تمام عناصر پوسته (کادر بیرونی، ۴ گوشهٔ قرمز، Safe Zoneها،
لوگوی ۴۶px همراستا با `D-14`، هدر ۲ خطی، فوتر با خط گرادیان قرمز، پالت `--xg-*`
و کش فونت `R37`) از `unified_shell.py` و `design_tokens.py` تأمین می‌شوند و این ماژول
صرفاً بخش Hero و ماژول‌های اختصاصی مسابقه‌ای را رندر می‌کند.
"""
from __future__ import annotations

from typing import Any

from src.xgpedia.render.card_kit.design_tokens import FORMATS, PALETTE
from src.xgpedia.render.card_kit.helpers import (
    contrast_ink,
    esc,
    f2,
    fa,
    is_sample_preset,
    resolve_visible_team_colors,
    team_crest_svg_or_img,
)
from src.xgpedia.render.card_kit.icons import icon_svg
from src.xgpedia.render.card_kit.modules import MODULE_REGISTRY, render_module_html
from src.xgpedia.render.card_kit.unified_shell import (
    build_unified_base_css,
    build_unified_footer,
    build_unified_header,
    render_shell_document,
    shell_stage_sides_px,
)


def _fix_orphan_spans(mods: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """تضمین ریاضی نبود نیم‌فضای خالی: هر ماژول نیم‌عرض بدون جفت، خودکار تمام‌عرض می‌شود."""
    enabled = []
    for m in mods:
        if not m.get("enabled"):
            continue
        spec = MODULE_REGISTRY.get(m["id"])
        if spec is None:
            continue
        span = "half" if (m.get("span") == "half" and spec.can_half) else "full"
        enabled.append({"id": m["id"], "enabled": True, "span": span})
    i = 0
    while i < len(enabled):
        if enabled[i]["span"] == "half":
            if i + 1 < len(enabled) and enabled[i + 1]["span"] == "half":
                i += 2
                continue
            enabled[i]["span"] = "full"
        i += 1
    return enabled


def _prob_capsule(m: dict[str, Any], hc: str, ac: str, compact: bool = False) -> str:
    ph, pd, pa = int(m.get("probHome") or 0), int(m.get("probDraw") or 0), int(m.get("probAway") or 0)
    mn = 12 if compact else 11
    return (
        f'<div class="pc{" pcc" if compact else ""}">'
        f'<div class="ps" style="width:{ph}%;background:{hc};color:{contrast_ink(hc)}">{fa(ph) + "٪" if ph >= mn else ""}</div>'
        f'<div class="ps" style="width:{pd}%;background:#475569;color:#fff">{fa(pd) + "٪" if pd >= mn else ""}</div>'
        f'<div class="ps" style="width:{pa}%;background:{ac};color:{contrast_ink(ac)}">{fa(pa) + "٪" if pa >= mn else ""}</div>'
        f"</div>"
    )


def _render_pre_hero(payload: dict[str, Any], fmt: str, header_mode: str) -> str:
    m = payload["match"]
    h, a = m["home"], m["away"]
    hc, ac = h["color"], a["color"]
    has_probs = bool(payload.get("hasProbs"))
    h_xg, a_xg = float(h.get("xg") or 0), float(a.get("xg") or 0)
    ph, pd, pa = int(m.get("probHome") or 0), int(m.get("probDraw") or 0), int(m.get("probAway") or 0)

    if header_mode == "compact":
        sz = 64 if fmt == "16:9" else 74
        xg_box = (
            f'<div class="hxc-xg"><span style="color:{hc}">{fa(f2(h_xg))}</span>'
            f'<span class="hxc-xgl fm">xG</span><span style="color:{ac}">{fa(f2(a_xg))}</span></div>'
            if has_probs
            else ""
        )
        cap_html = _prob_capsule(m, hc, ac, compact=True) if has_probs else ""
        return (
            f'<div class="hero-compact">'
            f'<div class="hc-grid">'
            f'<div class="hc-side">{team_crest_svg_or_img(h, "h", sz)}<div class="hc-meta"><div class="hc-name">{esc(h["name"])}</div><div class="hc-role" style="color:{hc}">میزبان</div></div></div>'
            f'<div class="hc-mid"><div class="hc-vs fd">VS</div>{xg_box}</div>'
            f'<div class="hc-side hc-away"><div class="hc-meta hc-meta-l"><div class="hc-name">{esc(a["name"])}</div><div class="hc-role" style="color:{ac}">میهمان</div></div>{team_crest_svg_or_img(a, "a", sz)}</div>'
            f"</div>{cap_html}</div>"
        )

    is_wide = fmt == "16:9"
    cs = 122 if is_wide else 134

    def form_html(arr: list[str], dr: str) -> str:
        if not arr:
            return ""
        dots = "".join(
            f'<span class="fdt f{c if c in "WDL" else "D"}{" fl" if i == len(arr) - 1 else ""}">{c if c in "WDL" else "D"}</span>'
            for i, c in enumerate(arr[-5:])
        )
        return f'<div dir="{dr}" class="form-row">{dots}</div>'

    def team_col(tm: dict[str, Any], side: str, dr: str) -> str:
        sub = f'<p class="team-sub">{esc(tm.get("sub"))}</p>' if tm.get("sub") else ""
        return (
            f'<div class="team-col">'
            f'<div class="crest-wrap">{team_crest_svg_or_img(tm, side, cs)}</div>'
            f'<div class="team-name">{esc(tm["name"])}</div>'
            f"{sub}{form_html(tm.get('form') or [], dr)}"
            f"</div>"
        )

    xh = ph * 0.03 + pd * 0.01
    xa = pa * 0.03 + pd * 0.01
    xg_hub = (
        f'<div class="hx-box">'
        f'<div class="hx-top"><span class="hx-val" style="color:{hc}">{fa(f2(h_xg))}</span>'
        f'<div class="hx-mid"><span class="hx-lbl fm">xG</span><span class="hx-tot">{fa(f2(h_xg + a_xg))}</span></div>'
        f'<span class="hx-val" style="color:{ac}">{fa(f2(a_xg))}</span></div>'
        f'<div class="hx-bot"><span class="hx-xp">{fa(f2(xh))}</span><span class="hx-xpl fm">xPts</span><span class="hx-xp">{fa(f2(xa))}</span></div>'
        f"</div>"
        if has_probs
        else ""
    )

    odds_block = ""
    if has_probs:
        def _od(p: int) -> str:
            return fa(f2(100.0 / max(1, p)))

        odds_block = (
            f'<div class="prob-wrap">{_prob_capsule(m, hc, ac, compact=False)}'
            f'<div class="odds-row">'
            f'<div class="odd-item"><span class="odd-lbl">ضریب منصفانه میزبان</span><span class="odd-val" style="color:{hc}">{_od(ph)}</span></div>'
            f'<div class="odd-item"><span class="odd-lbl">مساوی</span><span class="odd-val">{_od(pd)}</span></div>'
            f'<div class="odd-item"><span class="odd-lbl">ضریب منصفانه میهمان</span><span class="odd-val" style="color:{ac}">{_od(pa)}</span></div>'
            f"</div></div>"
        )

    return (
        f'<div class="hero-full">'
        f'<div class="hero-grid">'
        f'{team_col(h, "h", "rtl")}'
        f'<div class="vs-col">'
        f'<div class="vs-stack"><div class="vt"></div><div class="vs-gem"><div class="vs-sq"></div><span class="vs-txt fd">VS</span></div><div class="vb"></div></div>'
        f"{xg_hub}"
        f"</div>"
        f'{team_col(a, "a", "ltr")}'
        f"</div>{odds_block}</div>"
    )


def _render_post_hero(payload: dict[str, Any], fmt: str, header_mode: str) -> str:
    m = payload["match"]
    h, a = m["home"], m["away"]
    hc, ac = h["color"], a["color"]
    has_probs = bool(payload.get("hasProbs"))
    h_xg, a_xg = float(h.get("xg") or 0), float(a.get("xg") or 0)
    sh, sa_ = int(m.get("scoreHome") or 0), int(m.get("scoreAway") or 0)
    ph, pd, pa = int(m.get("probHome") or 0), int(m.get("probDraw") or 0), int(m.get("probAway") or 0)

    if header_mode == "compact":
        sz = 64 if fmt == "16:9" else 74
        cap_html = _prob_capsule(m, hc, ac, compact=True) if has_probs else ""
        xg_line = (
            f'<div class="hxc-xg"><span style="color:{hc}">{fa(f2(h_xg))}</span>'
            f'<span class="hxc-xgl fm">xG</span><span style="color:{ac}">{fa(f2(a_xg))}</span></div>'
            if has_probs
            else ""
        )
        return (
            f'<div class="hero-compact">'
            f'<div class="hc-grid">'
            f'<div class="hc-side">{team_crest_svg_or_img(h, "h", sz)}<div class="hc-meta"><div class="hc-name">{esc(h["name"])}</div><div class="hc-role" style="color:{hc}">میزبان</div></div></div>'
            f'<div class="hc-mid"><div class="pm-cscore" dir="ltr"><span>{fa(sh)}</span><span class="pm-colon">:</span><span>{fa(sa_)}</span></div>{xg_line}</div>'
            f'<div class="hc-side hc-away"><div class="hc-meta hc-meta-l"><div class="hc-name">{esc(a["name"])}</div><div class="hc-role" style="color:{ac}">میهمان</div></div>{team_crest_svg_or_img(a, "a", sz)}</div>'
            f"</div>{cap_html}</div>"
        )

    is_wide = fmt == "16:9"
    cs = 118 if is_wide else 130
    xh = ph * 0.03 + pd * 0.01
    xa = pa * 0.03 + pd * 0.01
    ball_ic = icon_svg("ball", size=15, color=PALETTE["brand"], css_class="sc-ball-ic")

    def team_col(tm: dict[str, Any], side: str) -> str:
        sub = f'<p class="team-sub">{esc(tm.get("sub"))}</p>' if tm.get("sub") else ""
        from src.xgpedia.config import format_scorers_fa

        sc_txt = format_scorers_fa((tm.get("scorersText") or "").strip())
        sc_pill = f'<div class="sc-pill">{ball_ic}<span>{esc(fa(sc_txt))}</span></div>' if sc_txt else ""
        return (
            f'<div class="team-col">'
            f'<div class="crest-wrap">{team_crest_svg_or_img(tm, side, cs)}</div>'
            f'<div class="team-name">{esc(tm["name"])}</div>'
            f"{sub}{sc_pill}</div>"
        )

    xg_hub = (
        f'<div class="hx-box">'
        f'<div class="hx-top"><span class="hx-val" style="color:{hc}">{fa(f2(h_xg))}</span>'
        f'<div class="hx-mid"><span class="hx-lbl fm">xG</span><span class="hx-tot">{fa(f2(h_xg + a_xg))}</span></div>'
        f'<span class="hx-val" style="color:{ac}">{fa(f2(a_xg))}</span></div>'
        f'<div class="hx-bot"><span class="hx-xp">{fa(f2(xh))}</span><span class="hx-xpl fm">xPts</span><span class="hx-xp">{fa(f2(xa))}</span></div>'
        f"</div>"
        if has_probs
        else ""
    )

    cap_block = ""
    if has_probs:
        dh, da = sh - h_xg, sa_ - a_xg
        df = h_xg - a_xg
        if sh == sa_:
            vt = "تساوی عادلانه آماری" if abs(df) < 0.35 else ("تساوی با برتری xG میزبان" if df > 0 else "تساوی با برتری xG میهمان")
        elif sh > sa_:
            vt = "برتری شایسته میزبان" if df >= 0.45 else ("برد کلینیکال میزبان" if df >= -0.25 else "برد خلاف جریان xG")
        else:
            vt = "برتری شایسته میهمان" if df <= -0.45 else ("برد کلینیکال میهمان" if df <= 0.25 else "برد خلاف جریان xG")

        def _ep(v: float) -> str:
            sign = "+" if v >= 0 else "−"
            return f'<span dir="ltr" class="ep-pill{" ep-pos" if v >= 0 else " ep-neg"}">{sign}{fa(f2(abs(v)))}</span>'

        cap_block = (
            f'<div class="prob-wrap">{_prob_capsule(m, hc, ac, compact=False)}'
            f'<div class="odds-row">'
            f'<div class="odd-item"><span class="odd-lbl">بهره‌وری گل</span>{_ep(dh)}</div>'
            f'<div class="verdict-pill">● {vt}</div>'
            f'<div class="odd-item"><span class="odd-lbl">بهره‌وری گل</span>{_ep(da)}</div>'
            f"</div></div>"
        )

    return (
        f'<div class="hero-full">'
        f'<div class="hero-grid">'
        f'{team_col(h, "h")}'
        f'<div class="vs-col">'
        f'<div class="pm-score-row">'
        f'<div class="pm-sc"><span class="pm-sc-num">{fa(sh)}</span><span class="pm-sc-bar" style="background:{hc}"></span></div>'
        f'<div class="pm-dots"><i></i><i class="pm-dot2"></i></div>'
        f'<div class="pm-sc"><span class="pm-sc-num">{fa(sa_)}</span><span class="pm-sc-bar" style="background:{ac}"></span></div>'
        f"</div>{xg_hub}</div>"
        f'{team_col(a, "a")}'
        f"</div>{cap_block}</div>"
    )


def _match_card_css(w: int, h: int, fmt: str) -> str:
    """استایل‌های اختصاصی بدنه، Hero و ماژول‌های کارت‌های `pre_match` و `post_match`."""
    is_wide = fmt == "16:9"
    sides = shell_stage_sides_px(fmt)
    return f"""
/* ─── Body Layout ─── */
#cmb{{position:relative;z-index:10;flex:1 1 0%;min-height:0;overflow:hidden;
  padding:8px {sides}px;{"display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:28px;align-items:stretch;" if is_wide else "display:flex;flex-direction:column;gap:14px;"}}}
#hs{{{"grid-column:span 5;display:flex;flex-direction:column;justify-content:center;border-left:1px solid var(--xg-border);padding-left:24px;min-width:0;" if is_wide else "flex-shrink:0;"}}}
#mg{{{"grid-column:span 7;" if is_wide else "flex:1 1 0%;"}min-height:0;min-width:0;display:grid;
  grid-template-columns:repeat(2,minmax(0,1fr));grid-auto-rows:minmax(0,1fr);gap:14px;overflow:hidden}}

/* ─── Hero (Full & Compact) ─── */
.hero-full{{display:flex;flex-direction:column;gap:12px}}
.hero-grid{{display:grid;grid-template-columns:4fr 3fr 4fr;align-items:start;gap:8px}}
.team-col{{display:flex;flex-direction:column;align-items:center;text-align:center;min-width:0}}
.crest-wrap{{margin-bottom:8px;display:flex;align-items:center;justify-content:center}}
.team-name{{font-size:{42 if is_wide else 50}px;font-weight:900;color:#fff;line-height:1.08;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.team-sub{{font-size:24px;font-weight:800;color:#E2E8F0;margin-top:5px;max-width:100%;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.form-row{{display:flex;align-items:center;gap:7px;margin-top:10px}}
.fdt{{width:{40 if is_wide else 46}px;height:{32 if is_wide else 36}px;border-radius:10px;display:inline-flex;align-items:center;justify-content:center;
  font-family:'Space Grotesk','JetBrains Mono',sans-serif;font-size:{18 if is_wide else 21}px;font-weight:800;border:1.5px solid transparent}}
.fdt.fl{{border-width:2.5px}}
.fW{{background:rgba(16,185,129,0.15);color:var(--xg-pos);border-color:rgba(46,211,140,0.28)}}.fW.fl{{border-color:var(--xg-pos);box-shadow:0 0 12px rgba(52,211,153,0.35)}}
.fD{{background:rgba(245,158,11,0.16);color:#F5B041;border-color:rgba(245,166,35,0.3)}}.fD.fl{{border-color:var(--xg-gold);color:var(--xg-gold)}}
.fL{{background:rgba(230,46,69,0.17);color:var(--xg-neg);border-color:rgba(244,63,94,0.3)}}.fL.fl{{border-color:var(--xg-neg)}}

.vs-col{{display:flex;flex-direction:column;align-items:center;justify-content:center;align-self:center;gap:12px}}
.vs-stack{{display:flex;flex-direction:column;align-items:center}}
.vt,.vb{{width:2px;height:30px}}.vt{{background:linear-gradient(to bottom,transparent,var(--xg-brand))}}.vb{{background:linear-gradient(to top,transparent,var(--xg-brand))}}
.vs-gem{{position:relative;display:flex;align-items:center;justify-content:center}}
.vs-sq{{width:76px;height:76px;border-radius:20px;transform:rotate(45deg);background:var(--xg-brand);border:2px solid rgba(255,255,255,0.3);box-shadow:0 0 36px rgba(230,46,69,0.55)}}
.vs-txt{{position:absolute;font-size:32px;font-weight:800;color:#fff}}

.hx-box{{width:100%;padding:12px 14px;border-radius:20px;background:rgba(9,18,38,0.92);border:1.5px solid rgba(255,255,255,0.14);
  display:flex;flex-direction:column;align-items:center;gap:8px;box-shadow:0 12px 26px rgba(0,0,0,0.45)}}
.hx-top{{display:flex;align-items:center;justify-content:center;gap:12px;width:100%}}
.hx-val{{font-size:35px;font-weight:900;line-height:1}}
.hx-mid{{display:flex;flex-direction:column;align-items:center;line-height:1}}
.hx-lbl{{font-size:16px;font-weight:800;color:var(--xg-text-secondary);margin-bottom:2px}}.hx-tot{{font-size:20px;font-weight:900;color:#6EE7B7}}
.hx-bot{{width:100%;padding-top:8px;border-top:1px solid var(--xg-border);display:flex;align-items:center;justify-content:center;gap:12px}}
.hx-xp{{font-size:22px;font-weight:900;color:#fff}}.hx-xpl{{font-size:18px;font-weight:800;color:var(--xg-text-secondary)}}

.prob-wrap{{display:flex;flex-direction:column;gap:8px}}
.pc{{width:100%;height:{48 if is_wide else 54}px;border-radius:999px;overflow:hidden;display:flex;background:rgba(15,23,42,0.92);border:2px solid rgba(255,255,255,0.18)}}
.pc.pcc{{height:38px;border-width:1.5px}}.pc.pcc .ps{{font-size:21px}}
.ps{{height:100%;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:{24 if is_wide else 28}px;white-space:nowrap}}
.odds-row{{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:0 4px}}
.odd-item{{display:flex;align-items:center;gap:8px;white-space:nowrap}}
.odd-lbl{{font-size:{18 if is_wide else 22}px;font-weight:800;color:var(--xg-text-secondary)}}
.odd-val{{font-size:{22 if is_wide else 26}px;font-weight:900;color:#fff}}

/* Compact Hero */
.hero-compact{{border-radius:var(--xg-card-radius);background:rgba(11,22,47,0.92);border:1px solid var(--xg-border);padding:14px 22px;display:flex;flex-direction:column;gap:12px}}
.hc-grid{{display:grid;grid-template-columns:4fr 3fr 4fr;align-items:center;gap:12px}}
.hc-side{{display:flex;align-items:center;gap:14px;min-width:0}}.hc-away{{justify-content:flex-end}}
.hc-meta{{min-width:0}}.hc-meta-l{{text-align:left}}
.hc-name{{font-size:34px;font-weight:900;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.hc-role{{font-size:21px;font-weight:700}}
.hc-mid{{display:flex;flex-direction:column;align-items:center;gap:6px}}
.hc-vs{{padding:4px 16px;border-radius:999px;background:var(--xg-brand);color:#fff;font-size:21px;font-weight:800}}
.hxc-xg{{display:flex;align-items:center;gap:10px;padding:4px 14px;border-radius:14px;background:#060D1E;border:1px solid rgba(255,255,255,0.14);font-size:28px;font-weight:900}}
.hxc-xgl{{font-size:18px;color:var(--xg-text-muted);font-weight:800}}

/* Post-Match Hero additions */
.pm-score-row{{display:flex;align-items:center;justify-content:center;gap:18px}}
.pm-sc{{display:flex;flex-direction:column;align-items:center}}
.pm-sc-num{{font-size:{92 if is_wide else 112}px;font-weight:900;line-height:0.86;color:#fff}}
.pm-sc-bar{{width:48px;height:7px;border-radius:99px;margin-top:8px}}
.pm-dots{{display:flex;flex-direction:column;gap:12px;padding-bottom:10px}}
.pm-dots i{{width:12px;height:12px;border-radius:99px;background:var(--xg-brand);display:block}}.pm-dots .pm-dot2{{background:rgba(255,255,255,0.4)}}
.pm-cscore{{font-size:44px;font-weight:900;color:#fff;display:flex;align-items:center;gap:10px;line-height:1}}
.pm-colon{{color:var(--xg-brand)}}
.sc-pill{{margin-top:6px;padding:4px 12px;border-radius:10px;background:rgba(15,23,42,0.88);border:1px solid var(--xg-border);font-size:16px;font-weight:800;line-height:1.35;color:#F1F5F9;max-width:100%;text-align:center;display:inline-flex;align-items:center;justify-content:center;gap:6px;overflow:hidden}}
.sc-ball-ic{{flex-shrink:0;display:inline-block}}
.sc-empty{{margin-top:6px;font-size:18px;color:var(--xg-text-secondary);font-weight:700}}
.ep-pill{{padding:3px 12px;border-radius:10px;font-size:22px;font-weight:900;border:1px solid}}
.ep-pos{{background:rgba(16,185,129,0.16);border-color:rgba(52,211,153,0.45);color:var(--xg-pos)}}
.ep-neg{{background:rgba(244,63,94,0.16);border-color:rgba(251,113,133,0.45);color:var(--xg-neg)}}
.verdict-pill{{padding:4px 14px;border-radius:999px;background:rgba(56,189,248,0.15);border:1px solid rgba(56,189,248,0.45);color:#7DD3FC;font-size:21px;font-weight:900;white-space:nowrap}}

/* ─── Match Module Header & Legends (Mobile Readability) ─── */
.mh-title{{font-size:28px;font-weight:900}}
.mh-half .mh-title{{font-size:23px}}
.mod-legend{{display:flex;align-items:center;gap:14px;font-size:20px;font-weight:800;color:#F1F5F9}}
.mod-legend-half{{gap:8px;font-size:16px}}
.leg-item{{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}}
.leg-dot{{width:11px;height:11px;border-radius:99px;display:inline-block;flex-shrink:0}}
.mod-legend-half .leg-dot{{width:9px;height:9px}}
.mod-body-svg{{flex:1 1 0%;min-height:0;width:100%;display:flex;align-items:center;justify-content:center;overflow:hidden}}
.fit-svg{{width:100%;height:100%;max-width:100%;max-height:100%;display:block}}
.avg-pills{{display:flex;align-items:center;gap:8px;font-size:22px;font-weight:900}}
.mod-half .avg-pills{{font-size:17px;gap:5px}}
.avg-pill{{padding:2px 10px;border-radius:9px;background:rgba(255,255,255,0.07)}}.avg-sep{{color:#64748B}}

/* Stats Module */
.st-list{{flex:1 1 0%;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:12px}}
.mod-half .st-list{{gap:9px}}
.st-row{{display:flex;flex-direction:column;gap:6px}}
.st-vals{{display:grid;grid-template-columns:1fr auto 1fr;align-items:center;gap:8px}}
.st-num{{font-size:32px;font-weight:900;line-height:1}}.st-h{{text-align:right}}.st-a{{text-align:left}}
.st-lbl{{font-size:23px;font-weight:800;color:#F1F5F9;text-align:center;white-space:nowrap}}
.mod-half .st-num{{font-size:25px}}.mod-half .st-lbl{{font-size:19px}}
.st-bars{{display:grid;grid-template-columns:1fr 1fr;gap:8px}}
.ct{{height:14px;background:rgba(255,255,255,0.1);overflow:hidden;display:flex;align-items:center}}
.mod-half .ct{{height:11px}}
.ct.hs{{justify-content:flex-end;border-radius:0 99px 99px 0}}.ch{{height:100%;border-radius:0 99px 99px 0}}
.ct.as{{justify-content:flex-start;border-radius:99px 0 0 99px}}.ca{{height:100%;border-radius:99px 0 0 99px}}

/* Key Duel Module */
.kd-body{{flex:1 1 0%;min-height:0;display:flex;align-items:center;justify-content:center;gap:12px}}
.kd-row{{display:grid;grid-template-columns:5fr 1fr 5fr;align-items:stretch;width:100%}}
.kd-stack{{flex-direction:column;align-items:stretch;gap:8px}}
.kd-card{{padding:14px 18px;border-radius:18px;background:rgba(255,255,255,0.05);border:1px solid var(--xg-border);
  display:flex;flex-direction:column;justify-content:space-between;gap:10px;min-width:0}}
.mod-half .kd-card{{padding:10px 12px;border-radius:14px;gap:6px}}
.kd-top{{display:flex;align-items:center;justify-content:space-between;gap:8px}}
.kd-name{{font-size:27px;font-weight:900;color:#fff;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.kd-pos{{font-size:20px;font-weight:800;padding:3px 11px;border-radius:10px;background:rgba(255,255,255,0.11);color:#F1F5F9;flex-shrink:0}}
.kd-stats{{padding-top:8px;border-top:1px solid var(--xg-border);display:flex;align-items:center;justify-content:space-between;gap:8px}}
.kd-s1{{font-size:25px;font-weight:900}}.kd-s2{{font-size:22px;font-weight:800;color:#E2E8F0}}
.mod-half .kd-name{{font-size:22px}}.mod-half .kd-pos{{font-size:16px;padding:2px 8px}}
.mod-half .kd-s1{{font-size:20px}}.mod-half .kd-s2{{font-size:18px}}
.kd-vs-wrap{{display:flex;align-items:center;justify-content:center}}
.kd-vs{{width:50px;height:50px;border-radius:14px;background:rgba(230,46,69,0.24);border:2px solid rgba(230,46,69,0.6);
  display:flex;align-items:center;justify-content:center;font-family:'Space Grotesk',sans-serif;font-size:20px;font-weight:800;color:#FF6B7F}}

/* Poisson Matrix Module */
.pm-wrap{{flex:1 1 0%;min-height:0;display:flex;flex-direction:column;gap:8px}}
.pm-tops{{display:flex;gap:8px;flex-shrink:0}}
.pm-top{{flex:1;padding:6px 12px;border-radius:12px;background:rgba(255,255,255,0.06);border:1px solid var(--xg-border);
  display:flex;align-items:center;justify-content:space-between;gap:6px}}
.pm-top-1{{background:rgba(16,185,129,0.2);border-color:rgba(52,211,153,0.5)}}
.pm-top-sc{{font-size:26px;font-weight:900;color:#fff}}.pm-top-pc{{font-size:22px;font-weight:800;color:#6EE7B7}}
.mod-half .pm-top-sc{{font-size:21px}}.mod-half .pm-top-pc{{font-size:18px}}
.pm-grid{{flex:1 1 0%;min-height:0;display:grid;grid-template-columns:repeat(6,minmax(0,1fr));grid-template-rows:repeat(6,minmax(0,1fr));gap:5px}}
.pm-hdr{{display:flex;align-items:center;justify-content:center;font-size:22px;font-weight:900}}
.pm-corner{{font-size:16px;color:#E2E8F0}}
.pm-cell{{display:flex;align-items:center;justify-content:center;border-radius:9px;border:1px solid var(--xg-border);
  font-size:21px;font-weight:900;color:#fff;white-space:nowrap}}
.mod-half .pm-hdr{{font-size:18px}}.mod-half .pm-corner{{font-size:13px}}.mod-half .pm-cell{{font-size:17px;border-radius:7px}}

/* Signals (+EV) Module */
.el{{flex:1 1 0%;min-height:0;display:flex;flex-direction:column;justify-content:center;gap:8px}}
.er{{display:grid;grid-template-columns:minmax(0,1.08fr) minmax(0,1.32fr) auto;align-items:center;gap:12px;
  padding:8px 14px;border-radius:14px;background:rgba(22,27,46,0.86);border:1px solid var(--xg-border)}}
.er-info{{min-width:0;text-align:right}}
.et{{font-size:26px;font-weight:900;line-height:1.18;color:var(--xg-text);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.em{{font-size:21px;font-weight:700;color:var(--xg-text-secondary);margin-top:3px;white-space:nowrap}}
.ebc{{display:flex;flex-direction:column;gap:6px;min-width:0}}
.ebr{{display:flex;align-items:center;gap:7px}}
.ebl{{width:60px;font-size:19px;font-weight:800;text-align:right;flex-shrink:0;white-space:nowrap}}
.ebl-m{{color:var(--xg-text-secondary)}}.ebl-k{{color:var(--xg-text-muted)}}
.ebt{{flex:1;height:25px;border-radius:99px;background:#262B3D;overflow:hidden;direction:ltr;display:flex;align-items:center}}
.efm,.efk{{height:100%;border-radius:99px;display:flex;align-items:center;justify-content:flex-end;flex-shrink:0}}
.efm{{background:linear-gradient(90deg,#2EB7EB,#40C8F5)}}.efk{{background:#696F7D}}
.evv{{font-size:20px;font-weight:900;white-space:nowrap}}.eim{{color:#04111F;padding-right:5px}}.eom{{color:#7DD3FC;padding-left:5px}}
.eik{{color:#fff;padding-right:5px}}.eok{{color:var(--xg-text-secondary);padding-left:5px}}
.epw{{display:flex;flex-direction:column;align-items:center;min-width:152px;flex-shrink:0}}
.epb{{width:100%;padding:3px 8px;border-radius:8px;display:inline-flex;align-items:baseline;justify-content:center;gap:4px;
  font-size:28px;font-weight:900;border:1.5px solid var(--ebd);background:var(--eb);color:var(--ec)}}
.ept{{font-family:'Space Grotesk',sans-serif;font-size:.70em;font-weight:800}}.eps{{font-size:18px;font-weight:800;margin-top:3px;color:var(--ec)}}
.eh{{--eb:rgba(16,185,129,0.17);--ebd:rgba(52,211,153,0.48);--ec:#34D399}}
.ed{{--eb:rgba(56,189,248,0.16);--ebd:rgba(56,189,248,0.46);--ec:#38BDF8}}
.ew{{--eb:rgba(245,158,11,0.16);--ebd:rgba(251,191,36,0.46);--ec:#FBBF24}}
.en{{--eb:rgba(139,92,246,0.16);--ebd:rgba(167,139,250,0.42);--ec:#A78BFA}}
.eneg{{--eb:rgba(244,63,94,0.16);--ebd:rgba(251,113,133,0.48);--ec:#FB7185}}
.er-neg{{border-color:rgba(251,113,133,0.28);background:rgba(38,18,28,0.72)}}
.er-gold{{position:relative;border:1.5px solid rgba(245,196,81,0.78);background:linear-gradient(135deg,rgba(245,196,81,0.20) 0%,rgba(22,27,46,0.92) 52%,rgba(253,224,71,0.16) 100%);box-shadow:0 0 24px rgba(245,196,81,0.24),inset 0 0 18px rgba(253,224,71,0.10)}}
.er-gold .et{{color:#FEF08A;text-shadow:0 0 12px rgba(245,196,81,0.35)}}
.gold-star{{color:var(--xg-gold);filter:drop-shadow(0 0 6px rgba(245,196,81,0.8))}}
.egold{{--eb:linear-gradient(135deg,rgba(245,196,81,0.34),rgba(253,224,71,0.22));--ebd:#F5C451;--ec:#FDE047}}
.egold .epb{{box-shadow:0 0 14px rgba(245,196,81,0.36);text-shadow:0 0 8px rgba(253,224,71,0.4)}}

/* Post-Match Extra Modules */
.ef-wrap{{flex:1 1 0%;min-height:0;overflow:hidden;display:grid;grid-template-rows:1fr 1fr;gap:8px}}
.mod-half .ef-wrap{{gap:6px}}
.ef-box{{padding:8px 12px;border-radius:12px;background:rgba(11,13,19,0.85);border:1px solid rgba(255,255,255,0.09);display:flex;flex-direction:column;justify-content:space-between;gap:4px;min-height:0;overflow:hidden}}
.mod-half .ef-box{{padding:6px 10px;border-radius:10px;gap:3px}}
.ef-hd{{font-size:18px;font-weight:800;color:#E2E8F0;line-height:1.15;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.mod-half .ef-hd{{font-size:15px}}
.ef-grid{{display:grid;grid-template-columns:1fr 1fr;gap:12px}}.ef-stack{{grid-template-columns:1fr;gap:4px}}
.ef-row{{display:flex;flex-direction:column;gap:3px;min-width:0}}.ef-top{{display:flex;justify-content:space-between;align-items:center;gap:6px;font-size:19px;font-weight:800;line-height:1.15}}
.mod-half .ef-top{{font-size:15px}}
.ef-nm{{display:inline-flex;align-items:center;gap:5px;min-width:0;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}.ef-nm i{{width:8px;height:8px;border-radius:99px;display:inline-block;flex-shrink:0}}.ef-nm small{{color:var(--xg-text-secondary);font-weight:700;font-size:0.86em}}
.ef-val{{flex-shrink:0}}
.ef-track{{height:8px;border-radius:99px;background:rgba(255,255,255,0.09);overflow:hidden}}.mod-half .ef-track{{height:6px}}.ef-fill{{height:100%;border-radius:99px}}
.tr-list{{flex:1 1 0%;min-height:0;overflow:hidden;display:grid;grid-template-rows:repeat(5,minmax(0,1fr));gap:5px}}
.mod-half .tr-list{{gap:4px}}
.tr-row{{display:flex;align-items:center;justify-content:space-between;gap:8px;padding:2px 12px;border-radius:10px;background:rgba(13,15,22,0.82);border:1px solid rgba(255,255,255,0.09);min-height:0;overflow:hidden}}
.mod-half .tr-row{{padding:2px 8px;gap:5px;border-radius:8px}}
.tr-l,.tr-r{{display:flex;align-items:center;gap:8px;min-width:0}}.mod-half .tr-l,.mod-half .tr-r{{gap:5px}}
.tr-rk{{width:24px;height:24px;border-radius:6px;background:#181B25;display:inline-flex;align-items:center;justify-content:center;font-size:15px;font-weight:900;color:#E2E8F0;flex-shrink:0}}
.mod-half .tr-rk{{width:20px;height:20px;font-size:13px}}
.tr-rk1{{color:var(--xg-gold)}}.tr-bar{{width:4px;height:16px;border-radius:99px;flex-shrink:0}}.tr-nm{{font-size:19px;font-weight:900;color:#fff;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.mod-half .tr-nm{{font-size:15px}}
.tr-r{{flex-shrink:0}}
.tr-st{{font-size:16px;color:var(--xg-text-secondary);font-weight:700;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;max-width:340px}}
.mod-half .tr-st{{max-width:225px;font-size:13px}}.tr-rt{{padding:2px 9px;border-radius:7px;background:rgba(16,185,129,0.16);border:1px solid rgba(52,211,153,0.45);color:var(--xg-pos);font-size:18px;font-weight:900;flex-shrink:0}}
.mod-half .tr-rt{{padding:1px 6px;font-size:15px}}
.tr-rt1{{background:rgba(245,196,81,0.2);border-color:rgba(245,196,81,0.65);color:var(--xg-gold)}}
.mt-wrap{{flex:1 1 0%;min-height:0;overflow:hidden;display:flex;flex-direction:column;justify-content:space-between;gap:5px}}
.mt-top{{display:flex;align-items:center;justify-content:space-between;gap:12px}}.mt-team{{display:inline-flex;align-items:center;gap:6px;font-size:19px;font-weight:800;color:#E2E8F0}}.mt-team i{{width:9px;height:9px;border-radius:99px;display:inline-block}}
.mt-name{{font-size:27px;font-weight:900;color:#fff;line-height:1.1}}.mt-pos{{font-size:17px;color:#E2E8F0;font-weight:700}}
.mt-badge{{padding:5px 12px;border-radius:12px;background:rgba(245,196,81,0.15);border:2px solid rgba(245,196,81,0.7);display:flex;flex-direction:column;align-items:center;color:#FCD34D;font-size:24px;font-weight:900;line-height:1.1}}
.mt-badge small{{font-size:14px;letter-spacing:0.08em}}.mt-chips{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}}
.mt-chip{{padding:5px 8px;border-radius:10px;background:rgba(12,14,21,0.85);border:1px solid rgba(255,255,255,0.09);text-align:center}}.mt-cl{{font-size:15px;color:var(--xg-text-secondary);font-weight:700}}.mt-cv{{font-size:20px;font-weight:900;color:#fff;margin-top:1px}}
.mt-ru{{display:flex;justify-content:space-between;align-items:center;padding-top:5px;border-top:1px solid var(--xg-border);font-size:17px;color:#E2E8F0}}.mt-ru-rt{{padding:2px 8px;border-radius:7px;background:#161923;color:#7DD3FC;font-weight:900}}
"""


def _unified_css(w: int, h: int, fmt: str) -> str:
    """ترکیب CSS پوستهٔ واحد با استایل‌های اختصاصی کارت‌های مسابقه‌ای (سازگار با تست‌های موجود)."""
    return build_unified_base_css(w, h, fmt) + _match_card_css(w, h, fmt)


def validate_half_width_layout(modules: list[dict[str, Any]]) -> list[str]:
    """بررسی سخت‌گیرانهٔ جفت‌بودن ماژول‌های نیم‌عرض — اگر نیم‌عرضی جلویش خالی باشد خطای دقیق برمی‌گرداند."""
    active = [m for m in modules if m.get("enabled", True)]
    errors: list[str] = []
    i = 0
    while i < len(active):
        cur = active[i]
        if cur.get("span") == "half":
            if i + 1 < len(active) and active[i + 1].get("span") == "half":
                i += 2
                continue
            title = cur.get("title_fa") or cur.get("id") or "ماژول"
            errors.append(
                f"ماژول نیم‌عرض «{title}» جلویش خالی است — باید کنار آن یک ماژول نیم‌عرض دیگر قرار بدهی یا عرض آن را روی «تمام‌عرض ۱» بگذاری."
            )
        i += 1
    return errors


def render_unified_card_html(payload: dict[str, Any]) -> str:
    """تولید HTML نهایی و یکپارچهٔ کارت‌های `pre_match` و `post_match` روی پوستهٔ واحد `unified_shell.py`."""
    fmt = payload.get("fmt", "4:5")
    w, h = FORMATS.get(fmt, FORMATS["4:5"])
    header_mode = payload.get("headerMode", "full")
    card_type = payload.get("cardType", "preview")
    card_id = "post_match" if card_type == "post_match" else "pre_match"

    # تضمین خوانایی رنگ هر دو تیم روی پس‌زمینهٔ سرمه‌ای تیره در کل کارت و تمام ماژول‌ها
    m_raw = payload["match"]
    hc, ac = resolve_visible_team_colors(m_raw["home"], m_raw["away"])
    m = {
        **m_raw,
        "home": {**m_raw["home"], "color": hc},
        "away": {**m_raw["away"], "color": ac},
    }
    payload = {**payload, "match": m}

    # خط دوم هدر (تاریخ + ورزشگاه با آیکون SVG اختصاصی + پخش زنده/پایان بازی)
    date_txt = payload.get("dateLineOverride") or (
        f'{fa(m.get("day", ""))} • {fa(m.get("time", ""))}'
        if (m.get("day") and m.get("time"))
        else fa(m.get("date") or m.get("day") or "")
    )
    line2_parts: list[str] = []
    if date_txt:
        line2_parts.append(f"<span>{esc(date_txt)}</span>")
    if m.get("stadium"):
        if line2_parts:
            line2_parts.append('<span class="hd-sep">•</span>')
        stad_ic = icon_svg("stadium", size=18, color=PALETTE["brand"], css_class="xg-hd-ic")
        line2_parts.append(f'<span class="hd-stadium">{stad_ic}<span>{esc(m["stadium"])}</span></span>')
    if card_type == "post_match":
        line2_parts.append('<span class="pill-bcast">● پایان بازی</span>')
    elif m.get("broadcast"):
        line2_parts.append(f'<span class="pill-bcast">{esc(m["broadcast"])}</span>')

    header_html = build_unified_header(
        league_title=str(m.get("competition") or "لیگ برتر انگلیس"),
        round_text=fa(str(m.get("round") or "")),
        line2_html="".join(line2_parts),
        league_icon="trophy",
        logo_uri=str(payload.get("brandLogoUri") or "").strip() or None,
    )

    # Hero و ماژول‌ها
    hero_html = (
        _render_post_hero(payload, fmt, header_mode)
        if card_type == "post_match"
        else _render_pre_hero(payload, fmt, header_mode)
    )
    final_mods = _fix_orphan_spans(payload.get("modules") or [])
    mods_html = "".join(render_module_html(mod["id"], payload, span=mod["span"], fmt=fmt) for mod in final_mods)
    body_html = (
        '<div id="cmb">'
        f'<section id="hs">{hero_html}</section>'
        f'<section id="mg">{mods_html}</section>'
        "</div>"
    )

    # پانویس یکپارچه (تصمیم ۶ + E)
    tag_parts = [
        (m.get("leagueEn") or "FOOTBALL").strip().upper(),
        (m.get("season") or "").strip().upper(),
        (m.get("weekCode") or "").strip().upper(),
    ]
    kind_lbl = "POST-MATCH" if card_type == "post_match" else "PRE-MATCH"
    micro_tag = " ".join(p for p in tag_parts if p) + f" • {kind_lbl}"
    footer_html = build_unified_footer(
        micro_tag=micro_tag,
        source=str(m.get("source") or "").strip(),
    )

    ambient = (
        f"radial-gradient(circle at 86% 32%,{hc}38,transparent 48%),"
        f"radial-gradient(circle at 14% 32%,{ac}38,transparent 48%),"
        f"radial-gradient(circle at 50% 36%,rgba(230,46,69,0.14),transparent 52%)"
    )

    return render_shell_document(
        title=f"XGPedia • {kind_lbl}",
        fmt=fmt,
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=_match_card_css(w, h, fmt),
        ambient_css=ambient,
        show_pitch=True,
        is_sample=is_sample_preset(payload),
        card_id=card_id,
    )
