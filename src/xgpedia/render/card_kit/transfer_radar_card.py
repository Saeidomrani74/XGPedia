"""کارت ماژولار «رادار نقل‌وانتقالات» (XGPedia Transfer Radar Studio — Modular Mode, D48) — بازسازی ۱:۱ دقیق.

ویژگی‌های ۱:۱ حفظ‌شده از transfer radar.html + استاندارد ماژولار XGPedia:
  - هدر کامل با قوس پروازی خط‌چین رنگی بین دو باشگاه، هاله بلور پشت نشان مقصد، تگ قرارداد و نوع انتقال، نام لاتین + پرچم/ملیت، ۳ باکس KPI و نوار احتمال با نقاط رنگی
  - پس‌زمینه رادار کامل: ۴ حلقه هم‌مرکز، خطوط متقاطع عمودی و افقی، هاله مرکزی و قطاع رادار (Radar Sweep)
  - آیکون رادار در تیتر هدر، حلقه پالس دور مرحله فعال در مسیر پیشرفت، واترمارک هدف در جمع‌بندی تحریریه، منحنی نرم + گرادینت در روند بازار و درصدهای روی نوار در ارزش‌گذاری (+EV)
  - تمام ۱۰ ماژول مستقل با پشتیبانی کامل روشن/خاموش، نیم‌عرض (½) / تمام‌عرض (۱)، تغییر ترتیب، بدون برش کپسول بسته مالی و بدون فضای خالی اضافی.
"""
from __future__ import annotations

import math
from typing import Any

from src.xgpedia.render.card_kit.helpers import with_sample_badge, ensure_dark_bg_contrast, esc, fa
from src.xgpedia.render.card_kit.helpers import luminance_or_brand as _lum

TRANSFER_DEFAULT_SLIDE = "slide1"
TRANSFER_DEFAULT_HEADER = "full"

TRANSFER_FORMATS: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
}

TRANSFER_STATUSES: dict[str, dict[str, str]] = {
    "hot": {"fa": "مذاکرات پیشرفته", "en": "ADVANCED TALKS", "color": "#E62E45", "bg": "#e62e452e", "bd": "#e62e4585", "tx": "#FF6B7F"},
    "done": {"fa": "قطعی | HERE WE GO", "en": "DONE DEAL", "color": "#10B981", "bg": "#10b9812b", "bd": "#34d39980", "tx": "#34D399"},
    "bid": {"fa": "پیشنهاد رسمی", "en": "OFFICIAL BID", "color": "#F59E0B", "bg": "#f59e0b2b", "bd": "#fbbf2480", "tx": "#FCD34D"},
    "radar": {"fa": "شایعه داغ", "en": "ON THE RADAR", "color": "#38BDF8", "bg": "#38bdf826", "bd": "#38bdf87a", "tx": "#7DD3FC"},
    "hijack": {"fa": "احتمال هایجک", "en": "HIJACK ALERT", "color": "#A78BFA", "bg": "#8b5cf62b", "bd": "#a78bfa80", "tx": "#C4B5FD"},
}

TRANSFER_SLIDES: list[tuple[str, str, str, list[str]]] = [
    ("slide1", "اسلاید ۱: کارت اصلی شایعه", "full", ["pipeline", "package"]),
    ("slide2", "اسلاید ۲: رادار تاکتیکی و نقشه نقش", "compact", ["tacticalfit", "pitchzone"]),
    ("slide3", "اسلاید ۳: ارزش‌گذاری (+EV) و روند بازار", "compact", ["valuation", "mvtrend", "seasonstats"]),
    ("slide4", "اسلاید ۴: اعتبار منابع، رقبا و تحلیل", "compact", ["credibility", "rivals", "verdict"]),
    ("slide5", "اسلاید ۵: پرونده جامع (ماژولار)", "full", ["pipeline", "package", "credibility", "verdict"]),
]

_RADAR_AXES = ("پرسینگ", "حمل توپ", "تمام‌کنندگی", "خلق موقعیت", "نبرد هوایی", "بازی‌سازی")


def _ctr(hex_c: str) -> str:
    return "#070D1D" if _lum(hex_c) > 0.55 else "#FFFFFF"


def _fm_num(v: Any) -> str:
    try:
        f = float(v)
        return fa(int(f)) if f.is_integer() else fa(f"{f:.1f}")
    except Exception:
        return fa(str(v or ""))


def _smooth_path(pts: list[tuple[float, float]], tension: float = 0.22) -> str:
    if len(pts) < 2:
        return f"M{pts[0][0]:.1f} {pts[0][1]:.1f}" if pts else ""
    segs = [f"M{pts[0][0]:.1f} {pts[0][1]:.1f}"]
    for i in range(1, len(pts)):
        a = pts[i - 2] if i >= 2 else pts[0]
        b = pts[i - 1]
        p = pts[i]
        c = pts[i + 1] if i + 1 < len(pts) else p
        cp1x, cp1y = b[0] + (p[0] - a[0]) * tension, b[1] + (p[1] - a[1]) * tension
        cp2x, cp2y = p[0] - (c[0] - b[0]) * tension, p[1] - (c[1] - b[1]) * tension
        segs.append(f"C{cp1x:.1f} {cp1y:.1f},{cp2x:.1f} {cp2y:.1f},{p[0]:.1f} {p[1]:.1f}")
    return " ".join(segs)


def _mv_series(fin: Any) -> list[tuple[float, str]]:
    """نقاط معتبر روند ارزش بازار به‌صورت (عدد، برچسب)؛ برچسب فقط از خود داده می‌آید (D238)."""
    if not isinstance(fin, dict):
        return []
    hist = fin.get("mvHistory")
    if isinstance(hist, dict) and isinstance(hist.get("vals"), list):
        vals, labs = hist["vals"], hist.get("labels")
    else:
        vals, labs = fin.get("mv"), None
    if not isinstance(vals, list):
        return []
    if not isinstance(labs, list) or len(labs) != len(vals):
        labs = [None] * len(vals)
    out: list[tuple[float, str]] = []
    for v, lab in zip(vals, labs):
        if v is None or isinstance(v, bool):
            continue
        try:
            num = float(v)
        except (TypeError, ValueError):
            continue
        if math.isfinite(num) and num >= 0:
            out.append((num, "" if lab is None else str(lab).strip()))
    return out


def _stage_no(item: dict[str, Any]) -> int | None:
    """مرحلهٔ مذاکرات ۱..۵؛ نبوده یا نامعتبر = None و ماژول پنهان می‌شود (D240)."""
    raw = item.get("stage")
    if isinstance(raw, bool):
        return None
    try:
        num = int(raw)
    except (TypeError, ValueError):
        return None
    return num if 1 <= num <= 5 else None


def get_transfer_modules(item: dict[str, Any], slide: str = TRANSFER_DEFAULT_SLIDE) -> tuple[list[dict[str, Any]], list[str]]:
    """استخراج ماژول‌های دارای دیتای واقعی شایعه (قانون null ≠ 0 + استاندارد ماژولار کامل)."""
    fin = item.get("finance") if isinstance(item.get("finance"), dict) else {}
    tf = item.get("tacticalFit") if isinstance(item.get("tacticalFit"), dict) else None
    cred = item.get("credibility") if isinstance(item.get("credibility"), dict) else None
    verd = item.get("verdict") if isinstance(item.get("verdict"), dict) else None

    has_pipeline = _stage_no(item) is not None
    has_package = fin.get("fixed") is not None or bool(fin.get("salary"))
    has_cred = bool(cred and cred.get("sources"))
    has_tfit = bool(tf and isinstance(tf.get("player"), list) and len(tf["player"]) == 6)
    has_pitch = bool(tf and tf.get("hotspots"))
    has_val = bool(isinstance(item.get("valuation"), list) and len(item["valuation"]) > 0)
    has_mv = len(_mv_series(fin)) >= 2
    has_stats = bool(isinstance(item.get("stats"), list) and len(item["stats"]) > 0)
    has_rivals = bool(isinstance(item.get("rivals"), list) and len(item["rivals"]) > 0)
    has_verdict = bool(verd and verd.get("body"))

    slide_def = next((mids for sid, _, _, mids in TRANSFER_SLIDES if sid == slide), ["pipeline", "package"])
    def_set = set(slide_def)
    # اگر برای شایعه زنده package مبلغ نداشت ولی verdict داشت، در slide1 خودکار verdict روشن باشد تا ۲ ماژول متوازن شود
    if slide == "slide1" and not has_package and has_verdict:
        def_set.add("verdict")

    specs = [
        ("pipeline", "مسیر پیشرفت معامله (۵ مرحله)", has_pipeline, False, "full"),
        ("package", "بسته مالی و ساختار قرارداد", has_package, True, "full"),
        ("credibility", "سنجش اعتبار منابع (Tier 1/2/3)", has_cred, True, "half"),
        ("tacticalfit", "رادار ۶ محوره انطباق تاکتیکی", has_tfit, True, "half"),
        ("pitchzone", "نقشه حرارتی و نقش در تیم مقصد", has_pitch, True, "half"),
        ("valuation", "ارزش‌گذاری مدل در برابر قیمت (+EV)", has_val, False, "full"),
        ("mvtrend", "روند ارزش‌گذاری در بازار", has_mv, True, "half"),
        ("seasonstats", "آمار فصل و صدک نخبگان (Per 90)", has_stats, True, "half"),
        ("rivals", "کورس رقبا و احتمال مقصد", has_rivals, True, "half"),
        ("verdict", "جمع‌بندی تحریریه (Scout Verdict)", has_verdict, True, "full"),
    ]
    mods: list[dict[str, Any]] = []
    missing: list[str] = []
    for mid, title_fa, has_d, can_half, def_span in specs:
        if has_d:
            mods.append({
                "id": mid,
                "title_fa": title_fa,
                "enabled": mid in def_set,
                "can_half": can_half,
                "span": def_span,
                "half": def_span == "half",
            })
        else:
            missing.append(title_fa)
    if mods and not any(m["enabled"] for m in mods):
        for m in mods[:2]:
            m["enabled"] = True
    return mods, missing


