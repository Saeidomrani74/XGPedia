"""موتور ساخت ویوئر تعاملی آفلاین برای ۲۵ فایل `design_masters/*.html` و گالری مرکزی `index.html` (`v0.86.0`).

ویژگی‌ها:
  - ۱۰۰٪ آفلاین روی `file:///` (بدون CDN خارجی و بدون نیاز به سرور محلی)
  - اشتراک‌گذاری یک‌بارهٔ فونت‌ها در `design_masters/_assets/fonts.css` + استخر یکتا برای Data URIهای تکراری هر فایل
  - نمایش **همهٔ پریست‌ها**، **همهٔ اسلایدها/تم‌ها/چیدمان‌ها**، **هر ۳ فرمت (`4:5`, `9:16`, `16:9`)** و **کنترل زندهٔ روشن/خاموش ماژول‌ها (`.xm`/`.xe`)**
  - حفظ کامل نشانگرهای دیزاین‌سیستم (`data-xg-design-system="1.0"`, `Vazirmatn`, `dir="rtl"`) و گالری مرکزی `index.html`.
"""
from __future__ import annotations

import html as _html
import json
import re
from typing import Any

from src.xgpedia.render.card_kit.design_tokens import DESIGN_SYSTEM_ATTR, DESIGN_SYSTEM_VERSION, FORMATS

_FONTS_STYLE_RE = re.compile(r'<style\s+id="xgpedia-fonts"[^>]*>.*?</style>', re.S | re.I)
_DATA_URI_RE = re.compile(r"data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]{250,}")

CARD_CATALOG_META: dict[str, dict[str, str]] = {
    "pre_match": {"fa": "پیش‌بازی ماژولار", "cat": "مسابقه", "kind": "ماژولار"},
    "post_match": {"fa": "پس‌ازبازی ماژولار", "cat": "مسابقه", "kind": "ماژولار"},
    "standings": {"fa": "جدول رده‌بندی", "cat": "لیگ و جدول", "kind": "ماژولار"},
    "form_power": {"fa": "قدرت فرم در برابر جدول", "cat": "لیگ و جدول", "kind": "ماژولار"},
    "top_scorers": {"fa": "برترین گلزنان و پاس‌گل", "cat": "لیگ و جدول", "kind": "ماژولار"},
    "matchday_results": {"fa": "نتایج هفته", "cat": "لیگ و جدول", "kind": "ماژولار"},
    "live_ticker": {"fa": "تیکر زنده و بین‌دونیمه", "cat": "مسابقه", "kind": "ماژولار"},
    "shotmap_xg": {"fa": "نقشهٔ شوت و مومنتوم xG", "cat": "مسابقه", "kind": "ماژولار"},
    "lineup_injuries": {"fa": "ترکیب احتمالی و غایبان", "cat": "مسابقه", "kind": "ماژولار"},
    "matchweek_wrapup": {"fa": "خلاصهٔ هفته", "cat": "لیگ و جدول", "kind": "ماژولار"},
    "player_card": {"fa": "پروفایل بازیکن", "cat": "بازیکن و تقابل", "kind": "ماژولار"},
    "player_fc27": {"fa": "کارت کلکسیونی FC27", "cat": "بازیکن و تقابل", "kind": "ماژولار"},
    "h2h_players": {"fa": "مقایسهٔ دو بازیکن", "cat": "بازیکن و تقابل", "kind": "ماژولار"},
    "h2h_teams": {"fa": "مقایسهٔ دو تیم", "cat": "بازیکن و تقابل", "kind": "ماژولار"},
    "players_rating": {"fa": "نمرات بازیکنان مسابقه", "cat": "بازیکن و تقابل", "kind": "ماژولار"},
    "value_radar": {"fa": "رادار ارزش و +EV", "cat": "تحلیل و بازار", "kind": "ماژولار"},
    "transfer_radar": {"fa": "رادار نقل‌وانتقالات", "cat": "تحلیل و بازار", "kind": "ماژولار"},
    "injury_lab": {"fa": "آزمایشگاه مصدومیت", "cat": "تحلیل و بازار", "kind": "ماژولار"},
    "news": {"fa": "خبر فوری و تحریریه", "cat": "تحریریه و تعاملی", "kind": "اسلایدی + ماژولار"},
    "quote": {"fa": "نقل‌قول ستاره‌ها", "cat": "تحریریه و تعاملی", "kind": "۵ اسلاید"},
    "debate": {"fa": "مناظرهٔ فوتبالی", "cat": "تحریریه و تعاملی", "kind": "۵ اسلاید"},
    "number_of_day": {"fa": "عدد روز فوتبال", "cat": "تحریریه و تعاملی", "kind": "۵ اسلاید"},
    "on_this_day": {"fa": "در چنین روزی", "cat": "تحریریه و تعاملی", "kind": "۴ پوستر × ۳ تم"},
    "birthday": {"fa": "تولدت مبارک اسطوره", "cat": "تحریریه و تعاملی", "kind": "۳ سبک + ۶ ماژول"},
    "this_or_that": {"fa": "این یا اون؟", "cat": "تحریریه و تعاملی", "kind": "۴ موتور گرافیکی"},
    "special_poster": {"fa": "پوسترهای ویژه (دربی/فینال/Matchday)", "cat": "پوستر و هویت بصری", "kind": "۵ قالب × زیربرند"},
}


