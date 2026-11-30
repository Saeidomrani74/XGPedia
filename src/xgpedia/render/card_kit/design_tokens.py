"""منبع یگانهٔ حقیقت (Single Source of Truth) برای توکن‌های دیزاین‌سیستم XGPedia.

این ماژول هر ۱۲ تصمیم طراحی قفل‌شده در `docs/UNIFIED_DESIGN_SYSTEM_PLAN_FA.md` را
در یک نقطه متمرکز تعریف می‌کند و هم‌زمان موارد زیر را حل می‌نماید:
  - D-14: یکسان‌سازی رنگ لوگو (`#223D67` و `#FC0C26`) با پالت رسمی کارت‌ها (`#0D1730` / `#FFFFFF` و `#E62E45`).
  - R37: کش‌کردن CSS فونت‌های آفلاین در حافظه برای جلوگیری از خواندن/کدگذاری تکراری `.woff2`.
  - تصمیم ۱۲: گیت خودکار انطباق با دیزاین‌سیستم (`check_design_system_compliance`).
"""
from __future__ import annotations

import base64
import re
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT

DESIGN_SYSTEM_VERSION = "1.0.0"
DESIGN_SYSTEM_ATTR = 'data-xg-ds="v1"'

FONTS_DIR = ROOT / "brand" / "fonts"
BRAND_LOGO_DIR = ROOT / "brand" / "logo" / "svg"

# ─── ابعاد استاندارد بوم ───
FORMATS: dict[str, tuple[int, int]] = {
    "4:5": (1080, 1350),
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
}

# ─── تصمیم ۱: کادر بیرونی (Outer Border) ───
OUTER_BORDER_INSET = 12
OUTER_BORDER_RX = 18
OUTER_BORDER_COLOR = "#F8FAFC"
OUTER_BORDER_OPACITY = "0.12"
OUTER_BORDER_WIDTH = "1.5"

# ─── تصمیم ۲: ۴ گوشهٔ قرمز (Corner Brackets) ───
CORNER_BRACKET_COLOR = "#E62E45"
CORNER_BRACKET_INSET = 24
CORNER_BRACKET_ARM = 20
CORNER_BRACKET_WIDTH = "2.4"
CORNER_BRACKET_OPACITY = "0.70"

# ─── تصمیم ۳: فاصلهٔ محتوا از کادر و Safe Zoneها ───
@dataclass(frozen=True)
class StagePadding:
    top: int
    bottom: int
    sides: int


STAGE_PADDING: dict[str, StagePadding] = {
    "4:5": StagePadding(top=24, bottom=26, sides=38),
    "16:9": StagePadding(top=20, bottom=24, sides=38),
    "9:16": StagePadding(top=140, bottom=170, sides=38),
}

# ─── تصمیم ۴: لوگو ───
BRAND_LOGO_HEIGHT_PX = 46

# ─── تصمیم ۵ و ۶: هدر و فوتر یکپارچه ───
HEADER_PADDING = "12px 38px 8px"
FOOTER_PADDING = "10px 44px 10px"
FOOTER_FONT_SIZE_PX = "13.5px"

# ─── تصمیم ۷: پالت رنگ سمانتیک (`--xg-*`) ───
PALETTE: dict[str, str] = {
    "bg": "#0D1730",
    "surface": "rgba(16,29,59,0.88)",
    "surface-deep": "rgba(9,16,35,0.96)",
    "brand": "#E62E45",
    "pos": "#34D399",
    "neg": "#FB7185",
    "info": "#38BDF8",
    "gold": "#F5C451",
    "text": "#F8FAFC",
    "text-secondary": "#CBD5E1",
    "text-muted": "#94A3B8",
    "border": "rgba(248,250,252,0.12)",
}

# رنگ‌های قدیمی لوگوی خام که باید به پالت رسمی برند نگاشت شوند (D-14)
LEGACY_LOGO_NAVY = "#223D67"
LEGACY_LOGO_RED = "#FC0C26"

# ─── تصمیم ۸: کارت‌های ماژول داخلی (`.xm` / `.xe`) ───
MODULE_RADIUS_PX = 22
MODULE_PADDING = "16px 20px"
MODULE_BORDER = "1px solid rgba(248,250,252,0.12)"
MODULE_BAR_W_PX = 7
MODULE_BAR_H_PX = 22
MODULE_TITLE_SIZE_PX = 21
MODULE_TAG_SIZE_PX = 13

# ─── تصمیم ۹: تایپوگرافی ───
FONT_FAMILY_FA = "'Vazirmatn',system-ui,sans-serif"
FONT_FAMILY_MONO = "'JetBrains Mono','Space Grotesk',monospace"
FONT_FAMILY_DISPLAY = "'Space Grotesk',sans-serif"

