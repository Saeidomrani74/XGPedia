"""سرور سبک محلی و دکمهٔ Telegram Mini App (WebApp) برای گالری ۲۶کارته `design_masters/` (`v0.92.0`).

ویژگی‌ها:
  - ۱۰۰٪ stdlib (`http.server.ThreadingHTTPServer`) بدون هیچ وابستگی اضافی
  - محافظت اکید در برابر Path Traversal: فقط پسوندهای مجاز درون `design_masters/` سرو می‌شوند
  - کش مرورگر روی `_assets/fonts.css` (`Cache-Control: public, max-age=3600`) برای باز شدن فوری روی موبایل
  - پشتیبانی مستقیم از `DESIGN_GALLERY_URL` (HTTPS برای Mini App تلگرام؛ مثل Cloudflare Tunnel یا دامنه کلود)
"""
from __future__ import annotations

from dataclasses import dataclass
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import mimetypes
import os
from pathlib import Path
import threading
from typing import Any
from urllib.parse import unquote, urlsplit

from src.xgpedia.config import ROOT

DESIGN_MASTERS_DIR = ROOT / "design_masters"
ALLOWED_EXTENSIONS: frozenset[str] = frozenset(
    {".html", ".css", ".json", ".svg", ".png", ".jpg", ".jpeg", ".webp", ".woff2"}
)


def get_gallery_port() -> int:
    raw = str(os.environ.get("DESIGN_GALLERY_PORT") or "8765").strip()
    try:
        p = int(raw)
        return p if 1024 <= p <= 65535 else 8765
    except ValueError:
        return 8765


def get_gallery_public_url() -> str | None:
    """بازگرداندن URL عمومی HTTPS برای Telegram Mini App در صورت تنظیم `DESIGN_GALLERY_URL`."""
    raw = str(os.environ.get("DESIGN_GALLERY_URL") or "").strip().rstrip("/")
    if not raw or not raw.startswith("https://"):
        return None
    if raw.endswith(".html"):
        return raw
    return f"{raw}/index.html"


def _resolve_safe_gallery_file(root_dir: Path, raw_path: str) -> Path | None:
    """تبدیل مسیر URL به فایل امن درون `design_masters/` با مسدودسازی کامل `..` و پسوندهای غیرمجاز."""
    clean = unquote(urlsplit(raw_path).path or "/")
    if clean in ("", "/"):
        clean = "/index.html"
    if ".." in clean or "\\" in clean or "\x00" in clean:
        return None
    rel = clean.lstrip("/")
    root_resolved = root_dir.resolve()
    cand = (root_resolved / rel).resolve()
    try:
        cand.relative_to(root_resolved)
    except ValueError:
        return None
    if not cand.is_file():
        return None
    if cand.suffix.lower() not in ALLOWED_EXTENSIONS:
        return None
    return cand


class _DaemonThreadingHTTPServer(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = True


def _make_handler(root_dir: Path) -> type[BaseHTTPRequestHandler]:
    class _GalleryHandler(BaseHTTPRequestHandler):
        def _serve(self, *, head_only: bool = False) -> None:
            target = _resolve_safe_gallery_file(root_dir, self.path)
            if target is None:
                self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
                return
            ctype, _ = mimetypes.guess_type(str(target))
            if target.suffix.lower() == ".css":
                ctype = "text/css; charset=utf-8"
            elif target.suffix.lower() == ".html":
                ctype = "text/html; charset=utf-8"
            elif target.suffix.lower() == ".json":
                ctype = "application/json; charset=utf-8"
            elif not ctype:
                ctype = "application/octet-stream"

            data = b"" if head_only else target.read_bytes()
            size = target.stat().st_size if head_only else len(data)
            self.send_response(HTTPStatus.OK)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(size))
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if "_assets" in target.parts:
                self.send_header("Cache-Control", "public, max-age=3600")
            else:
                self.send_header("Cache-Control", "no-cache")
            self.end_headers()
            if not head_only:
                self.wfile.write(data)

        def do_GET(self) -> None:  # noqa: N802
            self._serve(head_only=False)

        def do_HEAD(self) -> None:  # noqa: N802
            self._serve(head_only=True)

        def log_message(self, format: str, *args: Any) -> None:
            return  # سکوت لاگ‌های HTTP برای تمیز ماندن کنسول ربات

    return _GalleryHandler


@dataclass
class GalleryServerHandle:
    server: ThreadingHTTPServer
    thread: threading.Thread
    host: str
    port: int
    root_dir: Path

    @property
    def local_url(self) -> str:
        return f"http://{self.host}:{self.port}/index.html"

    def stop(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=3.0)


_ACTIVE_HANDLE: GalleryServerHandle | None = None
_HANDLE_LOCK = threading.Lock()


def start_gallery_server(
    *,
    host: str = "127.0.0.1",
    port: int | None = None,
    root_dir: Path | None = None,
    singleton: bool = True,
) -> GalleryServerHandle:
    """راه‌اندازی سرور سبک پس‌زمینه برای سرو پوشهٔ `design_masters/`."""
    global _ACTIVE_HANDLE
    eff_root = Path(root_dir) if root_dir is not None else DESIGN_MASTERS_DIR
    eff_port = get_gallery_port() if port is None else int(port)

    with _HANDLE_LOCK:
        if singleton and _ACTIVE_HANDLE is not None:
            return _ACTIVE_HANDLE
        httpd = _DaemonThreadingHTTPServer((host, eff_port), _make_handler(eff_root))
        actual_port = int(httpd.server_address[1])
        th = threading.Thread(
            target=httpd.serve_forever,
            name="xgpedia-gallery-http",
            daemon=True,
        )
        th.start()
        handle = GalleryServerHandle(
            server=httpd,
            thread=th,
            host=host,
            port=actual_port,
            root_dir=eff_root,
        )
        if singleton:
            _ACTIVE_HANDLE = handle
        return handle


def stop_singleton_gallery_server() -> None:
    global _ACTIVE_HANDLE
    with _HANDLE_LOCK:
        if _ACTIVE_HANDLE is not None:
            _ACTIVE_HANDLE.stop()
            _ACTIVE_HANDLE = None


def build_telegram_gallery_button(url_override: str | None = None) -> Any:
    """ساخت دکمهٔ `InlineKeyboardButton` (حالت Mini App با `WebAppInfo` یا راهنمای راه‌اندازی سریع)."""
    from aiogram.types import InlineKeyboardButton, WebAppInfo

    pub_url = url_override if url_override is not None else get_gallery_public_url()
    if pub_url and pub_url.startswith("https://"):
        return InlineKeyboardButton(
            text="🎨 گالری زنده ۲۶ کارت (Mini App)",
            web_app=WebAppInfo(url=pub_url),
        )
    return InlineKeyboardButton(
        text="🎨 گالری ۲۶ کارت (راهنمای اتصال Mini App)",
        callback_data="gallery:help",
    )
