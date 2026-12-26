"""BUG-05 / U2 — جستجوی inline تلگرام تا بازنگری بعدی غیرفعال است."""
import asyncio

from src.xgpedia.publishers import inline_query, telegram_bot


def test_inline_query_answers_empty_without_searching(monkeypatch):
    calls, answers = [], []
    monkeypatch.setattr(inline_query, "build_inline_search_results", lambda *a, **k: calls.append(a) or [])

    class _IQ:
        query = "Arsenal"

        async def answer(self, results, **kwargs):
            answers.append(results)

    asyncio.run(telegram_bot.on_inline_query(_IQ()))
    assert answers == [[]]
    assert calls == []