def _resolve_real_club_crest_uri(club: dict[str, Any], size: int) -> str:
    """جستجوی لوگوی واقعی آفلاین باشگاه از `pl_badges_free`، `ucl_badges_free`، `dynamic_crests` و `brand/crests/`."""
    direct = str(club.get("logoUrl") or club.get("logo_url") or club.get("crest") or "").strip()
    if direct.startswith("data:image/"):
        return direct

    code_hint = str(club.get("code") or club.get("abbr") or "").strip().upper()[:3]
    raw_candidates = [
        str(club.get("name_en") or club.get("nameEn") or "").strip(),
        str(club.get("name") or club.get("name_fa") or "").strip(),
        code_hint,
    ]
    candidates: list[str] = []
    for c in raw_candidates:
        if c and c not in candidates:
            candidates.append(c)

    # ۱) لیگ برتر انگلیس + نگاشت خودکار به UCL و `brand/crests/{TLA}`
    try:
        from src.xgpedia.providers.pl_badges_free import get_pl_badge_data_uri, lookup_pl_club

        for cand in candidates:
            info = lookup_pl_club(cand, tla_hint=code_hint)
            if info and info[4]:
                uri = get_pl_badge_data_uri(
                    info[1], tla_hint=info[1], badge_code=info[4], size=100 if size >= 64 else 70, fetch_network=False
                )
                if uri:
                    return uri
            uri = get_pl_badge_data_uri(cand, tla_hint=code_hint, size=100 if size >= 64 else 70, fetch_network=False)
            if uri:
                return uri
    except Exception:
        pass

    # ۲) باشگاه‌های لیگ قهرمانان / ۵ لیگ برتر اروپا
    try:
        from src.xgpedia.providers.ucl_badges_free import get_ucl_badge_data_uri

        for cand in candidates:
            uri = get_ucl_badge_data_uri(cand, tla_hint=code_hint, fetch_network=False)
            if uri:
                return uri
    except Exception:
        pass

    # ۳) کش پویا (ESPN / Wikipedia)
    try:
        from src.xgpedia.providers.dynamic_crests import fetch_and_cache_crest_data_uri

        for cand in candidates:
            uri = fetch_and_cache_crest_data_uri(cand, fetch_network=False)
            if uri:
                return uri
    except Exception:
        pass

    # ۴) فایل محلی مستقیم از `team_crest_path` (سایر لیگ‌ها مثل اردیویسه، لیگ برتر ایران و ...)
    try:
        import base64
        from src.xgpedia.config import canonical_team_name, team_crest_path

        for cand in candidates:
            p = team_crest_path(cand) or team_crest_path(canonical_team_name(cand))
            if p and p.exists() and p.stat().st_size > 100:
                mime = "image/svg+xml" if p.suffix.lower() == ".svg" else "image/png"
                return f"data:{mime};base64,{base64.b64encode(p.read_bytes()).decode('ascii')}"
    except Exception:
        pass

    return ""


def _crest_svg(club: dict[str, Any], uid: str, size: int) -> str:
    """لوگوی واقعی آفلاین باشگاه (و سپر SVG فقط در صورت نبود لوگو)."""
    p = ensure_dark_bg_contrast(str(club.get("color") or "#E62E45"), bg="#0D1730", min_ratio=4.2)
    real_uri = _resolve_real_club_crest_uri(club, size)
    if real_uri:
        pad_px = max(6, int(size * 0.10))
        return (
            f'<div style="width:{size}px;height:{size}px;border-radius:22px;'
            f'background:radial-gradient(circle,rgba(15,28,58,.92),rgba(7,14,32,.96));'
            f'border:2px solid {p}88;box-shadow:0 12px 24px rgba(0,0,0,.52);'
            f'padding:{pad_px}px;display:flex;align-items:center;justify-content:center;flex-shrink:0">'
            f'<img src="{real_uri}" alt="{esc(str(club.get("name") or club.get("code") or ""))}" '
            f'style="width:100%;height:100%;object-fit:contain;display:block"/></div>'
        )
    s = str(club.get("secondary") or "#FFFFFF")
    code = esc(str(club.get("code") or "FC")[:3].upper())
    d = "M90 16L150 40V88C150 128 124.5 156.5 90 166C55.5 156.5 30 128 30 88V40Z"
    box_fill = "#0D1730" if _lum(p) > 0.65 else "#070d1d9e"
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 180 180" fill="none" style="filter:drop-shadow(0 12px 22px rgba(0,0,0,.55));display:block">'
        f'<defs><linearGradient id="g_{uid}" x1="20" y1="15" x2="160" y2="165" gradientUnits="userSpaceOnUse">'
        f'<stop offset="0" stop-color="{s}" stop-opacity=".95"/><stop offset=".5" stop-color="{p}" stop-opacity=".92"/><stop offset="1" stop-color="{s}" stop-opacity=".72"/></linearGradient>'
        f'<clipPath id="cl_{uid}"><path d="{d}"/></clipPath></defs>'
        f'<path d="M90 12L154 38V88C154 130.5 127 160.5 90 170.5C53 160.5 26 130.5 26 88V38Z" fill="{p}" fill-opacity=".22"/>'
        f'<g clip-path="url(#cl_{uid})"><rect x="25" y="12" width="130" height="158" fill="{p}"/>'
        f'<path d="M25 112L155 56V84L25 140Z" fill="{s}" fill-opacity=".28"/>'
        f'<path d="M90 16L150 40V58L90 34L30 58V40Z" fill="{s}" fill-opacity=".90"/>'
        f'<ellipse cx="90" cy="30" rx="65" ry="28" fill="#fff" fill-opacity=".14"/></g>'
        f'<path d="{d}" stroke="url(#g_{uid})" stroke-width="5"/>'
        f'<rect x="42" y="68" width="96" height="48" rx="14" fill="{box_fill}" stroke="{s}" stroke-opacity=".52" stroke-width="2"/>'
        f'<text x="90" y="102" text-anchor="middle" fill="#FFFFFF" font-family="Space Grotesk,Vazirmatn,sans-serif" font-weight="800" font-size="31" letter-spacing="1.8">{code}</text>'
        f'<circle cx="90" cy="136" r="5" fill="{_ctr(p)}" fill-opacity=".85"/></svg>'
    )


def _player_visual(item: dict[str, Any], size: int) -> str:
    pl = item.get("player") or {}
    to_c = ensure_dark_bg_contrast(str((item.get("to") or {}).get("color") or "#E62E45"), bg="#0D1730", min_ratio=4.2)
    fr_c = ensure_dark_bg_contrast(str((item.get("from") or {}).get("color") or "#10B981"), bg="#0D1730", min_ratio=4.2)
    photo = str(pl.get("photoUrl") or pl.get("photo_url") or "").strip()
    if not photo.startswith("data:image/"):
        try:
            from src.xgpedia.providers.player_photos_offline import player_photo_data_uri

            for k in ("nameEn", "name_en", "fullName", "name", "nameFa"):
                cand = str(pl.get(k) or "").strip()
                if cand:
                    found = player_photo_data_uri(cand)
                    if found:
                        photo = found
                        break
        except Exception:
            pass
    if photo.startswith("data:image/"):
        return f'<img src="{photo}" alt="" style="width:100%;height:100%;object-fit:cover;object-position:50% 18%;display:block">'
    num = fa(pl.get("num")) if pl.get("num") not in (None, "", 0, "0") else ""
    return (
        f'<svg width="{size}" height="{size}" viewBox="0 0 220 220" fill="none">'
        f'<defs><radialGradient id="pbg" cx="50%" cy="35%" r="65%"><stop offset="0" stop-color="{to_c}" stop-opacity=".42"/><stop offset=".65" stop-color="#0B162F" stop-opacity=".95"/><stop offset="1" stop-color="#050B18"/></radialGradient>'
        f'<linearGradient id="jrs" x1="40" y1="75" x2="180" y2="210" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="{to_c}"/><stop offset="1" stop-color="{to_c}" stop-opacity=".55"/></linearGradient>'
        f'<linearGradient id="hd" x1="110" y1="26" x2="110" y2="90" gradientUnits="userSpaceOnUse"><stop offset="0" stop-color="#E2E8F0" stop-opacity=".92"/><stop offset="1" stop-color="#64748B" stop-opacity=".42"/></linearGradient></defs>'
        f'<rect width="220" height="220" fill="url(#pbg)"/>'
        f'<circle cx="110" cy="110" r="92" stroke="#ffffff14" stroke-width="1.2" stroke-dasharray="4 6"/>'
        f'<path d="M20 190L200 75" stroke="{fr_c}" stroke-opacity=".22" stroke-width="24"/>'
        f'<path d="M20 218L200 103" stroke="{to_c}" stroke-opacity=".18" stroke-width="14"/>'
        f'<circle cx="110" cy="58" r="24" fill="url(#hd)" stroke="#ffffff38" stroke-width="1.5"/>'
        f'<path d="M74 92L92 84Q110 98 128 84L146 92L182 118L164 148L148 138V214H72V138L56 148L38 118Z" fill="url(#jrs)" stroke="#ffffff55" stroke-width="2.2" stroke-linejoin="round"/>'
        f'<path d="M90 85Q110 104 130 85" stroke="#fff" stroke-width="3.5" fill="none" stroke-linecap="round"/>'
        f'<path d="M88 104V212M132 104V212" stroke="#ffffff1c" stroke-width="2"/>'
        f'<circle cx="131" cy="120" r="7" fill="#070D1D" stroke="#fff" stroke-width="1.5"/>'
        f'<text x="110" y="177" text-anchor="middle" fill="{_ctr(to_c)}" font-family="Vazirmatn,Space Grotesk,sans-serif" font-weight="900" font-size="52">{esc(num)}</text></svg>'
    )


