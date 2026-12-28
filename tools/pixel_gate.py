"""گیت پیکسلی کارت‌های مرجع (TEST-01).

HTML همان رندر ایزولهٔ ``card_html_pins`` است و فقط ``brand/fonts`` سیستم به آن افزوده می‌شود؛
پس تصویر مرجع به کرست، عکس بازیکن، کش نشان و شبکه وابسته نیست. تصویر به سیستم‌عامل و
Chromium وابسته است؛ مرجع برای هر سیستم‌عامل جدا ساخته می‌شود و نبود پیش‌نیاز، skip نام‌دار است.

    python tools/pixel_gate.py --write   # ساخت مرجع (بار اول و پس از تغییر عمدی ظاهر)
    python tools/pixel_gate.py           # مقایسه؛ کد خروج: 0 برابر، 1 اختلاف، 2 skip
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.xgpedia.render.card_kit.design_tokens import _FONT_SPECS, FORMATS  # noqa: E402
from tools.card_html_pins import render_pages  # noqa: E402

BASELINE_ROOT = ROOT / "tests" / "fixtures" / "phase7" / "pixel"
DIFF_DIR = ROOT / "output" / "pixel_gate"
FONT_FILES = tuple(dict.fromkeys(name for name, _, _ in _FONT_SPECS))
FMT = "4:5"  # قالب استاندارد فید؛ ساختار 9:16 و 16:9 را پین HTML می‌پاید
CHANNEL_TOLERANCE = 16  # از 255
MAX_DIFF_FRACTION = 0.0002  # حدود 290 پیکسل از 1080×1350


def baseline_dir() -> Path:
    return BASELINE_ROOT / sys.platform


def missing_fonts(root: Path = ROOT) -> list[str]:
    return [f"brand/fonts/{name}" for name in FONT_FILES if not (root / "brand" / "fonts" / name).is_file()]


def chromium_major() -> str | None:
    """نسخهٔ اصلی Chromium نصب‌شده، یا None اگر Playwright/مرورگر در دسترس نیست."""
    try:
        from playwright.sync_api import sync_playwright

        with sync_playwright() as p:
            browser = p.chromium.launch()
            try:
                return browser.version.split(".")[0]
            finally:
                browser.close()
    except Exception:
        return None


def skip_reason(directory: Path | None = None) -> str | None:
    """دلیل نام‌دار اجرا نشدن گیت؛ None یعنی آمادهٔ مقایسه."""
    directory = directory or baseline_dir()
    missing = missing_fonts()
    if missing:
        return f"فونت لازم موجود نیست: {', '.join(missing)}"
    current = chromium_major()
    if current is None:
        return "Playwright/Chromium در دسترس نیست (python -m playwright install chromium)"
    meta = directory / "meta.json"
    if not meta.is_file():
        return f"مرجع پیکسلی برای {sys.platform} ساخته نشده (python tools/pixel_gate.py --write)"
    made_with = json.loads(meta.read_text(encoding="utf-8")).get("chromium")
    if made_with != current:
        return f"مرجع با Chromium {made_with} ساخته شده و اکنون {current} است؛ پس از بازبینی --write"
    return None


def screenshot_pages(pages: dict[str, str], out_dir: Path, size: tuple[int, int] = FORMATS[FMT]) -> None:
    """هر ``{name: html}`` به ``out_dir/name.png``. بدون شبکه و انیمیشن."""
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    width, height = size
    with tempfile.TemporaryDirectory(prefix="xgp_pixel_", ignore_cleanup_errors=True) as tmp, sync_playwright() as p:
        browser = p.chromium.launch(args=["--font-render-hinting=none", "--force-color-profile=srgb"])
        try:
            for name, html in pages.items():
                source = Path(tmp) / f"{name}.html"
                source.write_text(html, encoding="utf-8")
                context = browser.new_context(viewport={"width": width, "height": height}, device_scale_factor=1)
                context.route("**/*", lambda r: r.continue_() if r.request.url.startswith(("file:", "data:")) else r.abort())
                page = context.new_page()
                page.goto(source.as_uri(), wait_until="load")
                page.evaluate(
                    "async () => { await document.fonts.ready;"
                    " await Promise.all([...document.images].map(i => i.decode().catch(() => {}))); }"
                )
                page.screenshot(animations="disabled")  # برداشت اول نویز بارگذاری دارد (D109)
                page.screenshot(path=str(out_dir / f"{name}.png"), animations="disabled")
                context.close()
        finally:
            browser.close()


def compare(baseline: Path, current: Path, diff_path: Path | None = None) -> str | None:
    """None اگر برابر (در رواداری)، وگرنه شرح اختلاف."""
    from PIL import Image, ImageChops

    with Image.open(baseline) as a_img, Image.open(current) as b_img:
        a, b = a_img.convert("RGB"), b_img.convert("RGB")
    if a.size != b.size:
        return f"ابعاد {b.size} به‌جای {a.size}"
    red, green, blue = ImageChops.difference(a, b).split()
    peak = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    mask = peak.point(lambda v: 255 if v > CHANNEL_TOLERANCE else 0)
    changed = mask.histogram()[255]
    fraction = changed / (a.width * a.height)
    if fraction <= MAX_DIFF_FRACTION:
        return None
    if diff_path is not None:
        diff_path.parent.mkdir(parents=True, exist_ok=True)
        Image.composite(Image.new("RGB", b.size, (255, 0, 255)), b, mask).save(diff_path)
    return f"{changed} پیکسل متفاوت ({fraction:.3%}) در ناحیهٔ {mask.getbbox()}"


def render_current(out_dir: Path) -> list[str]:
    """تصویر همهٔ کارت‌های مرجع در ``out_dir``؛ خروجی: نام کارت‌ها."""
    # فقط قالب لازم: هر صفحه فونت‌ها را درون خود دارد و رندر همهٔ قالب‌ها حافظه را پر می‌کند
    pages = render_pages(extra_trees=("brand/fonts",), formats=(FMT,))
    cards = {key.split("|")[0]: html for key, html in pages.items()}
    screenshot_pages(cards, out_dir)
    return sorted(cards)


def write_baseline() -> int:
    missing = missing_fonts()
    major = chromium_major()
    if missing or major is None:
        print(f"SKIP: {skip_reason()}")
        return 2
    target = baseline_dir()
    with tempfile.TemporaryDirectory(prefix="xgp_pixel_new_", ignore_cleanup_errors=True) as tmp:
        cards = render_current(Path(tmp))
        # مرجع قبلی فقط پس از رندر موفق همهٔ کارت‌ها جایگزین می‌شود
        target.mkdir(parents=True, exist_ok=True)
        for old in target.glob("*.png"):
            old.unlink()
        for card in cards:
            shutil.copyfile(Path(tmp) / f"{card}.png", target / f"{card}.png")
    meta = {
        "chromium": major,
        "format": FMT,
        "fonts": {n: hashlib.sha256((ROOT / "brand" / "fonts" / n).read_bytes()).hexdigest() for n in FONT_FILES},
    }
    (target / "meta.json").write_text(json.dumps(meta, indent=1) + "\n", encoding="utf-8", newline="\n")
    print(f"{len(cards)} تصویر مرجع -> {target}")
    return 0


def check() -> int:
    reason = skip_reason()
    if reason:
        print(f"SKIP: {reason}")
        return 2
    failed = 0
    for stale in DIFF_DIR.glob("*.png"):
        stale.unlink()
    with tempfile.TemporaryDirectory(prefix="xgp_pixel_cur_") as tmp:
        cards = render_current(Path(tmp))
        for card in cards:
            golden = baseline_dir() / f"{card}.png"
            problem = (
                compare(golden, Path(tmp) / f"{card}.png", DIFF_DIR / f"{card}.png")
                if golden.is_file() else "تصویر مرجع ندارد"
            )
            if problem:
                failed += 1
                print(f"FAIL {card}: {problem}")
    print(f"{len(cards) - failed}/{len(cards)} برابر" + (f" | تصاویر اختلاف: {DIFF_DIR}" if failed else ""))
    return 1 if failed else 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="XGPedia pixel gate (TEST-01)")
    parser.add_argument("--write", action="store_true", help="ساخت دوبارهٔ مرجع")
    args = parser.parse_args(argv)
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    return write_baseline() if args.write else check()


if __name__ == "__main__":
    raise SystemExit(main())
