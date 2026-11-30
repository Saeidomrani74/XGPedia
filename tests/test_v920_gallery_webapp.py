"""تست‌های سرور گالری زنده و دکمهٔ Telegram Mini App (`v0.92.0`)."""
from __future__ import annotations

import urllib.error
import urllib.request

from src.xgpedia.publishers.gallery_server import (
    DESIGN_MASTERS_DIR,
    get_gallery_public_url,
    start_gallery_server,
)


def test_v920_gallery_server_serves_index_and_shared_fonts_and_blocks_traversal():
    handle = start_gallery_server(host="127.0.0.1", port=0, root_dir=DESIGN_MASTERS_DIR, singleton=False)
    try:
        # ۱) صفحه گالری مرکزی index.html با کد 200
        with urllib.request.urlopen(handle.local_url, timeout=5.0) as resp:
            assert resp.status == 200
            html = resp.read().decode("utf-8")
            assert "XGPedia" in html and "special_poster.html" in html

        # ۲) فایل فونت مشترک با هدر Cache-Control
        fonts_url = f"http://{handle.host}:{handle.port}/_assets/fonts.css"
        with urllib.request.urlopen(fonts_url, timeout=5.0) as resp:
            assert resp.status == 200
            assert "max-age=3600" in (resp.headers.get("Cache-Control") or "")
            assert "@font-face" in resp.read().decode("utf-8")

        # ۳) مسدودسازی اکید Path Traversal به فایل .env
        bad_url = f"http://{handle.host}:{handle.port}/..%2F.env"
        try:
            urllib.request.urlopen(bad_url, timeout=5.0)
            raise AssertionError("Traversal URL must fail with 404")
        except urllib.error.HTTPError as e:
            assert e.code in (400, 403, 404)
    finally:
        handle.stop()


def test_v920_gallery_public_url_enforces_https(monkeypatch):
    monkeypatch.delenv("DESIGN_GALLERY_URL", raising=False)
    assert get_gallery_public_url() is None

    monkeypatch.setenv("DESIGN_GALLERY_URL", "http://insecure.example.com")
    assert get_gallery_public_url() is None

    monkeypatch.setenv("DESIGN_GALLERY_URL", "https://xgpedia-demo.trycloudflare.com")
    assert get_gallery_public_url() == "https://xgpedia-demo.trycloudflare.com/index.html"


def test_v920_telegram_gallery_webapp_button_when_aiogram_available():
    try:
        import aiogram  # noqa: F401
    except ImportError:
        return
    from src.xgpedia.publishers.gallery_server import build_telegram_gallery_button

    btn_app = build_telegram_gallery_button("https://xgpedia-demo.trycloudflare.com/index.html")
    assert btn_app.web_app is not None
    assert btn_app.web_app.url == "https://xgpedia-demo.trycloudflare.com/index.html"

    btn_help = build_telegram_gallery_button("")
    assert btn_help.web_app is None
    assert btn_help.callback_data == "gallery:help"