def _mod_hdr(title: str, right_html: str, bar_col: str = "#E62E45") -> str:
    return (
        f'<div class="mh fbw"><div class="fi tr-gap-10">'
        f'<span class="tr-mbar" style="background:{bar_col}"></span>'
        f'<h3 class="mt">{esc(title)}</h3></div>{right_html}</div>'
    )


def _prob_bar(item: dict[str, Any], st: dict[str, str], compact: bool) -> str:
    if item.get("prob") is None:
        return ""
    p_to = max(1, int(item["prob"]))
    stay = item.get("stayProb")
    p_st = max(0, int(stay or 0))
    p_ot = max(0, 100 - p_to - p_st) if stay is not None else 0  # D203: بدون «ماندن»، «سایر» هم معلوم نیست
    to_c = ensure_dark_bg_contrast(str((item.get("to") or {}).get("color") or st["color"]), bg="#0D1730", min_ratio=4.2)
    to_code = esc(str((item.get("to") or {}).get("code") or "DST")[:4])
    return (
        f'<div class="pc {"pcc" if compact else ""}">'
        f'<div class="ps" style="width:{p_to}%;background:{to_c};color:{_ctr(to_c)}">{f"{to_code} | {fa(p_to)}٪" if p_to >= 16 else ""}</div>'
        f'{f"<div class=ps style=width:{p_st}%;background:#475569;color:#fff>{fa(p_st)}٪</div>" if p_st >= 10 else ""}'
        f'{f"<div class=ps style=width:{p_ot}%;background:#1E293B;color:#CBD5E1>{fa(p_ot)}٪</div>" if p_ot >= 10 else ""}'
        f'</div>'
    )


