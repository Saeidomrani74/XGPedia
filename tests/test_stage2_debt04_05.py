"""DEBT-04/05 — کد و CSS مرده حذف شده است."""
from __future__ import annotations

from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "xgpedia"


def _read(rel: str) -> str:
    return (SRC / rel).read_text(encoding="utf-8")


def test_debt04_dead_items_are_gone() -> None:
    assert '"births"' not in _read("providers/on_this_day_free.py")
    assert _read("providers/fpl_free.py").count("FPL_FIXTURES_URL = ") == 1
    assert "stop_singleton_gallery_server" not in _read("publishers/gallery_server.py")
    assert "title = html.escape(normalize_football_persian(title_raw))" not in _read("publishers/telegram_publish.py")


def test_debt05_news_card_has_no_shell_leftover_css() -> None:
    css = _read("render/card_kit/news_card.py")
    for name in ("canvas", "ambient", "footer", "brand-img", "scanlines"):
        assert f".nw-{name}{{" not in css, name


def test_debt04_cycle_button_tolerates_unchanged_message() -> None:
    import asyncio
    from types import SimpleNamespace
    from unittest.mock import AsyncMock, patch

    from src.xgpedia.publishers import video_studio_bot_ui as ui

    message = SimpleNamespace(edit_text=AsyncMock(side_effect=RuntimeError("message is not modified")))
    cb = SimpleNamespace(from_user=None, data="vs:cycle:x:sec", message=message, answer=AsyncMock())
    with patch.object(ui, "render_video_section_view", return_value=("t", None)):
        asyncio.run(ui.cb_vs_cycle_section(cb))
    message.edit_text.assert_awaited_once()
