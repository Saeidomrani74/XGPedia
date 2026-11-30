"""هارنس تست کامل و ۱۰۰٪ آفلاین ربات تلگرام (D-02 — `v0.88.2`).

این مجموعه بدون هیچ تماس شبکه‌ای با سرورهای تلگرام (سازگار با محافظ socket در conftest.py)،
مسیرهای واقعی `telegram_bot.py` شامل `AdminOnlyMiddleware`، هندلرهای `/start` و `/cards`،
کیبوردهای Inline (سقف ۶۴ بایت Telegram API)، دکمه‌های متنی پایین صفحه و `_safe_cb_answer`
را به صورت async آزمایش می‌کند.
"""
from __future__ import annotations

import asyncio
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest

aiogram = pytest.importorskip("aiogram", reason="aiogram not installed in this environment")


class _FakeMessage:
    def __init__(self, user_id: int, text: str = "") -> None:
        self.from_user = SimpleNamespace(id=user_id, username="tester", full_name="Test Admin")
        self.chat = SimpleNamespace(id=user_id, type="private")
        self.text = text
        self.answers: list[dict] = []

    async def answer(self, text: str, **kwargs) -> SimpleNamespace:
        self.answers.append({"text": text, "kwargs": kwargs})
        return SimpleNamespace(message_id=len(self.answers))


def _collect_callback_datas(markup) -> list[str]:
    out: list[str] = []
    for row in getattr(markup, "inline_keyboard", None) or []:
        for btn in row:
            cb = getattr(btn, "callback_data", None)
            if cb is not None:
                out.append(str(cb))
    return out


def test_d02_admin_only_middleware_blocks_non_admin_and_allows_admin(monkeypatch):
    from aiogram.types import CallbackQuery
    from src.xgpedia.publishers import telegram_bot as tb
    from src.xgpedia.publishers import telegram_publish as tp

    monkeypatch.setattr(tp, "is_admin", lambda uid: uid == 1001)
    mw = tb.AdminOnlyMiddleware()
    called = []

    async def _handler(event, data):
        called.append(event)
        return "ALLOWED"

    # ۱) پیام کاربر غیرمجاز باید مسدود شود
    non_admin_msg = _FakeMessage(user_id=9999, text="/start")
    res_block = asyncio.run(mw(_handler, non_admin_msg, {}))
    assert res_block is None
    assert called == []

    # ۲) کالبک کاربر غیرمجاز باید alert دریافت کند و هندلر اجرا نشود
    fake_cb = AsyncMock(spec=CallbackQuery)
    fake_cb.from_user = SimpleNamespace(id=9999)
    fake_cb.answer = AsyncMock()
    res_cb = asyncio.run(mw(_handler, fake_cb, {}))
    assert res_cb is None
    assert called == []
    fake_cb.answer.assert_awaited_once()
    assert fake_cb.answer.await_args.kwargs.get("show_alert") is True

    # ۳) ادمین مجاز عبور می‌کند
    admin_msg = _FakeMessage(user_id=1001, text="/start")
    res_ok = asyncio.run(mw(_handler, admin_msg, {}))
    assert res_ok == "ALLOWED"
    assert len(called) == 1


def test_d02_on_start_and_cmd_cards_render_keyboards_within_64_bytes(monkeypatch):
    from src.xgpedia.publishers import telegram_bot as tb
    from src.xgpedia.publishers import telegram_publish as tp

    monkeypatch.setattr(tp, "is_admin", lambda uid: uid == 2002)

    msg_start = _FakeMessage(user_id=2002, text="/start")
    asyncio.run(tb.on_start(msg_start))
    assert len(msg_start.answers) >= 1

    msg_cards = _FakeMessage(user_id=2002, text="/cards")
    asyncio.run(tb.cmd_cards(msg_cards))
    assert len(msg_cards.answers) == 1
    assert "استودیو کارت‌های XGPedia" in msg_cards.answers[0]["text"]
    markup = msg_cards.answers[0]["kwargs"].get("reply_markup")
    cbs = _collect_callback_datas(markup)
    assert len(cbs) >= 3
    for cb in cbs:
        assert len(cb.encode("utf-8")) <= 64, f"Callback exceeds Telegram 64-byte limit: {cb}"

    # پنل اصلی هم باید سقف ۶۴ بایت را رعایت کند
    panel_cbs = _collect_callback_datas(tb._main_panel_markup())
    assert len(panel_cbs) >= 2
    for cb in panel_cbs:
        assert len(cb.encode("utf-8")) <= 64, f"Main panel callback exceeds 64 bytes: {cb}"


def test_d02_on_any_text_shortcuts_and_safe_cb_answer_and_router_guard(monkeypatch):
    from aiogram import Router
    from src.xgpedia.publishers import telegram_bot as tb
    from src.xgpedia.publishers import telegram_publish as tp

    monkeypatch.setattr(tp, "is_admin", lambda uid: uid == 3003)

    # میان‌بر «🎨 استودیو کارت‌ها» باید وضعیت انتظار قبلی را پاک کرده و استودیو را باز کند
    tb._AWAITING_SCHEDULE_TIME[3003] = "draft_1"
    tb._AWAITING_EDIT_INSTRUCTION[3003] = "draft_1"
    msg = _FakeMessage(user_id=3003, text="🎨 استودیو کارت‌ها")
    asyncio.run(tb.on_any_text(msg))
    assert 3003 not in tb._AWAITING_SCHEDULE_TIME
    assert 3003 not in tb._AWAITING_EDIT_INSTRUCTION
    assert len(msg.answers) >= 1

    # _safe_cb_answer روی کالبک منقضی‌شده نباید کرش کند
    broken_cb = SimpleNamespace(answer=AsyncMock(side_effect=RuntimeError("Bad Request: query is too old")))
    asyncio.run(tb._safe_cb_answer(broken_cb, "تست"))

    # _ensure_admin_guard باید روی روتر جدید idempotent باشد
    extra_router = Router()
    tb._ensure_admin_guard(extra_router)
    tb._ensure_admin_guard(extra_router)
    assert id(extra_router) in tb._GUARDED_ROUTERS