_FONT_SPECS: tuple[tuple[str, str, str], ...] = (
    ("Vazirmatn-Regular.woff2", "Vazirmatn", "400"),
    ("Vazirmatn-Medium.woff2", "Vazirmatn", "500"),
    ("Vazirmatn-Bold.woff2", "Vazirmatn", "600"),
    ("Vazirmatn-Bold.woff2", "Vazirmatn", "700"),
    ("Vazirmatn-Black.woff2", "Vazirmatn", "800"),
    ("Vazirmatn-Black.woff2", "Vazirmatn", "900"),
    ("JetBrainsMono-var.woff2", "JetBrains Mono", "100 800"),
    ("SpaceGrotesk-var.woff2", "Space Grotesk", "300 800"),
)


def get_stage_padding(fmt: str) -> StagePadding:
    """بازگرداندن فاصلهٔ استاندارد بوم و Safe Zone برای فرمت انتخابی."""
    return STAGE_PADDING.get(fmt, STAGE_PADDING["4:5"])


def css_variables_block() -> str:
    """تولید بلوک `:root` شامل تمام متغیرهای رسمی `--xg-*` دیزاین‌سیستم."""
    lines = [f"  --xg-{k}:{v};" for k, v in PALETTE.items()]
    lines.extend(
        [
            f"  --xg-outer-inset:{OUTER_BORDER_INSET}px;",
            f"  --xg-outer-rx:{OUTER_BORDER_RX}px;",
            f"  --xg-corner-inset:{CORNER_BRACKET_INSET}px;",
            f"  --xg-corner-arm:{CORNER_BRACKET_ARM}px;",
            f"  --xg-logo-h:{BRAND_LOGO_HEIGHT_PX}px;",
            f"  --xg-card-radius:{MODULE_RADIUS_PX}px;",
            f"  --xg-card-pad:{MODULE_PADDING};",
            f"  --xg-header-pad:{HEADER_PADDING};",
            f"  --xg-footer-pad:{FOOTER_PADDING};",
            f"  --xg-font-fa:{FONT_FAMILY_FA};",
            f"  --xg-font-mono:{FONT_FAMILY_MONO};",
            f"  --xg-font-display:{FONT_FAMILY_DISPLAY};",
        ]
    )
    return ":root{\n" + "\n".join(lines) + "\n}"


# ─── R37: کش حافظه برای CSS فونت‌های آفلاین ───

@lru_cache(maxsize=8)
def _build_font_css_cached(fonts_dir_str: str) -> str:
    fonts_dir = Path(fonts_dir_str)
    b64_by_file: dict[str, str] = {}
    rules: list[str] = []
    for filename, family, weight in _FONT_SPECS:
        path = fonts_dir / filename
        if not path.exists():
            continue
        if filename not in b64_by_file:
            b64_by_file[filename] = base64.b64encode(path.read_bytes()).decode("ascii")
        rules.append(
            f"@font-face{{font-family:'{family}';font-weight:{weight};"
            f"font-display:swap;src:url('data:font/woff2;base64,{b64_by_file[filename]}') format('woff2');}}"
        )
    return "\n".join(rules)


def get_cached_font_css(fonts_dir: Path | None = None) -> str:
    """تولید و کش کردن بلوک `@font-face` آفلاین در حافظه (`R37`)."""
    target = Path(fonts_dir) if fonts_dir is not None else FONTS_DIR
    return _build_font_css_cached(str(target.resolve()))


def clear_font_css_cache() -> None:
    """پاک‌سازی کش فونت (صرفاً برای تست‌ها)."""
    _build_font_css_cached.cache_clear()


# ─── D-14: یکسان‌سازی رنگ لوگو با پالت رسمی برند ───

def normalize_brand_logo_svg(svg_text: str, *, mono: bool = False, on_dark: bool = True) -> str:
    """نگاشت رنگ‌های خام لوگوی SVG به پالت رسمی XGPedia (`D-14`).

    - قرمز قدیمی `#FC0C26` → قرمز رسمی برند `#E62E45` (`--xg-brand`)
    - سرمه‌ای قدیمی `#223D67` → سفید `#FFFFFF` روی بوم تیره (یا `#0D1730` روی بوم روشن)
    """
    if mono:
        return svg_text
    out = re.sub(re.escape(LEGACY_LOGO_RED), PALETTE["brand"], svg_text, flags=re.IGNORECASE)
    navy_target = "#FFFFFF" if on_dark else PALETTE["bg"]
    out = re.sub(re.escape(LEGACY_LOGO_NAVY), navy_target, out, flags=re.IGNORECASE)
    return out


@lru_cache(maxsize=8)
def _brand_logo_uri_cached(logo_dir_str: str, mono: bool, on_dark: bool) -> str | None:
    logo_dir = Path(logo_dir_str)
    src = logo_dir / ("logo-white.svg" if mono else "logo.svg")
    if not src.exists():
        return None
    raw_svg = src.read_text(encoding="utf-8")
    aligned = normalize_brand_logo_svg(raw_svg, mono=mono, on_dark=on_dark)
    b64 = base64.b64encode(aligned.encode("utf-8")).decode("ascii")
    return f"data:image/svg+xml;base64,{b64}"