def strip_inline_fonts(html_str: str, *, fonts_href: str = "_assets/fonts.css") -> str:
    """حذف فونت‌های Base64 تکراری و جایگزینی با لینک نسبی آفلاین `_assets/fonts.css`."""
    link_tag = f'<link rel="stylesheet" href="{fonts_href}">'
    if _FONTS_STYLE_RE.search(html_str):
        return _FONTS_STYLE_RE.sub(link_tag, html_str, count=1)
    return html_str


def _dedupe_variant_assets(variants: list[dict[str, Any]]) -> tuple[list[str], list[dict[str, Any]]]:
    """استخراج Data URIهای تکراری بین پریست‌ها و اسلایدهای یک کارت به استخر مشترک."""
    pool: list[str] = []
    idx_map: dict[str, int] = {}

    def _repl(m: re.Match[str]) -> str:
        val = m.group(0)
        idx = idx_map.get(val)
        if idx is None:
            idx = len(pool)
            idx_map[val] = idx
            pool.append(val)
        return f"__XG_ASSET_{idx}__"

    compact: list[dict[str, Any]] = []
    for v in variants:
        c = dict(v)
        c["html"] = _DATA_URI_RE.sub(_repl, str(v["html"]))
        compact.append(c)
    return pool, compact


def build_interactive_master_html(
    *,
    card_id: str,
    variants: list[dict[str, Any]],
    asset_mode: str = "shared",
) -> str:
    """ساخت صفحهٔ HTML تعاملی آفلاین با نوار انتخاب پریست، اسلاید/سبک، فرمت و تیک زندهٔ ماژول‌ها."""
    meta = CARD_CATALOG_META.get(card_id, {"fa": card_id, "cat": "کارت", "kind": "ماژولار"})
    processed: list[dict[str, Any]] = []
    for v in variants:
        h = str(v["html"])
        if asset_mode == "shared":
            h = strip_inline_fonts(h, fonts_href="_assets/fonts.css")
        fmt = str(v.get("fmt") or "4:5")
        w, ht = FORMATS.get(fmt, FORMATS["4:5"])
        processed.append(
            {
                "id": str(v["id"]),
                "group": str(v.get("group") or "preset"),
                "label": str(v["label"]),
                "fmt": fmt,
                "w": w,
                "h": ht,
                "html": h,
            }
        )

    asset_pool, compact_variants = _dedupe_variant_assets(processed)
    payload_json = json.dumps(
        {"card_id": card_id, "assets": asset_pool, "variants": compact_variants},
        ensure_ascii=False,
    ).replace("</", "<\\/")

    fonts_link = '<link rel="stylesheet" href="_assets/fonts.css">' if asset_mode == "shared" else ""
    title_fa = _html.escape(meta["fa"])
    kind_fa = _html.escape(meta["kind"])

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" {DESIGN_SYSTEM_ATTR} data-xg-card="{_html.escape(card_id)}" data-xg-showcase="interactive">
<head>
<meta charset="UTF-8">
<meta name="color-scheme" content="only dark">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title_fa} — XGPedia Design Master (DS v{DESIGN_SYSTEM_VERSION})</title>
{fonts_link}
<style>
:root{{--xg-bg:#0D1730;--xg-brand:#E62E45;--xg-surface:#132145;--xg-border:rgba(248,250,252,0.14);--xg-text:#F8FAFC;--xg-muted:#94A3B8}}
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#070E1F;color:var(--xg-text);font-family:'Vazirmatn',system-ui,sans-serif;min-height:100vh;display:flex;flex-direction:column}}
.xg-bar{{position:sticky;top:0;z-index:100;background:rgba(10,18,38,0.96);backdrop-filter:blur(10px);
  border-bottom:1px solid var(--xg-border);padding:10px 18px;display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:10px}}
.xg-bar-left,.xg-bar-right{{display:flex;flex-wrap:wrap;align-items:center;gap:8px}}
.xg-back{{text-decoration:none;color:#F8FAFC;background:rgba(230,46,69,0.2);border:1px solid rgba(230,46,69,0.55);
  padding:5px 12px;border-radius:999px;font-size:13px;font-weight:800}}
.xg-title{{font-size:16px;font-weight:900;color:#FFFFFF}}
.xg-badge{{font-size:12px;font-weight:800;color:#FDE68A;background:rgba(245,196,81,0.14);border:1px solid rgba(245,196,81,0.4);padding:3px 10px;border-radius:999px}}
.xg-ctrl-row{{background:#0B142B;border-bottom:1px solid var(--xg-border);padding:8px 18px;display:flex;flex-wrap:wrap;align-items:center;gap:10px}}
.xg-grp-lbl{{font-size:12px;font-weight:800;color:#94A3B8;margin-left:4px}}
.xg-btn{{cursor:pointer;font-family:inherit;font-size:12.5px;font-weight:700;color:#CBD5E1;background:#132145;
  border:1px solid rgba(248,250,252,0.15);border-radius:10px;padding:5px 11px;transition:all .15s}}
.xg-btn:hover{{border-color:rgba(230,46,69,0.65);color:#FFFFFF}}
.xg-btn.active{{background:#E62E45;border-color:#FF7B8D;color:#FFFFFF;font-weight:900}}
.xg-mod-chip{{display:inline-flex;align-items:center;gap:5px;cursor:pointer;font-size:12px;font-weight:700;color:#E2E8F0;
  background:rgba(56,189,248,0.12);border:1px solid rgba(56,189,248,0.35);border-radius:999px;padding:4px 10px}}
.xg-mod-chip input{{accent-color:#E62E45}}
.xg-ctrl-row{{overflow-x:auto;flex-wrap:nowrap;-webkit-overflow-scrolling:touch}}
.xg-stage-wrap{{flex:1;position:relative;overflow:hidden;touch-action:none;cursor:grab;min-height:62vh;
  background:radial-gradient(circle at 50% 45%,#101E42 0%,#070E1F 72%);user-select:none}}
.xg-stage-wrap.dragging{{cursor:grabbing}}
.xg-frame-shell{{position:absolute;left:50%;top:50%;box-shadow:0 24px 64px rgba(0,0,0,0.78);border-radius:16px;
  overflow:hidden;transform-origin:center center;will-change:transform}}
iframe#xg-card-frame{{display:block;border:none;background:#0D1730;pointer-events:none}}
body.raw-mode .xg-bar,body.raw-mode .xg-ctrl-row{{display:none}}
body.raw-mode .xg-stage-wrap{{padding:0}}
body.raw-mode .xg-frame-shell{{border-radius:0;box-shadow:none}}
</style>
</head>
<body>
<div class="xg-bar">
  <div class="xg-bar-left">
    <a class="xg-back" href="index.html">← گالری ۲۶ کارت</a>
    <span class="xg-title">{title_fa}</span>
    <span class="xg-badge">{kind_fa}</span>
    <span class="xg-badge" dir="ltr">DS v{DESIGN_SYSTEM_VERSION}</span>
  </div>
  <div class="xg-bar-right">
    <span id="xg-dim-badge" class="xg-badge" dir="ltr">1080×1350</span>
    <button class="xg-btn" id="xg-zoom-out" type="button" title="کوچک‌نمایی">−</button>
    <button class="xg-btn active" id="xg-zoom-fit" type="button" title="تناسب با صفحه">Fit</button>
    <button class="xg-btn" id="xg-zoom-in" type="button" title="بزرگ‌نمایی">+</button>
    <button class="xg-btn" id="xg-zoom-btn" type="button">100%</button>
    <button class="xg-btn" id="xg-raw-btn" type="button">نمای خام</button>
  </div>
</div>
<div class="xg-ctrl-row" id="xg-preset-row"></div>
<div class="xg-ctrl-row" id="xg-slide-row" style="display:none"></div>
<div class="xg-ctrl-row" id="xg-fmt-row"></div>
<div class="xg-ctrl-row" id="xg-mod-row" style="display:none"></div>
<div class="xg-stage-wrap" id="xg-stage-wrap">
  <div class="xg-frame-shell" id="xg-frame-shell">
    <iframe id="xg-card-frame" title="{title_fa}"></iframe>
  </div>
</div>
<script id="xg-showcase-data" type="application/json">{payload_json}</script>
<script>
(() => {{
  const DATA = JSON.parse(document.getElementById("xg-showcase-data").textContent);
  const frame = document.getElementById("xg-card-frame");
  const shell = document.getElementById("xg-frame-shell");
  const dimBadge = document.getElementById("xg-dim-badge");
  const presetRow = document.getElementById("xg-preset-row");
  const slideRow = document.getElementById("xg-slide-row");
  const fmtRow = document.getElementById("xg-fmt-row");
  const modRow = document.getElementById("xg-mod-row");
  const stageWrap = document.getElementById("xg-stage-wrap");
  const zoomOutBtn = document.getElementById("xg-zoom-out");
  const zoomFitBtn = document.getElementById("xg-zoom-fit");
  const zoomInBtn = document.getElementById("xg-zoom-in");
  const zoomBtn = document.getElementById("xg-zoom-btn");
  const rawBtn = document.getElementById("xg-raw-btn");

  try {{
    if (window.Telegram && window.Telegram.WebApp) {{
      window.Telegram.WebApp.ready();
      window.Telegram.WebApp.expand();
    }}
  }} catch (_tg) {{}}

  let activeIdx = 0;
  let curW = 1080, curH = 1350;
  let scale = 0.4, panX = 0, panY = 0;
  let autoZoom = true;

  function hydrateHtml(raw) {{
    return raw.replace(/__XG_ASSET_(\\d+)__/g, (_, i) => DATA.assets[Number(i)] || "");
  }}

  function updateTransform() {{
    shell.style.width = curW + "px";
    shell.style.height = curH + "px";
    frame.style.width = curW + "px";
    frame.style.height = curH + "px";
    shell.style.transform = `translate(calc(-50% + ${{panX.toFixed(1)}}px), calc(-50% + ${{panY.toFixed(1)}}px)) scale(${{scale.toFixed(4)}})`;
    zoomFitBtn.classList.toggle("active", autoZoom);
    zoomBtn.textContent = `${{Math.round(scale * 100)}}%`;
  }}

  function fitToStage() {{
    const rect = stageWrap.getBoundingClientRect();
    const availW = Math.max(240, rect.width - 20);
    const availH = Math.max(240, rect.height - 20);
    scale = Math.min(1, availW / curW, availH / curH);
    panX = 0;
    panY = 0;
    autoZoom = true;
    updateTransform();
  }}

  function applyScale(w, h) {{
    curW = w;
    curH = h;
    if (autoZoom) {{
      fitToStage();
    }} else {{
      updateTransform();
    }}
  }}

  function setManualZoom(nextScale) {{
    autoZoom = false;
    scale = Math.max(0.15, Math.min(2.5, nextScale));
    updateTransform();
  }}

  zoomFitBtn.addEventListener("click", fitToStage);
  zoomInBtn.addEventListener("click", () => setManualZoom(scale * 1.2));
  zoomOutBtn.addEventListener("click", () => setManualZoom(scale / 1.2));
  zoomBtn.addEventListener("click", () => {{
    if (Math.abs(scale - 1) < 0.05) fitToStage();
    else setManualZoom(1);
  }});

  // Mouse wheel zoom
  stageWrap.addEventListener("wheel", (e) => {{
    e.preventDefault();
    const factor = e.deltaY < 0 ? 1.12 : 0.89;
    setManualZoom(scale * factor);
  }}, {{ passive: false }});

  // Pointer drag (pan) + 2-finger pinch zoom
  const pointers = new Map();
  let lastDist = 0;
  let lastMid = null;
  let dragStart = null;

  stageWrap.addEventListener("pointerdown", (e) => {{
    stageWrap.setPointerCapture(e.pointerId);
    pointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
    if (pointers.size === 1) {{
      stageWrap.classList.add("dragging");
      dragStart = {{ x: e.clientX - panX, y: e.clientY - panY }};
    }} else if (pointers.size === 2) {{
      const pts = Array.from(pointers.values());
      lastDist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
      lastMid = {{ x: (pts[0].x + pts[1].x) / 2, y: (pts[0].y + pts[1].y) / 2 }};
    }}
  }});

  stageWrap.addEventListener("pointermove", (e) => {{
    if (!pointers.has(e.pointerId)) return;
    pointers.set(e.pointerId, {{ x: e.clientX, y: e.clientY }});
    if (pointers.size === 1 && dragStart) {{
      autoZoom = false;
      panX = e.clientX - dragStart.x;
      panY = e.clientY - dragStart.y;
      updateTransform();
    }} else if (pointers.size === 2) {{
      const pts = Array.from(pointers.values());
      const dist = Math.hypot(pts[1].x - pts[0].x, pts[1].y - pts[0].y);
      const mid = {{ x: (pts[0].x + pts[1].x) / 2, y: (pts[0].y + pts[1].y) / 2 }};
      if (lastDist > 0) {{
        setManualZoom(scale * (dist / lastDist));
      }}
      if (lastMid) {{
        panX += (mid.x - lastMid.x);
        panY += (mid.y - lastMid.y);
        updateTransform();
      }}
      lastDist = dist;
      lastMid = mid;
    }}
  }});

  function endPointer(e) {{
    pointers.delete(e.pointerId);
    if (pointers.size < 2) {{ lastDist = 0; lastMid = null; }}
    if (pointers.size === 0) {{
      stageWrap.classList.remove("dragging");
      dragStart = null;
    }}
  }}
  stageWrap.addEventListener("pointerup", endPointer);
  stageWrap.addEventListener("pointercancel", endPointer);

  function scanModules() {{
    modRow.innerHTML = "";
    try {{
      const doc = frame.contentDocument;
      if (!doc) return;
      const cards = Array.from(doc.querySelectorAll(".xm, .xe"));
      if (cards.length < 2) {{
        modRow.style.display = "none";
        return;
      }}
      modRow.style.display = "flex";
      const lbl = document.createElement("span");
      lbl.className = "xg-grp-lbl";
      lbl.textContent = "ماژول‌ها:";
      modRow.appendChild(lbl);
      cards.forEach((el, idx) => {{
        const titleEl = el.querySelector(".mh-title, .mt, h3, .tt-bt, .otd-mod-title");
        const name = (titleEl ? titleEl.textContent : `ماژول ${{idx + 1}}`).trim().slice(0, 32);
        const chip = document.createElement("label");
        chip.className = "xg-mod-chip";
        const cb = document.createElement("input");
        cb.type = "checkbox";
        cb.checked = true;
        cb.addEventListener("change", () => {{
          el.style.display = cb.checked ? "" : "none";
        }});
        chip.appendChild(cb);
        chip.appendChild(document.createTextNode(name));
        modRow.appendChild(chip);
      }});
    }} catch (_e) {{
      modRow.style.display = "none";
    }}
  }}

  function renderVariant(idx) {{
    activeIdx = idx;
    const v = DATA.variants[idx] || DATA.variants[0];
    dimBadge.textContent = `${{v.w}}×${{v.h}} (${{v.fmt}})`;
    frame.onload = () => {{ scanModules(); if (autoZoom) fitToStage(); }};
    frame.srcdoc = hydrateHtml(v.html);
    autoZoom = true;
    applyScale(v.w, v.h);
    document.querySelectorAll(".xg-vbtn").forEach(b => {{
      b.classList.toggle("active", Number(b.dataset.idx) === idx);
    }});
  }}

  function fillRow(rowEl, titleText, items) {{
    if (!items.length) {{
      rowEl.style.display = "none";
      return;
    }}
    rowEl.style.display = "flex";
    rowEl.innerHTML = "";
    const lbl = document.createElement("span");
    lbl.className = "xg-grp-lbl";
    lbl.textContent = titleText;
    rowEl.appendChild(lbl);
    items.forEach((it) => {{
      const b = document.createElement("button");
      b.type = "button";
      b.className = "xg-btn xg-vbtn";
      b.dataset.idx = String(it.idx);
      b.textContent = it.label;
      b.addEventListener("click", () => renderVariant(it.idx));
      rowEl.appendChild(b);
    }});
  }}

  const groups = {{ preset: [], slide: [], format: [] }};
  DATA.variants.forEach((v, idx) => {{
    const g = groups[v.group] || groups.preset;
    g.push({{ idx, label: v.label }});
  }});
  fillRow(presetRow, "پریست:", groups.preset);
  fillRow(slideRow, "اسلاید/سبک:", groups.slide);
  fillRow(fmtRow, "فرمت:", groups.format);

  rawBtn.addEventListener("click", () => {{
    document.body.classList.toggle("raw-mode");
    rawBtn.classList.toggle("active", document.body.classList.contains("raw-mode"));
    setTimeout(fitToStage, 30);
  }});
  window.addEventListener("resize", () => {{
    const v = DATA.variants[activeIdx] || DATA.variants[0];
    applyScale(v.w, v.h);
  }});
  if (location.search.includes("raw=1")) document.body.classList.add("raw-mode");
  renderVariant(0);
}})();
</script>
</body>
</html>"""


def build_gallery_index_html(items: list[dict[str, Any]], *, asset_mode: str = "shared") -> str:
    """ساخت صفحهٔ مرکزی گالری `design_masters/index.html` برای دسترسی یک‌کلیکی به کل ۲۵ کارت."""
    fonts_link = '<link rel="stylesheet" href="_assets/fonts.css">' if asset_mode == "shared" else ""
    cards_html = []
    for it in items:
        cid = str(it["card_id"])
        meta = CARD_CATALOG_META.get(cid, {"fa": cid, "cat": "کارت", "kind": "ماژولار"})
        p_cnt = int(it.get("presets_count") or 1)
        s_cnt = int(it.get("slides_count") or 0)
        f_cnt = int(it.get("formats_count") or 1)
        v_cnt = int(it.get("variants_count") or 1)
        sub_bits = [f"{p_cnt} پریست"]
        if s_cnt:
            sub_bits.append(f"{s_cnt} اسلاید/سبک")
        sub_bits.append(f"{f_cnt} فرمت")
        cards_html.append(
            f'<a class="g-card" href="{_html.escape(it["file"])}" data-cat="{_html.escape(meta["cat"])}">'
            f'<div class="g-top"><span class="g-cat">{_html.escape(meta["cat"])}</span>'
            f'<span class="g-kind">{_html.escape(meta["kind"])}</span></div>'
            f'<div class="g-name">{_html.escape(meta["fa"])}</div>'
            f'<div class="g-id" dir="ltr">{_html.escape(cid)} • {v_cnt} views</div>'
            f'<div class="g-meta">{" · ".join(sub_bits)}</div>'
            f'</a>'
        )
    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl" {DESIGN_SYSTEM_ATTR}>
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>XGPedia — گالری تعاملی ۲۵ کارت مرجع (DS v{DESIGN_SYSTEM_VERSION})</title>
{fonts_link}
<style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#070E1F;color:#F8FAFC;font-family:'Vazirmatn',system-ui,sans-serif;padding:28px 24px}}
.wrap{{max-width:1280px;margin:0 auto}}
.hdr{{display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:14px;padding-bottom:18px;border-bottom:1px solid rgba(248,250,252,0.14);margin-bottom:20px}}
.hdr h1{{font-size:24px;font-weight:900}}.hdr p{{color:#94A3B8;font-size:14px;margin-top:4px}}
.pill{{padding:5px 14px;border-radius:999px;background:rgba(230,46,69,0.2);border:1px solid rgba(230,46,69,0.55);color:#FF7B8D;font-size:13px;font-weight:800}}
.grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(260px,1fr));gap:14px}}
.g-card{{text-decoration:none;color:inherit;background:linear-gradient(165deg,#132145,#0B142B);border:1px solid rgba(248,250,252,0.13);
  border-radius:18px;padding:16px 18px;display:flex;flex-direction:column;gap:8px;transition:transform .15s,border-color .15s}}
.g-card:hover{{transform:translateY(-2px);border-color:#E62E45}}
.g-top{{display:flex;justify-content:space-between;align-items:center;gap:8px}}
.g-cat{{font-size:11.5px;font-weight:800;color:#38BDF8;background:rgba(56,189,248,0.12);padding:2px 9px;border-radius:999px}}
.g-kind{{font-size:11.5px;font-weight:800;color:#FDE68A}}
.g-name{{font-size:17px;font-weight:900;color:#FFFFFF}}
.g-id{{font-family:'JetBrains Mono',monospace;font-size:12px;color:#94A3B8}}
.g-meta{{font-size:12.5px;font-weight:700;color:#CBD5E1;margin-top:auto;padding-top:6px;border-top:1px solid rgba(248,250,252,0.08)}}
</style>
</head>
<body>
<div class="wrap">
  <div class="hdr">
    <div>
      <h1>گالری تعاملی ۲۵ خانوادهٔ کارت XGPedia</h1>
      <p>۱۰۰٪ آفلاین • دارای همهٔ پریست‌ها، اسلایدها/سبک‌ها، ۳ فرمت (4:5 / 9:16 / 16:9) و تیک زندهٔ ماژول‌ها</p>
    </div>
    <span class="pill" dir="ltr">25 / 25 • DS v{DESIGN_SYSTEM_VERSION}</span>
  </div>
  <div class="grid">{"".join(cards_html)}</div>
</div>
</body>
</html>"""
