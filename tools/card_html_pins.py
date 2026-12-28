"""پین HTML کارت‌های مرجع (TEST-02 ب).

هر کارتِ ``design_masters.MASTER_EXPORTERS`` در یک ریشهٔ ایزوله رندر می‌شود: فقط ``src``،
``config/*.json`` و بخش‌های ثبت‌شدهٔ ``brand``. فونت، کرست، عکس بازیکن، کش نشان و ``.env``
سیستم مالک در آن نیستند و شبکه بسته است؛ پس hash به
اینترنت و دارایی‌های محلی وابسته نیست. ظاهر کارت با نشان واقعی باشگاه پین نمی‌شود.

    python tools/card_html_pins.py --write       # پس از تغییر عمدی ظاهر کارت
    python tools/card_html_pins.py --dump DIR    # HTML کامل برای مقایسهٔ دو نسخه
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PINS_FILE = ROOT / "tests" / "fixtures" / "phase7" / "card_html_sha256.json"
_TREES = ("src", "brand/icons", "brand/logo/svg")
_FILES = ("brand/brand.json",)
_DROP_ENV = ("DATABASE_PATH", "RAW_PAYLOAD_DIR", "PYTHONPATH")

# شبکه بسته: رندر نباید دانلود کند (D169)؛ این نگهبان دوم است.
# تاریخ ثابت: کارت تولد و «در چنین روزی» سن و «N سال پیش» را از امروز می‌سازند.
# گردکردن cos/sin: رأس‌های رادار روی مرز x.x5 می‌افتند و یک ulp اختلاف libm عدد را عوض می‌کند.
_HERMETIC = """
import datetime as _dt, math as _math, socket as _socket
def _no_network(*args, **kwargs):
    raise OSError("network disabled while pinning card HTML")
_socket.getaddrinfo = _socket.create_connection = _no_network
_socket.socket.connect = _socket.socket.connect_ex = _no_network
_FIXED = 1781524800  # 2026-06-15 12:00 UTC
_RealDateTime, _RealDate = _dt.datetime, _dt.date
class _DateTime(_RealDateTime):
    @classmethod
    def now(cls, tz=None):
        return cls.fromtimestamp(_FIXED, tz)
    @classmethod
    def utcnow(cls):
        return cls(2026, 6, 15, 12)
    @classmethod
    def today(cls):
        return cls.now()
class _Date(_RealDate):
    @classmethod
    def today(cls):
        return cls(2026, 6, 15)
_dt.datetime, _dt.date = _DateTime, _Date
_cos, _sin = _math.cos, _math.sin
_math.cos = lambda x: round(_cos(x), 12)
_math.sin = lambda x: round(_sin(x), 12)
"""

_CHILD = """
import json, sys
from pathlib import Path
root, out = Path(sys.argv[1]), Path(sys.argv[2])
sys.path.insert(0, str(root))
from src.xgpedia import design_masters as dm
from src.xgpedia.render.card_kit.design_tokens import FORMATS
assert Path(dm.__file__).resolve().is_relative_to(root.resolve())
pages = {f"{card}|{fmt}": render(fmt) for card, render in dm.MASTER_EXPORTERS.items() for fmt in (sys.argv[3:] or FORMATS)}
out.write_text(json.dumps(pages, ensure_ascii=False), encoding="utf-8")
"""


def _build_root(target: Path, extra_trees: tuple[str, ...] = ()) -> None:
    ignore = shutil.ignore_patterns("__pycache__")
    for rel in (*_TREES, *extra_trees):
        shutil.copytree(ROOT / rel, target / rel, ignore=ignore)
    (target / "config").mkdir()
    for source in (ROOT / "config").glob("*.json"):
        shutil.copy2(source, target / "config" / source.name)
    for rel in _FILES:
        shutil.copy2(ROOT / rel, target / rel)


def render_pages(
    extra_env: dict[str, str] | None = None,
    extra_trees: tuple[str, ...] = (),
    formats: tuple[str, ...] = (),
) -> dict[str, str]:
    """``{"card|format": html}`` همهٔ کارت‌های مرجع."""
    env = {k: v for k, v in os.environ.items() if k not in _DROP_ENV and not k.startswith("XGPEDIA_")}
    env.update(PYTHONUTF8="1", PYTHONDONTWRITEBYTECODE="1", **(extra_env or {}))
    with tempfile.TemporaryDirectory(prefix="xgp_pins_", ignore_cleanup_errors=True) as tmp:
        root, out = Path(tmp) / "root", Path(tmp) / "pages.json"
        _build_root(root, extra_trees)
        env["DATABASE_PATH"] = str(Path(tmp) / "pins.sqlite")
        res = subprocess.run(
            [sys.executable, "-c", _HERMETIC + _CHILD, str(root), str(out), *formats],
            cwd=root, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180,
        )
        if res.returncode != 0:
            raise RuntimeError(f"card render exited with {res.returncode}: {res.stderr[-4000:]}")
        return json.loads(out.read_text(encoding="utf-8"))


def digest(html: str) -> str:
    return hashlib.sha256(html.replace("\r\n", "\n").encode("utf-8")).hexdigest()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pin XGPedia reference card HTML")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write", action="store_true")
    group.add_argument("--dump", type=Path)
    args = parser.parse_args(argv)
    pages = render_pages()
    if args.write:
        pins = {key: digest(html) for key, html in pages.items()}
        PINS_FILE.write_text(json.dumps(pins, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"{len(pins)} pins -> {PINS_FILE}")
    else:
        args.dump.mkdir(parents=True, exist_ok=True)
        for key, html in pages.items():
            name = key.replace("|", "_").replace(":", "x") + ".html"
            (args.dump / name).write_text(html, encoding="utf-8", newline="\n")
        print(f"{len(pages)} pages -> {args.dump}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