def brand_logo_data_uri(
    *,
    mono: bool = False,
    on_dark: bool = True,
    logo_dir: Path | None = None,
) -> str | None:
    """بازگرداندن Data URI کش‌شده و همراستا با پالت برند (`D-14`) برای لوگوی اصلی XGPedia."""
    target = Path(logo_dir) if logo_dir is not None else BRAND_LOGO_DIR
    return _brand_logo_uri_cached(str(target.resolve()), bool(mono), bool(on_dark))


def brand_logo_html(*, mono: bool = False, logo_uri_override: str | None = None) -> str:
    """تگ یکپارچهٔ لوگوی XGPedia با ارتفاع قفل‌شدهٔ `46px` (تصمیم ۴)."""
    uri = (logo_uri_override or "").strip() or brand_logo_data_uri(mono=mono, on_dark=True)
    if uri:
        return f'<img src="{uri}" alt="XGPedia" class="bl-img" />'
    return (
        '<div class="bl-word fd">'
        f'<span style="color:{PALETTE["brand"]}">XG</span>'
        f'<span style="color:{PALETTE["text"]}">Pedia</span>'
        "</div>"
    )


def ltr_num(text: Any, *, css_class: str = "") -> str:
    """رپر اجباری `dir="ltr"` با `tabular-nums` برای اعداد علامت‌دار و نتایج (تصمیم ۹)."""
    cls = f"xg-num {css_class}".strip()
    return f'<span dir="ltr" class="{cls}">{text}</span>'


# ─── تصمیم ۱۲: گیت خودکار انطباق با دیزاین‌سیستم ───

def check_design_system_compliance(
    html_str: str,
    label: str,
    *,
    fmt: str | None = None,
) -> list[str]:
    """بررسی استاتیک انطباق یک کارت مهاجرت‌یافته با ۱۲ تصمیم دیزاین‌سیستم یکپارچه.

    این گیت توسط `visual_qa.py` و تست‌های واحد اجرا می‌شود تا هیچ کارتی بیرون از
    `unified_shell.py` و توکن‌های `--xg-*` ساخته نشود.
    """
    issues: list[str] = []
    if not html_str or len(html_str) < 2000:
        issues.append(f"{label}: HTML too short for design system check")
        return issues

    if DESIGN_SYSTEM_ATTR not in html_str:
        issues.append(f"{label}: missing unified shell marker ({DESIGN_SYSTEM_ATTR})")

    for token in ("--xg-bg:#0D1730", "--xg-brand:#E62E45", "--xg-pos:#34D399", "--xg-neg:#FB7185", "--xg-gold:#F5C451"):
        if token not in html_str:
            issues.append(f"{label}: missing required design token {token}")

    # تصمیم ۱: کادر بیرونی 12px / rx=18 / opacity 0.12
    if 'x="12" y="12"' not in html_str or 'rx="18"' not in html_str:
        issues.append(f"{label}: missing unified outer border (x=12, y=12, rx=18)")
    if 'stroke-opacity="0.12"' not in html_str:
        issues.append(f"{label}: outer border opacity must be 0.12")

    # تصمیم ۲: ۴ گوشه قرمز 2.4px / opacity 0.70
    if 'stroke="#E62E45" stroke-opacity="0.70" stroke-width="2.4"' not in html_str:
        issues.append(f"{label}: missing unified corner brackets (#E62E45, opacity=0.70, width=2.4)")

    # تصمیم ۴: لوگوی 46px و نبود رنگ‌های قدیمی D-14 در لوگوی تعبیه‌شده
    if f"height:{BRAND_LOGO_HEIGHT_PX}px" not in html_str and "--xg-logo-h:46px" not in html_str:
        issues.append(f"{label}: missing locked 46px brand logo height")
    logo_matches = re.findall(r'src="data:image/svg\+xml;base64,([A-Za-z0-9+/=]+)"[^>]*class="[^"]*bl-img', html_str)
    for b64_logo in logo_matches:
        try:
            decoded = base64.b64decode(b64_logo).decode("utf-8", errors="ignore").upper()
            if LEGACY_LOGO_RED in decoded or LEGACY_LOGO_NAVY in decoded:
                issues.append(f"{label}: brand logo still contains unaligned legacy colors (D-14)")
        except Exception:
            issues.append(f"{label}: unreadable base64 brand logo SVG")

    # تصمیم ۳: بررسی Safe Zone برای فرمت 9:16
    detected_fmt = fmt
    if detected_fmt is None:
        m = re.search(r'data-xg-fmt="([^"]+)"', html_str)
        if m:
            detected_fmt = m.group(1)
    if detected_fmt == "9:16":
        if "padding:140px 0 170px" not in html_str:
            issues.append(f"{label}: 9:16 card missing locked Instagram Safe Zone (140px / 170px)")

    # تصمیم ۵ و ۶: وجود هدر و فوتر یکپارچه
    if 'id="cm"' not in html_str:
        issues.append(f"{label}: missing unified header (#cm)")
    if 'id="cf"' not in html_str:
        issues.append(f"{label}: missing unified footer (#cf)")

    return issues