def _render_module(mod: dict[str, Any], item: dict[str, Any], st: dict[str, str], *, is_wide: bool) -> str:
    mid = mod["id"]
    to_c = ensure_dark_bg_contrast(str((item.get("to") or {}).get("color") or st["color"]), bg="#0D1730", min_ratio=4.2)
    is_half_now = (mod.get("span") == "half") if "span" in mod else bool(mod.get("half"))
    span_cls = (
        ("tr-span-1 mf" if is_half_now else "tr-span-2")
        if is_wide else ("mf" if is_half_now else "tr-w-full")
    )

    if mid == "pipeline":
        steps = (("رصد اولیه", "SCOUTING"), ("تماس ایجنت", "CONTACT"), ("توافق شخصی", "PERSONAL"), ("توافق باشگاه", "CLUB FEE"), ("تست و امضا", "MEDICAL"))
        cur = _stage_no(item)
        if cur is None:
            return ""
        fill_w = ((cur - 1) / 4) * 100
        nodes = "".join(
            f'<div class="tr-st-col">'
            f'<div class="tr-st-dot" style="background:{"#10B981" if i < cur else (st["color"] if i == cur else "#1E293B")};border-color:{"#34D399" if i < cur else ("#FFFFFF" if i == cur else "rgba(255,255,255,.18)")};color:{"#FFFFFF" if i <= cur else "#94A3B8"}">'
            f'{f"<span class=tr-pulse-ring style=border-color:{st["color"]}></span>" if i == cur else ""}'
            f'{"✓" if i < cur else esc(fa(i))}</div>'
            f'<div class="tr-st-fa" style="color:{"#FFFFFF" if i <= cur else "#94A3B8"}">{esc(lb)}</div>'
            f'<div dir="ltr" class="fm tr-st-en" style="color:{"#FF8A9A" if i == cur else "#64748B"}">{en}</div></div>'
            for i, (lb, en) in enumerate(steps, 1)
        )
        return (
            f'<div class="xm {span_cls}">'
            f'{_mod_hdr("مسیر پیشرفت معامله", f"<span class=tr-pill style=background:{st["bg"]};border-color:{st["bd"]};color:{st["tx"]}>مرحله {esc(fa(cur))} از ۵</span>", "#E62E45")}'
            f'<div class="tr-pipe-wrap"><div class="tr-pipe-bar"><div class="tr-pipe-fill" style="width:{fill_w:.0f}%;background:linear-gradient(270deg,#10B981,{st["color"]})"></div></div>'
            f'<div class="tr-pipe-grid">{nodes}</div></div></div>'
        )

    if mid == "package":
        fin = item.get("finance") or {}
        fx = float(fin.get("fixed") or 0)
        ad = float(fin.get("addon") or 0)
        tot = fx + ad
        fx_p = round((fx / tot) * 100) if tot > 0 else 100
        ad_p = 100 - fx_p
        mval = fin.get("modelVal")
        mkval = fin.get("marketVal")
        if mval and tot > 0:
            df = round(((tot - float(mval)) / max(1.0, float(mval))) * 100)
            hdr_badge = (
                f'<span class="tr-pill-em">{esc(fa(abs(df)))}٪ زیر ارزش مدل XGPedia</span>'
                if df <= 0 else f'<span class="tr-pill-em" style="color:{"#34D399" if df <= 5 else "#FCD34D"}">+{esc(fa(df))}٪ بالای ارزش مدل</span>'
            )
        else:
            hdr_badge = f'<span class="tr-pill-em">{esc(str(fin.get("dealType") or "انتقال"))}</span>'
        fee_txt = f"€{_fm_num(tot)}M" if tot > 0 else "نامشخص"
        sub_txt = f"پایه {_fm_num(fx)} + پاداش {_fm_num(ad)}" if tot > 0 else "در حال مذاکره"
        if tot > 0 and fin.get("addon") is None:
            sub_txt = "مبلغ گزارش‌شده"
        pay_html = "" if tot <= 0 or fin.get("addon") is None else (
            f'<div class="tr-pay-wrap"><div class="fbw tr-pay-lbl"><span>ساختار پرداخت: مبلغ تضمینی ({esc(fa(fx_p))}٪)</span><span>بندهای پاداش عملکردی ({esc(fa(ad_p))}٪)</span></div>'
            f'<div class="tr-pay-bar"><div style="width:{fx_p}%;background:linear-gradient(90deg,{to_c},#E62E45)"></div>'
            f'{f"<div style=width:{ad_p}%;background:linear-gradient(90deg,#F59E0B,#FBBF24)></div>" if ad_p > 0 else ""}</div></div>'
        )
        sal_txt = fa(str(fin.get("salary") or "نامشخص"))
        yrs_txt = f"قرارداد {fa(fin['years'])} ساله" if fin.get("years") else str(fin.get("dealType") or "انتقال")
        val_txt = f"€{_fm_num(mval)}M" if mval else (f"€{_fm_num(mkval)}M" if mkval else "—")
        val_sub = f"بازار: €{_fm_num(mkval)}M" if mkval else "ارزش‌گذاری XGPedia"
        return (
            f'<div class="xm {span_cls}">'
            f'{_mod_hdr("بسته مالی و ساختار قرارداد", hdr_badge, "#34D399")}'
            f'<div class="tr-pkg-grid">'
            f'<div class="xb"><div class="tr-k-l">مبلغ کل معامله</div><div dir="ltr" class="fm tr-k-v">{fee_txt}</div><div class="tr-k-s">{esc(sub_txt)}</div></div>'
            f'<div class="xb"><div class="tr-k-l">دستمزد پیشنهادی</div><div class="tr-k-v" style="color:#7DD3FC;font-size:23px">{esc(sal_txt)}</div><div class="tr-k-s">{esc(yrs_txt)}</div></div>'
            f'<div class="xb"><div class="tr-k-l">ارزش بازار / مدل</div><div dir="ltr" class="fm tr-k-v" style="color:#34D399">{val_txt}</div><div class="tr-k-s">{esc(val_sub)}</div></div>'
            f'</div>'
            f'{pay_html}</div>'
        )

    if mid == "credibility":
        cred = item.get("credibility") or {}
        srcs = (cred.get("sources") or [])[:3]
        if not srcs:
            return ""
        def _tier(s: dict[str, Any]) -> str:
            return f'<span class="fm tr-tier-pill">TIER {esc(str(s["tier"]))}</span>' if s.get("tier") is not None else ""

        def _conf(s: dict[str, Any]) -> str:
            if s.get("conf") is None:
                return ""
            return (
                f'<div class="tr-cred-r"><span class="tr-cred-pct">{esc(fa(s["conf"]))}٪</span>'
                f'<div class="tr-mini-bar"><div style="width:{int(s["conf"])}%;background:#34D399"></div></div></div>'
            )

        rows = "".join(
            f'<div class="xb tr-cred-row"><div class="tr-minw-0"><div class="fi tr-gap-8">'
            f'{_tier(s)}'
            f'<span class="tr-cred-name">{esc(fa(s.get("name", "")))}</span></div>'
            f'<div class="tr-cred-sub">{esc(fa(s.get("outlet", "")))} | {esc(fa(s.get("time", "")))}</div></div>'
            f'{_conf(s)}</div>'
            for s in srcs
        )
        score_html = f"<span class=fm style=font-size:19px;font-weight:900;color:#34D399>{esc(fa(cred['score']))}/۱۰۰</span>" if cred.get("score") is not None else ""
        return f'<div class="xm {span_cls}">{_mod_hdr("اعتبار منابع و خبرنگاران", score_html, "#38BDF8")}<div class="fcol tr-gap-8 tr-my-auto">{rows}</div></div>'

    if mid == "tacticalfit":
        tf = item.get("tacticalFit") or {}
        pv, nv = tf.get("player") or [], tf.get("need") or []
        if len(pv) != 6:
            return ""
        if len(nv) != 6:
            nv = []  # D203: نیاز تیم نداریم → چندضلعی ساخته نمی‌شود
        cx, cy, rad = 450.0, 195.0, 112.0

        def _pts(vs: list[Any]) -> list[tuple[float, float]]:
            return [
                (cx + max(15.0, min(100.0, float(v))) / 100.0 * rad * math.cos(math.radians(i * 60 - 90)),
                 cy + max(15.0, min(100.0, float(v))) / 100.0 * rad * math.sin(math.radians(i * 60 - 90)))
                for i, v in enumerate(vs)
            ]

        p_pts, n_pts = _pts(pv), _pts(nv)
        p_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in p_pts)
        n_str = " ".join(f"{x:.1f},{y:.1f}" for x, y in n_pts)
        rings = "".join(
            '<polygon points="' + " ".join(
                f"{cx + rad * sc * math.cos(math.radians(i * 60 - 90)):.1f},{cy + rad * sc * math.sin(math.radians(i * 60 - 90)):.1f}"
                for i in range(6)
            ) + '"/>'
            for sc in (1.0, 0.75, 0.5, 0.25)
        )
        dots_n = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="4.5" fill="#38BDF8" stroke="#fff" stroke-width="1.6"/>' for x, y in n_pts)
        dots_p = "".join(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="5.5" fill="{to_c}" stroke="#fff" stroke-width="2"/>' for x, y in p_pts)
        dx = rad * 0.866 + 24
        pos_l = ((cx, 28, "middle"), (cx + dx, cy - rad * 0.5 - 4, "start"), (cx + dx, cy + rad * 0.5 - 2, "start"),
                 (cx, cy + rad + 30, "middle"), (cx - dx, cy + rad * 0.5 - 2, "end"), (cx - dx, cy - rad * 0.5 - 4, "end"))
        lbls = "".join(
            f'<g><text x="{lx:.1f}" y="{ly:.1f}" text-anchor="{anc}" fill="#FFF" font-family="Vazirmatn" font-weight="800" font-size="24">{esc(lb)}</text>'
            f'<text x="{lx:.1f}" y="{ly + 28:.1f}" text-anchor="{anc}" font-family="Vazirmatn" font-weight="900" font-size="21"><tspan fill="{to_c}">{esc(fa(pv[i]))}</tspan>{f'<tspan fill="#64748B"> / </tspan><tspan fill="#38BDF8">{esc(fa(nv[i]))}</tspan>' if nv else ""}</text></g>'
            for i, (lb, (lx, ly, anc)) in enumerate(zip(_RADAR_AXES, pos_l))
        )
        need_leg = '<span class="fi tr-gap-6"><span class="tr-dot-sm" style="background:#38BDF8"></span>نیاز تیم</span>' if nv else ""
        leg = f'<div class="fi tr-gap-10" style="font-size:15px;font-weight:800"><span class="fi tr-gap-6"><span class="tr-dot-sm" style="background:{to_c}"></span>بازیکن</span>{need_leg}</div>'
        need_poly = f'<polygon points="{n_str}" fill="#38BDF8" fill-opacity=".20" stroke="#38BDF8" stroke-width="3.2" stroke-dasharray="7 5"/>' if nv else ""
        return (
            f'<div class="xm {span_cls}">{_mod_hdr("رادار انطباق تاکتیکی", leg, "#E62E45")}'
            f'<div class="fc tr-flex-1" dir="ltr"><svg class="rs" viewBox="0 0 900 385" fill="none">'
            f'<g stroke="#ffffff26" stroke-width="1.6">{rings}'
            f'<line x1="{cx}" y1="{cy - rad}" x2="{cx}" y2="{cy + rad}"/>'
            f'<line x1="{cx + rad * 0.866:.1f}" y1="{cy - rad * 0.5:.1f}" x2="{cx - rad * 0.866:.1f}" y2="{cy + rad * 0.5:.1f}"/>'
            f'<line x1="{cx + rad * 0.866:.1f}" y1="{cy + rad * 0.5:.1f}" x2="{cx - rad * 0.866:.1f}" y2="{cy - rad * 0.5:.1f}"/></g>'
            f'{need_poly}'
            f'<polygon points="{p_str}" fill="{to_c}" fill-opacity=".34" stroke="{to_c}" stroke-width="4"/>'
            f'{dots_n}{dots_p}{lbls}</svg></div></div>'
        )

    if mid == "pitchzone":
        tf = item.get("tacticalFit") or {}
        hs = tf.get("hotspots") or []
        if not hs:
            return ""
        arr = tf.get("arrow")
        x1, y1, x2, y2 = arr or (0, 0, 0, 0)
        pnum = esc(str((item.get("player") or {}).get("num") or ""))
        form_html = f"<span style=font-size:15px;font-weight:800;color:#FCD34D>{esc(fa(tf['formation']))}</span>" if tf.get("formation") else ""
        move_html = "" if not arr else (
            f'<path d="M{10 + x1 * 4.4:.1f} {10 + y1 * 2.7:.1f}Q{10 + ((x1 + x2) / 2) * 4.4:.1f} {10 + (min(y1, y2) - 8) * 2.7:.1f} {10 + x2 * 4.4:.1f} {10 + y2 * 2.7:.1f}" stroke="#FBBF24" stroke-width="4" stroke-dasharray="8 6" stroke-linecap="round" marker-end="url(#arw)"/>'
            f'<circle cx="{10 + x1 * 4.4:.1f}" cy="{10 + y1 * 2.7:.1f}" r="11" fill="{to_c}" stroke="#fff" stroke-width="2.5"/>'
            f'<text x="{10 + x1 * 4.4:.1f}" y="{10 + y1 * 2.7 + 4:.1f}" text-anchor="middle" fill="{_ctr(to_c)}" font-family="Space Grotesk" font-weight="800" font-size="11">{pnum}</text>'
        )
        spots = "".join(f'<circle cx="{10 + x * 4.4:.1f}" cy="{10 + y * 2.7:.1f}" r="{r * 1.85:.1f}" fill="url(#ht1)"/>' for x, y, r in hs)
        return (
            f'<div class="xm {span_cls}">{_mod_hdr("نقشه حرارتی و نقش جدید", form_html, "#F59E0B")}'
            f'<div class="fc tr-flex-1" dir="ltr"><svg class="psv" viewBox="0 0 460 290" fill="none">'
            f'<defs><radialGradient id="ht1"><stop offset="0" stop-color="{to_c}" stop-opacity=".85"/><stop offset=".55" stop-color="{to_c}" stop-opacity=".32"/><stop offset="1" stop-color="{to_c}" stop-opacity="0"/></radialGradient>'
            f'<marker id="arw" viewBox="0 0 10 10" refX="7" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 1L10 5L0 9Z" fill="#FBBF24"/></marker></defs>'
            f'<rect x="10" y="10" width="440" height="270" rx="14" fill="#071126" stroke="#ffffff2e" stroke-width="2"/>'
            f'<line x1="230" y1="10" x2="230" y2="280" stroke="#ffffff22" stroke-width="1.8"/>'
            f'<circle cx="230" cy="145" r="38" stroke="#ffffff22" stroke-width="1.8"/><circle cx="230" cy="145" r="3" fill="#ffffff44"/>'
            f'<rect x="10" y="72" width="66" height="146" stroke="#ffffff22" stroke-width="1.8"/>'
            f'<rect x="384" y="72" width="66" height="146" stroke="#ffffff22" stroke-width="1.8"/>'
            f'<rect x="424" y="108" width="26" height="74" stroke="#ffffff22" stroke-width="1.5"/>'
            f'<path d="M384 112A36 36 0 0 0 384 178" stroke="#ffffff22" stroke-width="1.8"/>'
            f'<line x1="156" y1="10" x2="156" y2="280" stroke="#ffffff12" stroke-dasharray="5 5"/>'
            f'<line x1="304" y1="10" x2="304" y2="280" stroke="#ffffff12" stroke-dasharray="5 5"/>'
            f'{spots}'
            f'{move_html}'
            f'<text x="382" y="268" text-anchor="end" fill="#94A3B8" font-family="JetBrains Mono" font-size="11" font-weight="700">ATTACKING DIRECTION →</text></svg></div></div>'
        )

    if mid == "valuation":
        vals = (item.get("valuation") or [])[:3]
        if not vals:
            return ""

        def _vbar(lbl: str, cls_k: str, pct: float | None) -> str:
            if pct is None:
                return ""
            n = min(100.0, float(pct))
            tx = f"{fa(f'{n:.1f}')}٪"
            in_b = n >= 68
            return (
                f'<div class="ebr"><span class="ebl">{lbl}</span><div class="ebt">'
                f'<div class="ef{cls_k}" style="width:{n:.1f}%">{f"<span class=evv>{tx}</span>" if in_b else ""}</div>'
                f'{"" if in_b else f"<span class=evv-out>{tx}</span>"}</div></div>'
            )

        def _ev(v: dict[str, Any]) -> str:
            if v.get("ev") is None:
                return ""
            ev = float(v["ev"])
            return f'<div dir="ltr" class="epb">{"+" if ev >= 0 else ""}{esc(fa(f"{ev:.1f}"))}٪ EV</div>'

        rows = "".join(
            f'<div class="er"><div class="tr-minw-0"><div class="et">{esc(fa(v.get("title", "")))}</div><div class="em">{esc(fa(v.get("sub", "")))}</div></div>'
            f'<div class="ebc">{_vbar("ارزش مدل XGPedia", "m", v.get("mPct"))}{_vbar("هزینه / ریسک بازار", "k", v.get("kPct"))}</div>'
            f'<div class="epw {esc(str(v.get("cls", "ed")))}">{_ev(v)}<span class="eps">{esc(fa(v.get("lbl", "")))}</span></div></div>'
            for v in vals
        )
        return f'<div class="xm {span_cls}">{_mod_hdr("ارزش‌گذاری هوشمند انتقال", "<span dir=ltr class=fm style=font-size:15px;font-weight:700;color:#94A3B8>TRANSFER VALUE // MODEL VS MARKET</span>", "#34D399")}<div class="el">{rows}</div></div>'

    if mid == "mvtrend":
        series = _mv_series(item.get("finance"))
        if len(series) < 2:
            return ""
        fvals = [v for v, _ in series]
        labs = [lab for _, lab in series]
        first, last = fvals[0], fvals[-1]
        chg = round(((last - first) / first) * 100) if first > 0 else None
        svg_h = 249 if any(labs) else 205
        mx = max(max(fvals) * 1.18, 1.0)
        w_svg, h_svg, px, py = 900.0, 205.0, 52.0, 34.0
        pw, ph = w_svg - px * 2, h_svg - py * 2
        pts = [(px + i / (len(fvals) - 1) * pw, py + ph - (v / mx) * ph) for i, v in enumerate(fvals)]
        cv = _smooth_path(pts, 0.22)
        area_d = f"{cv} L {pts[-1][0]:.1f} {py + ph:.1f} L {pts[0][0]:.1f} {py + ph:.1f} Z"
        grid = "".join(f'<line x1="{px}" y1="{py + ph * k:.1f}" x2="{w_svg - px}" y2="{py + ph * k:.1f}"/>' for k in (0.0, 0.5, 1.0))
        dots = "".join(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{8.5 if i == len(pts) - 1 else 6}" fill="{to_c if i == len(pts) - 1 else "#38BDF8"}" stroke="#fff" stroke-width="{2.8 if i == len(pts) - 1 else 2}"/>'
            f'<text x="{x:.1f}" y="{y - 15:.1f}" text-anchor="middle" fill="{"#FFF" if i == len(pts) - 1 else "#CBD5E1"}" font-family="Space Grotesk,sans-serif" font-weight="800" font-size="{21 if i == len(pts) - 1 else 18}">€{fvals[i]:g}M</text>'
            + (f'<text x="{x:.1f}" y="{h_svg + 30:.1f}" text-anchor="middle" fill="#94A3B8" font-family="Vazirmatn" font-weight="800" font-size="21">{esc(fa(labs[i]))}</text>' if labs[i] else "")
            for i, (x, y) in enumerate(pts)
        )
        growth = "" if chg is None else f'<span class="tr-pill-em">{"+" if chg >= 0 else ""}{esc(fa(chg))}٪ رشد</span>'
        rt = f'<div class="fi tr-gap-8"><span dir="ltr" class="fm tr-pill-w">€{last:g}M</span>{growth}</div>'
        return (
            f'<div class="xm {span_cls}">{_mod_hdr("روند ارزش‌گذاری در بازار", rt, "#38BDF8")}'
            f'<div class="fc tr-flex-1" dir="ltr"><svg class="psv" viewBox="0 0 900 {svg_h}" fill="none">'
            f'<defs><linearGradient id="mvg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{to_c}" stop-opacity=".44"/><stop offset=".75" stop-color="#38BDF8" stop-opacity=".12"/><stop offset="1" stop-color="#38BDF8" stop-opacity="0"/></linearGradient>'
            f'<linearGradient id="mvl" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="#38BDF8"/><stop offset="1" stop-color="{to_c}"/></linearGradient></defs>'
            f'<g stroke="#ffffff1a" stroke-width="1.5" stroke-dasharray="6 6">{grid}</g>'
            f'<path d="{area_d}" fill="url(#mvg)"/><path d="{cv}" stroke="url(#mvl)" stroke-width="5" fill="none" stroke-linecap="round"/>{dots}</svg></div></div>'
        )

    if mid == "seasonstats":
        stats = (item.get("stats") or [])[:4]
        if not stats:
            return ""
        rows = "".join(
            f'<div class="fcol tr-gap-6"><div class="fbw"><span class="tr-s-lbl">{esc(fa(lb))}</span>'
            f'<div class="fi tr-gap-8"><span class="tr-s-val">{esc(fa(f"{float(val):.2f}"))}</span>'
            f'<span class="tr-s-pct">صدک {esc(fa(pct))}</span></div></div>'
            f'<div class="tr-bar-bg"><div style="width:{int(pct)}%;background:linear-gradient(270deg,{to_c},#38BDF8)"></div></div></div>'
            for lb, val, pct in stats
        )
        return f'<div class="xm {span_cls}">{_mod_hdr("آمار فصل و صدک نخبگان", "<span dir=ltr class=fm style=font-size:15px;font-weight:800;color:#CBD5E1>PER 90 // PERCENTILE</span>", "#E62E45")}<div class="fcol tr-gap-10 tr-my-auto">{rows}</div></div>'

    if mid == "rivals":
        rivs = (item.get("rivals") or [])[:4]
        if not rivs:
            return ""
        def _rv_pct(r: dict[str, Any]) -> str:
            return f'<span class="tr-s-val">{esc(fa(r["prob"]))}٪</span>' if r.get("prob") is not None else ""

        def _rv_bar(r: dict[str, Any]) -> str:
            if r.get("prob") is None:
                return ""
            return f'<div class="tr-bar-bg"><div style="width:{int(r["prob"])}%;background:{r.get("color", "#38BDF8")}"></div></div>'

        rows = "".join(
            f'<div class="fcol tr-gap-6"><div class="fbw"><div class="fi tr-gap-8 tr-minw-0">'
            f'<span class="tr-dot-sm" style="background:{r.get("color", "#38BDF8")}"></span>'
            f'<span class="tr-s-lbl">{esc(fa(r.get("name", "")))}</span>'
            f'<span class="tr-r-tag">{esc(fa(r.get("tag", "")))}</span></div>'
            f'{_rv_pct(r)}</div>'
            f'{_rv_bar(r)}</div>'
            for r in rivs
        )
        return f'<div class="xm {span_cls}">{_mod_hdr("کورس رقبا و احتمال مقصد", "<span dir=ltr class=fm style=font-size:15px;font-weight:800;color:#CBD5E1>TRANSFER RACE</span>", "#A78BFA")}<div class="fcol tr-gap-10 tr-my-auto">{rows}</div></div>'

    if mid == "verdict":
        verd = item.get("verdict") or {}
        if not verd.get("body"):
            return ""
        return (
            f'<div class="xe {span_cls}">'
            f'<svg class="tr-v-wm" viewBox="0 0 240 160" fill="none" stroke="#DCE6F8" stroke-width="2.5">'
            f'<circle cx="120" cy="80" r="66" stroke-dasharray="6 6"/><circle cx="120" cy="80" r="34"/>'
            f'<line x1="120" y1="6" x2="120" y2="154"/><line x1="46" y1="80" x2="194" y2="80"/></svg>'
            f'<div class="fcol tr-flex-1" style="position:relative;z-index:5;justify-content:space-between;gap:8px">'
            f'<div>{_mod_hdr("جمع‌بندی تحریریه XGPedia", "<span dir=ltr class=fm style=font-size:15px;font-weight:800;color:#CBD5E1>SCOUT VERDICT</span>", "#F59E0B")}'
            f'<h4 class="tr-v-title">{esc(fa(verd.get("title", "")))}</h4>'
            f'<p class="tr-v-body">{esc(fa(verd.get("body", "")))}</p></div>'
            f'<div class="tr-v-foot"><span class="tr-dot-sm" style="background:#E62E45"></span><span>{esc(fa(verd.get("tag", "")))}</span></div></div></div>'
        )
    return ""


@with_sample_badge
def render_transfer_radar_html(
    item: dict[str, Any],
    *,
    slide: str = TRANSFER_DEFAULT_SLIDE,
    header_mode: str = TRANSFER_DEFAULT_HEADER,
    fmt: str = "4:5",
    enabled_modules: list[str] | None = None,
    custom_modules: list[dict[str, Any]] | None = None,
) -> str:
    """تولید HTML کامل، ۱۰۰٪ آفلاین و ۱:۱ مطابق transfer radar.html (با کنترل ماژولار کامل)."""
    w, h = TRANSFER_FORMATS.get(fmt, TRANSFER_FORMATS["4:5"])
    is_story = fmt == "9:16"
    is_wide = fmt == "16:9"
    pad_top, pad_bot = (139, 171) if is_story else ((22, 16) if is_wide else (24, 20))

    st_key = str(item.get("status") or "radar").lower()
    st = TRANSFER_STATUSES.get(st_key, TRANSFER_STATUSES["radar"])
    hm = header_mode if header_mode in ("full", "compact") else TRANSFER_DEFAULT_HEADER

    avail_mods, _ = get_transfer_modules(item, slide)
    by_id = {m["id"]: dict(m) for m in avail_mods}
    if custom_modules is not None:
        active_mods = []
        for cm in custom_modules:
            if not cm.get("enabled", True):
                continue
            mid = str(cm.get("id") or "")
            if mid in by_id:
                mobj = by_id[mid]
                want_half = cm.get("span") == "half"
                mobj["span"] = "half" if (want_half and mobj.get("can_half", False)) else "full"
                mobj["half"] = mobj["span"] == "half"
                active_mods.append(mobj)
    elif enabled_modules is not None:
        active_mods = [by_id[mid] for mid in enabled_modules if mid in by_id]
    else:
        active_mods = [m for m in avail_mods if m["enabled"]]

    dense = (fmt == "4:5" and ((hm == "full" and len(active_mods) > 2) or (hm == "compact" and len(active_mods) > 3))) or len(active_mods) > 4

    pl = item.get("player") or {}
    fr = item.get("from") or {}
    to = item.get("to") or {}
    fin = item.get("finance") or {}
    prob = int(item["prob"]) if item.get("prob") is not None else None
    stay_p = int(item["stayProb"]) if item.get("stayProb") is not None else None
    other_p = max(0, 100 - prob - stay_p) if prob is not None and stay_p is not None else None

    fr_c = ensure_dark_bg_contrast(str(fr.get("color") or "#10B981"), bg="#0D1730", min_ratio=4.2)
    to_c = ensure_dark_bg_contrast(str(to.get("color") or st["color"]), bg="#0D1730", min_ratio=4.2)
    fx = fin.get("fixed")
    ad = fin.get("addon") or 0
    fee_str = (f"€{_fm_num(fx)}+{_fm_num(ad)}M" if ad else f"€{_fm_num(fx)}M") if fx is not None else "نامشخص"

    # هدر انتقال ۱:۱ (کامل با قوس پروازی و هاله نشان مقصد یا فشرده)
    if hm == "compact":
        prob_box = "" if prob is None else f'<div class="tr-hc-prob"><span class="tr-hc-plbl">احتمال انجام</span><span class="tr-hc-pval" style="color:{st["tx"]}">{esc(fa(prob))}٪</span></div>'
        hero_html = (
            f'<div class="tr-hero-compact"><div class="tr-hc-grid">'
            f'<div class="fi tr-gap-12 tr-minw-0"><div class="tr-hc-ava" style="border-color:{st["color"]}">{_player_visual(item, 72)}</div>'
            f'<div class="tr-minw-0"><div class="tr-hc-name">{esc(fa(pl.get("name", "")))}</div>'
            f'<div class="fi tr-gap-8"><span class="tr-hc-meta">{esc(fa(pl.get("pos", "")))}</span>'
            f'<span class="tr-pill" style="background:{st["bg"]};border-color:{st["bd"]};color:{st["tx"]}">{esc(st["fa"])}</span></div></div></div>'
            f'<div class="fc tr-gap-10">{_crest_svg(fr, "fc", 60)}<div class="fcol tr-ai-center">'
            f'<svg width="42" height="20" viewBox="0 0 44 22" fill="none"><path d="M40 11H6" stroke="{st["color"]}" stroke-width="3" stroke-dasharray="5 4"/><path d="M13 5L5 11L13 17" stroke="{st["color"]}" stroke-width="3" stroke-linecap="round"/></svg>'
            f'<span dir="ltr" class="fm tr-hc-fee">{fee_str}</span></div>{_crest_svg(to, "tc", 60)}</div>'
            f'{prob_box}'
            f'</div>{_prob_bar(item, st, True)}</div>'
        )
    else:
        c_sz = 110 if is_wide else 124
        m_sz = 172 if is_wide else 200
        r_out = m_sz / 2 - 6
        circ = 2 * math.pi * r_out
        ring_html = "" if prob is None else f'<circle cx="{m_sz / 2}" cy="{m_sz / 2}" r="{r_out:.1f}" stroke="{st["color"]}" stroke-width="9" fill="none" stroke-linecap="round" stroke-dasharray="{circ:.1f}" stroke-dashoffset="{circ * (1 - prob / 100.0):.1f}" style="filter:drop-shadow(0 0 12px {st["color"]}aa)"/>'
        med_pill = "" if prob is None else f'<div class="tr-med-pill" style="border-color:{st["color"]};box-shadow:0 8px 22px {st["color"]}44"><span class="tr-med-pct" style="color:{st["tx"]}">{esc(fa(prob))}٪</span><span class="tr-med-lbl">احتمال انجام</span></div>'
        fit_sc = (item.get("tacticalFit") or {}).get("score")
        cred_sc = (item.get("credibility") or {}).get("score")
        heat = fit_sc or item.get("hotness")
        # D219: داغ بودن شاخص کلیدواژه‌ای خودمان است، نه درصد احتمال
        heat_lbl = "انطباق تاکتیکی" if fit_sc else "شاخص XGPedia"
        heat_val = "" if heat is None else (f"{fa(heat)}٪" if fit_sc else f"{fa(heat)} از {fa(100)}")
        heat_box = "" if heat is None else f'<div class="tr-qbox"><div class="tr-ql">{heat_lbl}</div><div class="tr-qv" style="color:#34D399">{esc(heat_val)}</div></div>'
        cred_box = "" if cred_sc is None else f'<div class="tr-qbox"><div class="tr-ql">اعتبار منابع</div><div class="tr-qv" style="color:#7DD3FC">{esc(fa(cred_sc))}/۱۰۰</div></div>'
        legend_parts = "" if prob is None else f'<span class="fi tr-gap-8"><span class="tr-dot-sm" style="background:{to_c}"></span>انتقال به {esc(fa(to.get("name") or "مقصد"))}: <b>{esc(fa(prob))}٪</b></span>'
        if other_p is not None:
            legend_parts += (
                f'<span class="fi tr-gap-8"><span class="tr-dot-sm" style="background:#64748B"></span>ماندن: <b>{esc(fa(stay_p))}٪</b></span>'
                f'<span class="fi tr-gap-8"><span class="tr-dot-sm" style="background:#334155"></span>سایر مقاصد: <b>{esc(fa(other_p))}٪</b></span>'
            )
        legend_html = f'<div class="fbw tr-p-legend">{legend_parts}</div>' if legend_parts else ""
        en_nm = esc(str(pl.get("nameEn") or "").upper())
        nat_pill = (
            f'<span class="tr-nat-pill">{esc(str(pl.get("flag") or ""))} {esc(fa(pl.get("nat") or ""))}</span>'
            if (pl.get("nat") or pl.get("flag")) else ""
        )
        contract_pill = (
            f'<span class="tr-c-pill">قرارداد تا {esc(fa(pl["contractUntil"]))}</span>'
            if pl.get("contractUntil") else ""
        )
        deal_pill = f'<span class="tr-c-pill" style="background:{st["bg"]};border-color:{st["bd"]};color:{st["tx"]}">{esc(fa(fin.get("dealType") or "انتقال"))}</span>'
        hero_html = (
            f'<div class="fcol tr-gap-12">'
            f'<div class="tr-hero-full">'
            f'<svg class="ov tr-svg-full" viewBox="0 0 980 340" preserveAspectRatio="none" fill="none">'
            f'<defs><linearGradient id="fgrad" x1="820" y1="150" x2="160" y2="150" gradientUnits="userSpaceOnUse">'
            f'<stop offset="0" stop-color="{fr_c}" stop-opacity=".85"/><stop offset=".5" stop-color="{st["color"]}"/><stop offset="1" stop-color="{to_c}"/></linearGradient></defs>'
            f'<path d="M830 155Q490 12 150 155" stroke="url(#fgrad)" stroke-width="3.6" stroke-dasharray="10 8" stroke-opacity=".85"/>'
            f'<circle cx="830" cy="155" r="5" fill="{fr_c}"/><circle cx="150" cy="155" r="5" fill="{to_c}"/>'
            f'<path d="M830 155Q490 42 150 155" stroke="#ffffff14" stroke-width="1.5"/>'
            f'<path d="M168 139L146 156L172 162" stroke="{to_c}" stroke-width="3.5" stroke-linecap="round"/></svg>'
            f'<div class="tr-hf-grid">'
            f'<div class="tr-club-col"><span class="tr-c-tag">باشگاه فعلی</span>{_crest_svg(fr, "ff", c_sz)}'
            f'<div class="tr-c-name">{esc(fa(fr.get("name") or "باشگاه فعلی"))}</div>'
            f'<div class="tr-c-sub">{esc(fa(fr.get("sub") or ""))}</div>{contract_pill}</div>'
            f'<div class="tr-mid-col">'
            f'<div class="tr-medallion" style="width:{m_sz}px;height:{m_sz}px">'
            f'<svg class="tr-med-ring" viewBox="0 0 {m_sz} {m_sz}"><circle cx="{m_sz / 2}" cy="{m_sz / 2}" r="{r_out:.1f}" stroke="#ffffff1a" stroke-width="9" fill="none"/>'
            f'{ring_html}</svg>'
            f'<div class="tr-med-inner" style="width:{m_sz - 24}px;height:{m_sz - 24}px">{_player_visual(item, m_sz - 24)}</div>'
            f'{med_pill}</div>'
            f'<h1 class="tr-pl-name">{esc(fa(pl.get("name", "")))}</h1>'
            f'<div class="tr-pl-meta">{f"<span dir=ltr class=fm style=color:#E2E8F0>{en_nm}</span> | " if en_nm else ""}{esc(fa(pl.get("pos", "")))}{f" | {fa(pl["age"])} ساله" if pl.get("age") else ""} {nat_pill}</div>'
            f'<div class="tr-q-row">'
            f'<div class="tr-qbox"><div class="tr-ql">بسته مالی</div><div dir="ltr" class="fm tr-qv">{fee_str}</div></div>'
            f'{heat_box}'
            f'{cred_box}'
            f'</div></div>'
            f'<div class="tr-club-col"><span class="tr-c-tag" style="background:{to_c}29;border-color:{to_c}88;color:#FFF">مقصد احتمالی</span>'
            f'<div style="position:relative;display:flex;align-items:center;justify-content:center">'
            f'<div style="position:absolute;inset:-8px;border-radius:999px;background:{to_c};filter:blur(28px);opacity:.35"></div>'
            f'<div style="position:relative">{_crest_svg(to, "tf", c_sz)}</div></div>'
            f'<div class="tr-c-name">{esc(fa(to.get("name") or "مقصد احتمالی"))}</div>'
            f'<div class="tr-c-sub">{esc(fa(to.get("sub") or ""))}</div>{deal_pill}</div>'
            f'</div></div>'
            f'{_prob_bar(item, st, False)}'
            f'{legend_html}</div>'
        )

    mods_html = "".join(_render_module(m, item, st, is_wide=is_wide) for m in active_mods)
    cx_bg, cy_bg = w // 2, (h // 2 if is_wide else 330)

    from src.xgpedia.render.card_kit.helpers import is_sample_preset
    from src.xgpedia.render.card_kit.unified_shell import (
        build_unified_footer,
        build_unified_header,
        render_shell_document,
        shell_stage_sides_px,
    )

    sides = shell_stage_sides_px(fmt)
    ambient = (
        f"radial-gradient(circle at 85% 26%,{fr_c}36,transparent 46%),"
        f"radial-gradient(circle at 15% 26%,{to_c}42,transparent 48%),"
        f"radial-gradient(circle at 50% 30%,{st['color']}26,transparent 54%)"
    )
    status_pill = f'<span class="tr-hdr-st" style="background:{st["bg"]};border-color:{st["bd"]};color:{st["tx"]}">{esc(st["fa"])}</span>'
    line2_html = (
        f'<span>{esc(fa(item.get("window", "پنجره نقل‌وانتقالات")))}</span>'
        '<span class="hd-sep">|</span>'
        f'<span>{esc(fa(item.get("updated", "رصد زنده")))}</span>'
        + (f'<span class="tr-tier-top">{esc(fa(item["tierBadge"]))}</span>' if item.get("tierBadge") else "")
    )
    header_html = build_unified_header(
        league_title="رادار نقل‌وانتقالات",
        round_text="",
        extra_line1_html=status_pill,
        line2_html=line2_html,
        league_icon="radar",
    )
    micro_tag = f"{str(item.get('windowEn', 'TRANSFER RADAR')).upper()} // {st['en']}" + (f" // {item['dealCode']}" if item.get("dealCode") else "")
    footer_html = build_unified_footer(
        micro_tag=micro_tag,
        source=str(item.get("source") or "XGPedia Desk"),
    )
    stage_inner = (
        f'<section class="tr-w-hero">{hero_html}</section><section class="tr-w-mods">{mods_html}</section>'
        if is_wide
        else f'<section>{hero_html}</section><section class="tr-mods-v">{mods_html}</section>'
    )
    body_html = f'<main class="{"tr-stage-w" if is_wide else "tr-stage-v"}">{stage_inner}</main>'
    extra_css = f"""
.fi{{display:flex;align-items:center}}.fc{{display:flex;align-items:center;justify-content:center}}
.fbw{{display:flex;align-items:center;justify-content:space-between}}.fcol{{display:flex;flex-direction:column}}
.ov{{position:absolute;inset:0;pointer-events:none}}.tr-svg-full{{width:100%;height:100%}}
.tr-flex-1{{flex:1}}.tr-minw-0{{min-width:0}}.tr-my-auto{{margin:auto 0}}.tr-ai-center{{align-items:center}}
.tr-gap-6{{gap:6px}}.tr-gap-8{{gap:8px}}.tr-gap-10{{gap:10px}}.tr-gap-12{{gap:12px}}
.tr-hdr-st{{padding:4px 15px;border-radius:999px;font-size:18px;font-weight:900;border:1px solid;flex-shrink:0}}
.tr-tier-top{{padding:2px 11px;border-radius:999px;background:rgba(16,185,129,.20);border:1px solid rgba(16,185,129,.45);color:var(--xg-pos);font-size:15px;font-weight:800;flex-shrink:0}}
.tr-stage-v{{position:relative;z-index:10;flex:1;padding:8px {sides}px;display:flex;flex-direction:column;justify-content:space-between;gap:{10 if dense else 13}px;min-height:0;overflow:hidden}}
.tr-stage-w{{position:relative;z-index:10;flex:1;padding:8px {sides}px;display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:24px;min-height:0;overflow:hidden}}
.tr-w-hero{{grid-column:span 5;display:flex;flex-direction:column;justify-content:center;min-height:0}}
.tr-w-mods{{grid-column:span 7;display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:min-content;gap:12px;align-content:start;min-height:0;overflow:hidden}}
.tr-mods-v{{flex:1;display:grid;grid-template-columns:1fr 1fr;grid-auto-rows:1fr;gap:{10 if dense else 13}px;min-height:0;overflow:hidden}}
.tr-hero-full{{position:relative;border-radius:28px;background:transparent !important;border:1.5px solid rgba(255,255,255,.15);padding:16px 22px;overflow:hidden;box-shadow:0 25px 50px -12px rgba(0,0,0,.25)}}
.tr-hf-grid{{position:relative;z-index:10;display:grid;grid-template-columns:3fr 6fr 3fr;align-items:center;gap:10px}}
.tr-club-col{{display:flex;flex-direction:column;align-items:center;text-align:center;gap:6px}}
.tr-c-tag{{padding:3px 12px;border-radius:999px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.15);font-size:14.5px;font-weight:800;color:var(--xg-text-secondary)}}
.tr-c-name{{font-size:23px;font-weight:900;color:#FFFFFF;line-height:1.15}}
.tr-c-sub{{font-size:14px;font-weight:700;color:var(--xg-text-muted)}}
.tr-c-pill{{margin-top:2px;padding:3px 11px;border-radius:8px;background:#050B18;border:1px solid var(--xg-border);font-size:13.5px;font-weight:800;color:var(--xg-text-secondary)}}
.tr-mid-col{{display:flex;flex-direction:column;align-items:center;text-align:center}}
.tr-medallion{{position:relative;display:flex;align-items:center;justify-content:center;margin-bottom:8px}}
.tr-med-ring{{position:absolute;inset:0;width:100%;height:100%;transform:rotate(-90deg)}}
.tr-med-inner{{border-radius:999px;overflow:hidden;border:2px solid rgba(255,255,255,.25);background:#070D1D}}
.tr-med-pill{{position:absolute;bottom:-11px;left:50%;transform:translateX(-50%);padding:4px 15px;border-radius:999px;background:#060C1C;border:2px solid;display:flex;align-items:center;gap:7px;white-space:nowrap}}
.tr-med-pct{{font-size:24px;font-weight:900;line-height:1}}.tr-med-lbl{{font-size:14px;font-weight:800;color:#E2E8F0}}
.tr-pl-name{{font-size:{36 if is_wide else 42}px;font-weight:900;color:#FFFFFF;line-height:1.08;margin-top:10px}}
.tr-pl-meta{{font-size:16px;font-weight:700;color:var(--xg-text-secondary);margin-top:4px;display:flex;flex-wrap:wrap;align-items:center;justify-content:center;gap:6px}}
.tr-nat-pill{{padding:2px 9px;border-radius:8px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.15);color:#FFFFFF;font-size:14.5px;font-weight:800}}
.tr-q-row{{display:grid;grid-template-columns:repeat(3,1fr);gap:8px;width:100%;max-width:430px;margin-top:10px}}
.tr-qbox{{border-radius:14px;background:rgba(7,15,34,.90);border:1px solid var(--xg-border);padding:7px 8px;text-align:center}}
.tr-ql{{font-size:12.5px;font-weight:700;color:var(--xg-text-muted)}}.tr-qv{{font-size:19.5px;font-weight:900;color:#FFFFFF;margin-top:2px}}
.tr-hero-compact{{border-radius:var(--xg-card-radius);background:rgba(11,22,47,.92);border:1.5px solid rgba(255,255,255,.15);padding:14px 20px;display:flex;flex-direction:column;gap:10px}}
.tr-hc-grid{{display:grid;grid-template-columns:5fr 4fr 3fr;align-items:center;gap:10px}}
.tr-hc-ava{{width:72px;height:72px;border-radius:16px;overflow:hidden;border:2px solid;flex-shrink:0}}
.tr-hc-name{{font-size:28px;font-weight:900;color:#FFFFFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tr-hc-meta{{font-size:15px;font-weight:700;color:var(--xg-text-secondary)}}
.tr-hc-fee{{font-size:16.5px;font-weight:900;color:#FFFFFF}}
.tr-hc-prob{{padding:6px 14px;border-radius:14px;background:#060D1E;border:1px solid rgba(255,255,255,.15);text-align:center;justify-self:end}}
.tr-hc-plbl{{display:block;font-size:12.5px;font-weight:700;color:var(--xg-text-muted)}}.tr-hc-pval{{font-size:30px;font-weight:900;line-height:1}}
.pc{{width:100%;height:46px;border-radius:999px;overflow:hidden;display:flex;background:#0f172aeb;border:2px solid #ffffff2e;box-shadow:inset 0 2px 8px rgba(0,0,0,.45)}}
.pcc{{height:32px;border-width:1.5px}}.ps{{height:100%;display:flex;align-items:center;justify-content:center;font-weight:900;font-size:21px;white-space:nowrap}}
.pcc .ps{{font-size:16px}}.tr-p-legend{{padding:0 6px;font-size:16px;font-weight:700;color:var(--xg-text-secondary)}}
.xm,.xe{{justify-content:space-between;padding:{'11px 16px' if dense else '14px 22px'}}}
.xb{{border-radius:14px;background:rgba(255,255,255,.05);border:1px solid var(--xg-border);padding:{'8px 10px' if dense else '10px 12px'};text-align:center}}
.tr-w-full,.tr-span-2,.mf:last-child:nth-child(odd){{grid-column:1/-1}}.mf,.tr-span-1{{grid-column:span 1;min-width:0}}
.tr-mbar{{width:7px;height:22px;border-radius:99px;flex-shrink:0}}.mt{{font-size:{20 if dense else 22}px;font-weight:900;color:#FFFFFF;line-height:1}}
.tr-pill{{padding:3px 12px;border-radius:10px;border:1px solid;font-size:15px;font-weight:800;white-space:nowrap}}
.tr-pill-em{{padding:3px 12px;border-radius:10px;background:rgba(16,185,129,.20);border:1px solid rgba(52,211,153,.45);color:var(--xg-pos);font-size:14.5px;font-weight:800}}
.tr-pill-w{{padding:3px 11px;border-radius:10px;background:rgba(255,255,255,.08);border:1px solid rgba(255,255,255,.14);color:#FFF;font-size:18px;font-weight:900}}
.tr-pipe-wrap{{position:relative;margin:auto 0;padding:8px 0}}
.tr-pipe-bar{{position:absolute;top:29px;right:8%;left:8%;height:6px;border-radius:99px;background:rgba(255,255,255,.12);overflow:hidden}}
.tr-pipe-fill{{height:100%;border-radius:99px}}
.tr-pipe-grid{{position:relative;z-index:10;display:grid;grid-template-columns:repeat(5,1fr);gap:6px}}
.tr-st-col{{display:flex;flex-direction:column;align-items:center;text-align:center}}
.tr-st-dot{{position:relative;width:44px;height:44px;border-radius:999px;border:2px solid;display:flex;align-items:center;justify-content:center;font-size:19px;font-weight:900}}
.tr-pulse-ring{{position:absolute;inset:-8px;border-radius:999px;border:2px solid;opacity:.65}}
.tr-st-fa{{font-size:17px;font-weight:900;margin-top:8px}}.tr-st-en{{font-size:11.5px;font-weight:700;margin-top:2px}}
.tr-pkg-grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px;margin:auto 0}}
.tr-k-l{{font-size:{13 if dense else 14.5}px;font-weight:700;color:var(--xg-text-muted)}}.tr-k-v{{font-size:{22 if dense else 26}px;font-weight:900;color:#FFFFFF;margin-top:3px;line-height:1.15}}.tr-k-s{{font-size:{12 if dense else 13.5}px;font-weight:700;color:var(--xg-text-secondary);margin-top:3px}}
.tr-pay-wrap{{margin-top:6px;flex-shrink:0}}.tr-pay-lbl{{font-size:13.5px;font-weight:700;color:var(--xg-text-secondary);margin-bottom:4px}}
.tr-pay-bar{{width:100%;height:14px;border-radius:999px;overflow:hidden;display:flex;background:#091124;border:1px solid rgba(255,255,255,.18);flex-shrink:0}}
.mf .tr-pkg-grid{{grid-template-columns:1fr 1fr;gap:7px}}.mf .tr-pkg-grid .xb:last-child{{grid-column:1/-1}}
.mf .tr-k-v{{font-size:19px}}.mf .mt{{font-size:18.5px}}.mf .tr-v-title{{font-size:18.5px}}.mf .tr-v-body{{font-size:16px;line-height:1.5}}
.tr-cred-row{{display:flex;align-items:center;justify-content:space-between;gap:10px;text-align:right}}
.tr-tier-pill{{padding:2px 8px;border-radius:6px;background:rgba(16,185,129,.20);border:1px solid rgba(52,211,153,.50);color:var(--xg-pos);font-size:12.5px;font-weight:800;flex-shrink:0}}
.tr-cred-name{{font-size:18.5px;font-weight:900;color:#FFFFFF;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tr-cred-sub{{font-size:13.5px;font-weight:700;color:var(--xg-text-muted);margin-top:2px}}
.tr-cred-r{{text-align:left;flex-shrink:0}}.tr-cred-pct{{font-size:20px;font-weight:900;color:#FFFFFF}}
.tr-mini-bar{{width:76px;height:7px;border-radius:99px;background:rgba(255,255,255,.12);overflow:hidden;margin-top:4px}}.tr-mini-bar div{{height:100%;border-radius:99px}}
.el{{display:flex;flex-direction:column;gap:9px;margin:auto 0}}
.er{{display:grid;grid-template-columns:minmax(0,.95fr) minmax(0,1.45fr) auto;align-items:center;gap:14px;padding:11px 15px;border-radius:16px;background:#161b2ed6;border:1px solid #ffffff17}}
.et{{font-size:19px;font-weight:900;color:var(--xg-text)}}.em{{font-size:13.5px;font-weight:600;color:var(--xg-text-muted);margin-top:3px}}
.ebc{{display:flex;flex-direction:column;gap:7px}}.ebr{{display:flex;align-items:center;gap:8px}}
.ebl{{width:108px;font-size:13px;font-weight:700;color:var(--xg-text-secondary);text-align:right;flex-shrink:0}}
.ebt{{flex:1;height:19px;border-radius:99px;background:#262B3D;overflow:hidden;direction:ltr;display:flex;align-items:center}}
.efm{{height:100%;background:linear-gradient(90deg,#2EB7EB,#40C8F5);border-radius:99px;display:flex;align-items:center;justify-content:flex-end;padding-right:7px}}
.efk{{height:100%;background:#696F7D;border-radius:99px;display:flex;align-items:center;justify-content:flex-end;padding-right:7px}}
.evv{{font-size:12px;font-weight:900;color:#04111F;white-space:nowrap}}.efk .evv{{color:#FFFFFF}}.evv-out{{font-size:12px;font-weight:900;color:#7DD3FC;padding-left:6px;white-space:nowrap}}
.epw{{min-width:130px;text-align:center}}.epb{{padding:6px 11px;border-radius:11px;font-size:18.5px;font-weight:900;border:1.5px solid var(--ebd);background:var(--eb);color:var(--ec)}}
.eps{{display:block;font-size:13px;font-weight:800;margin-top:3px;color:var(--ec)}}
.eh{{--eb:#10b9812b;--ebd:#34d3997a;--ec:#34D399}}.ed{{--eb:#38bdf829;--ebd:#38bdf875;--ec:#38BDF8}}.ew{{--eb:#f59e0b29;--ebd:#fbbf2475;--ec:#FBBF24}}.erisk{{--eb:#e62e452b;--ebd:#f43f5e7a;--ec:#FB7185}}
.rs,.psv{{width:100%;height:auto;max-height:{220 if (dense or is_wide) else 260}px}}
.tr-s-lbl{{font-size:18px;font-weight:800;color:#F1F5F9}}.tr-s-val{{font-size:20px;font-weight:900;color:#FFFFFF}}
.tr-s-pct{{padding:2px 9px;border-radius:8px;background:rgba(16,185,129,.20);color:var(--xg-pos);font-size:13.5px;font-weight:800}}
.tr-r-tag{{font-size:13.5px;font-weight:700;color:var(--xg-text-muted);white-space:nowrap;overflow:hidden;text-overflow:ellipsis}}
.tr-bar-bg{{width:100%;height:12px;border-radius:99px;background:rgba(255,255,255,.10);overflow:hidden}}.tr-bar-bg div{{height:100%;border-radius:99px}}
.tr-dot-sm{{width:10px;height:10px;border-radius:999px;flex-shrink:0}}
.tr-v-wm{{position:absolute;left:18px;bottom:14px;width:155px;height:auto;opacity:.09;pointer-events:none}}
.tr-v-title{{font-size:{21 if dense else 24}px;font-weight:900;color:#FCD34D;line-height:1.3;margin-bottom:6px}}
.tr-v-body{{font-size:{18 if dense else 20}px;font-weight:600;color:#F1F5F9;line-height:1.58}}
.tr-v-foot{{padding-top:8px;border-top:1px solid var(--xg-border);display:flex;align-items:center;gap:8px;font-size:16px;font-weight:800;color:#F1F5F9}}
"""
    return render_shell_document(
        title=f"XGPedia • {fa(pl.get('name', 'Transfer Radar'))}",
        fmt=fmt,
        header_html=header_html,
        body_html=body_html,
        footer_html=footer_html,
        extra_css=extra_css,
        ambient_css=ambient,
        show_pitch=False,
        is_sample=is_sample_preset(item),
        card_id="transfer_radar",
        bg_overlay_html=(
            f'<svg class="bg-layer" width="{w}" height="{h}" viewBox="0 0 {w} {h}" fill="none">'
            f'<defs><linearGradient id="swg" x1="{cx_bg}" y1="{cy_bg}" x2="{cx_bg + 240}" y2="{cy_bg - 210}" gradientUnits="userSpaceOnUse">'
            '<stop offset="0" stop-color="#E62E45" stop-opacity=".20"/><stop offset="1" stop-color="#E62E45" stop-opacity="0"/>'
            '</linearGradient></defs>'
            f'<circle cx="{cx_bg}" cy="{cy_bg}" r="155" stroke="#F8FAFC" stroke-opacity=".11" stroke-width="1.3"/>'
            f'<circle cx="{cx_bg}" cy="{cy_bg}" r="235" stroke="#E62E45" stroke-opacity=".22" stroke-width="1.3" stroke-dasharray="4 7"/>'
            f'<path d="M{cx_bg} {cy_bg}L{cx_bg} {cy_bg - 235}A235 235 0 0 1 {cx_bg + 204} {cy_bg - 118}Z" fill="url(#swg)"/>'
            '</svg>'
        ),
    )

def build_transfer_caption(item: dict[str, Any]) -> str:
    """تولید کپشن فارسی کامل و غیرتکراری برای کارت رادار نقل‌وانتقالات."""
    verd = item.get("verdict") if isinstance(item.get("verdict"), dict) else {}
    pl = item.get("player") or {}
    fr = item.get("from") or {}
    to = item.get("to") or {}
    fin = item.get("finance") or {}
    st = TRANSFER_STATUSES.get(str(item.get("status") or "radar").lower(), TRANSFER_STATUSES["radar"])

    parts: list[str] = []
    if verd.get("body"):
        parts.append(fa(str(verd["body"]).strip()))
    meta_bits = []
    if fr.get("name") and to.get("name"):
        meta_bits.append(f"مسیر انتقال: {fa(fr['name'])} ← {fa(to['name'])}")
    if fin.get("fixed") is not None:
        ad = fin.get("addon") or 0
        meta_bits.append(f"بسته مالی: €{_fm_num(fin['fixed'])}" + (f"+{_fm_num(ad)}M" if ad else "M"))
    pct = f" ({fa(item['prob'])}٪)" if item.get("prob") is not None else ""
    meta_bits.append(f"وضعیت: {st['fa']}{pct}")
    if meta_bits:
        parts.append("📡 " + " | ".join(meta_bits))
    if verd.get("tag"):
        parts.append(f"🔎 {fa(str(verd['tag']).strip())}")
    if not parts:
        parts.append(f"رصد نقل‌وانتقالاتی {fa(pl.get('name', ''))}")
    return "\n\n".join(parts)
