"""پک آیکون‌های SVG اختصاصی و ۱۰۰٪ آفلاین XGPedia (`brand/icons/` — فاز ۲، v0.83.0).

جایگزین یکدست و مستقل از سیستم‌عامل برای ایموجی‌ها روی تمام کارت‌ها:
`ball`, `stadium`, `whistle`, `yellow_card`, `red_card`, `injury`, `captain`,
`radar`, `ev_crown`, `sub`, `clock`, `trophy`.
"""
from __future__ import annotations

import base64
from functools import lru_cache

from src.xgpedia.config import ROOT

ICONS_DIR = ROOT / "brand" / "icons"


def list_available_icons() -> list[str]:
    """فهرست نام آیکون‌های SVG اختصاصی موجود در `brand/icons/`."""
    if not ICONS_DIR.exists():
        return []
    return sorted(p.stem for p in ICONS_DIR.glob("*.svg"))


@lru_cache(maxsize=64)
def _read_icon_raw(name: str) -> str:
    safe = "".join(c for c in (name or "").strip().lower() if c.isalnum() or c in "_-")
    if not safe:
        return ""
    p = ICONS_DIR / f"{safe}.svg"
    if not p.exists():
        return ""
    return p.read_text(encoding="utf-8").strip()


def icon_svg(name: str, *, size: int = 20, color: str | None = None, css_class: str = "") -> str:
    """بازگرداندن SVG درون‌خطی (۱۰۰٪ آفلاین) با ابعاد و رنگ دلخواه."""
    raw = _read_icon_raw(name)
    if not raw:
        return ""
    out = raw.replace('width="24"', f'width="{size}"', 1).replace('height="24"', f'height="{size}"', 1)
    if color:
        out = out.replace("currentColor", color)
    if css_class:
        out = out.replace("<svg ", f'<svg class="{css_class}" ', 1)
    return out


@lru_cache(maxsize=64)
def icon_data_uri(name: str, color: str | None = None) -> str | None:
    """تبدیل آیکون SVG به Data URI آفلاین برای استفاده در `<img src=...>`."""
    raw = _read_icon_raw(name)
    if not raw:
        return None
    if color:
        raw = raw.replace("currentColor", color)
    b64 = base64.b64encode(raw.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"
