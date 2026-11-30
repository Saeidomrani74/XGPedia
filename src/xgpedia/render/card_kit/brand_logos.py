"""مدیریت لوگوهای اختصاصی زیربرندها و سوئیچ دو‌رنگ/تک‌رنگ (`brand_mono`) — تکمیل فاز ۲ (`v0.87.0`).

زیربرندهای پشتیبانی‌شده (۱۰۰٪ هماهنگ با لوگوی اصلی و پالت `--xg-*`):
  - `main`: لوگوی رسمی XGPedia (`@XGPedia` — قرمز `#E62E45` + سفید)
  - `mono`: نسخهٔ تک‌رنگ سفید (`brand_mono=True` — مناسب پوسترهای تیره/طلایی/دربی)
  - `light`: `XGPedia Light` (`@XGPediaLight` — کانال لایت و طرفداری با تگ `#38BDF8`)
  - `iran`: `XGPedia Iran` (`@XGPediaIran` — کانال فوتبال ایران با تگ زمردی `#10B981` + نوار سه‌رنگ ظریف)
  - `club` / `league`: زیربرند سفارشی تک‌تیم یا تک‌لیگ (آماده برای فاز ۵ Multi-Channel)
"""
from __future__ import annotations

import base64
from functools import lru_cache
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.render.card_kit.design_tokens import (
    PALETTE,
    brand_logo_data_uri,
    brand_logo_html,
)
from src.xgpedia.render.card_kit.helpers import esc

SUBBRAND_LOGO_DIR = ROOT / "brand" / "logo" / "subbrands"

SUBBRAND_PRESETS: dict[str, dict[str, Any]] = {
    "main": {
        "id": "main",
        "title": "XGPedia",
        "tag": "",
        "handle": "@XGPedia",
        "accent": PALETTE["brand"],
        "mono": False,
        "svg_file": None,
        "tricolor": False,
    },
    "mono": {
        "id": "mono",
        "title": "XGPedia",
        "tag": "",
        "handle": "@XGPedia",
        "accent": "#F8FAFC",
        "mono": True,
        "svg_file": "xgpedia-mono.svg",
        "tricolor": False,
    },
    "light": {
        "id": "light",
        "title": "XGPedia Light",
        "tag": "LIGHT",
        "handle": "@XGPediaLight",
        "accent": "#38BDF8",
        "mono": False,
        "svg_file": "xgpedia-light.svg",
        "tricolor": False,
    },
    "iran": {
        "id": "iran",
        "title": "XGPedia Iran",
        "tag": "IRAN",
        "handle": "@XGPediaIran",
        "accent": "#10B981",
        "mono": False,
        "svg_file": "xgpedia-iran.svg",
        "tricolor": True,
    },
}


def list_subbrands() -> list[str]:
    """فهرست شناسه‌های رسمی زیربرندهای تعریف‌شده."""
    return list(SUBBRAND_PRESETS.keys())


def get_subbrand_spec(
    subbrand: str = "main",
    *,
    mono: bool = False,
    custom_label: str = "",
    custom_accent: str = "",
) -> dict[str, Any]:
    """دریافت مشخصات یک زیربرند (با پشتیبانی از `brand_mono` و زیربرند سفارشی تک‌تیم/تک‌لیگ)."""
    key = str(subbrand or "main").strip().lower()
    if key in SUBBRAND_PRESETS:
        spec = dict(SUBBRAND_PRESETS[key])
    else:
        spec = {
            "id": key,
            "title": f"XGPedia {custom_label or key.upper()}".strip(),
            "tag": (custom_label or key).strip().upper()[:14],
            "handle": f"@XGPedia{key.capitalize()}",
            "accent": custom_accent or PALETTE["brand"],
            "mono": bool(mono),
            "svg_file": "xgpedia-club-template.svg",
            "tricolor": False,
        }
    if mono:
        spec["mono"] = True
    if custom_label:
        spec["tag"] = custom_label.strip().upper()[:14]
    if custom_accent:
        spec["accent"] = custom_accent.strip()
    return spec


@lru_cache(maxsize=16)
def subbrand_svg_data_uri(svg_filename: str) -> str | None:
    """تبدیل فایل SVG زیربرند در `brand/logo/subbrands/` به Data URI آفلاین."""
    p = SUBBRAND_LOGO_DIR / svg_filename
    if not p.exists():
        return None
    b64 = base64.b64encode(p.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def subbrand_logo_html(
    *,
    subbrand: str = "main",
    mono: bool = False,
    custom_label: str = "",
    custom_accent: str = "",
    logo_uri_override: str | None = None,
) -> str:
    """تولید HTML یکپارچهٔ لوگوی برند یا زیربرند (با ارتفاع قفل‌شده `46px` و پشتیبانی کامل از `brand_mono`)."""
    spec = get_subbrand_spec(
        subbrand,
        mono=mono,
        custom_label=custom_label,
        custom_accent=custom_accent,
    )
    use_mono = bool(spec["mono"])
    base_logo = brand_logo_html(mono=use_mono, logo_uri_override=logo_uri_override)
    tag = str(spec.get("tag") or "").strip()
    if not tag:
        return base_logo

    accent = "#F8FAFC" if use_mono else str(spec.get("accent") or PALETTE["brand"])
    bg_alpha = "rgba(248,250,252,0.14)" if use_mono else f"{accent}24"
    bd_alpha = "rgba(248,250,252,0.45)" if use_mono else f"{accent}88"
    tricolor = (
        '<span class="xg-sb-tri" aria-hidden="true">'
        '<i style="background:#10B981"></i>'
        '<i style="background:#F8FAFC"></i>'
        '<i style="background:#E62E45"></i>'
        "</span>"
        if (spec.get("tricolor") and not use_mono)
        else ""
    )
    return (
        f'<div class="xg-subbrand" data-subbrand="{esc(spec["id"])}" dir="ltr">'
        f"{base_logo}"
        f'<span class="xg-sb-pill fm" style="color:{esc(accent)};background:{esc(bg_alpha)};border-color:{esc(bd_alpha)}">'
        f"{tricolor}{esc(tag)}"
        f"</span>"
        f"</div>"
    )


def subbrand_css() -> str:
    """استایل مشترک تگ زیربرندها در پوستهٔ یکپارچه."""
    return (
        ".xg-subbrand{display:inline-flex;align-items:center;gap:8px;flex-shrink:0}"
        ".xg-sb-pill{display:inline-flex;align-items:center;gap:5px;padding:3px 9px;border-radius:8px;"
        "border:1px solid;font-size:12px;font-weight:900;letter-spacing:0.12em;line-height:1.1;text-transform:uppercase}"
        ".xg-sb-tri{display:inline-flex;flex-direction:column;gap:1.5px;width:4px;height:12px}"
        ".xg-sb-tri i{display:block;width:4px;height:3px;border-radius:1px}"
    )


def clear_subbrand_cache() -> None:
    subbrand_svg_data_uri.cache_clear()
    _ = brand_logo_data_uri
