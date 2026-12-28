"""SEC-01 — ماتریس دسترسی: هر Router ربات پشت گارد ادمین است و گارد غیرادمین را رد می‌کند."""
from __future__ import annotations

import asyncio
import re
from pathlib import Path

from aiogram.types import CallbackQuery, User

from src.xgpedia.publishers import telegram_bot

PUBLISHERS = Path(__file__).resolve().parents[1] / "src" / "xgpedia" / "publishers"


def test_every_router_is_guarded_before_it_is_included():
    sources = {p.name: p.read_text(encoding="utf-8") for p in PUBLISHERS.glob("*.py")}
    defined = {m for s in sources.values() for m in re.findall(r"^(\w*router)\s*=\s*Router\(", s, re.M)}
    main = sources["telegram_bot.py"]
    included = set(re.findall(r"dp\.include_router\((\w+)\)", main))
    assert included == defined
    for name in included - {"router"}:
        assert main.index(f"_ensure_admin_guard({name})") < main.index(f"dp.include_router({name})")
    assert "router.callback_query.middleware(_ADMIN_GUARD_MW)" in main


def test_guard_blocks_a_non_admin_callback(monkeypatch):
    monkeypatch.setattr(telegram_bot.tp, "is_admin", lambda uid: uid == 1)
    called, answers = [], []

    async def answer(self, text=None, **kw):
        answers.append(text)

    monkeypatch.setattr(CallbackQuery, "answer", answer)

    async def handler(event, data):
        called.append(event.from_user.id)

    for uid in (2, 1):
        event = CallbackQuery(id="x", from_user=User(id=uid, is_bot=False, first_name="u"), chat_instance="c", data="api:health_reset")
        asyncio.run(telegram_bot._ADMIN_GUARD_MW(handler, event, {}))
    assert called == [1] and len(answers) == 1
