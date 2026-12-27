"""DEBT-03 — پنج کارت فید از یک مسیر ساخته می‌شوند و رفتارشان همان است."""
from __future__ import annotations

import asyncio
import importlib
from types import SimpleNamespace

import pytest

from src.xgpedia import today_workflow as tw
from src.xgpedia.core import routine_runner as rr

# card_type, ماژول، فهرست‌ساز، آرگومان‌ها، سازنده، آیتم، برچسب، پیام خالی
CASES = [
    ("on_this_day", "on_this_day_free", "list_on_this_day_events", {"include_live": True},
     "generate_on_this_day_post_async", {"id": "1", "title": "T"}, "T", "رویداد تاریخی برای امروز یافت نشد."),
    ("news", "breaking_news_free", "list_breaking_news_items", {"include_live": True},
     "generate_news_post_async", {"id": "1", "headline": "H"}, "H", "خبر تازه‌ای در فید یافت نشد."),
    ("birthday", "birthday_free", "list_birthday_items", {"include_live": True},
     "generate_birthday_post_async", {"id": "1", "player": "P"}, "P", "تولد شاخصی برای امروز یافت نشد."),
    ("transfer_radar", "transfer_radar_free", "list_transfer_items", {"include_live": True},
     "generate_transfer_post_async", {"id": "1", "title": "X"}, "X", "آیتم نقل‌وانتقالاتی یافت نشد."),
    ("this_or_that", "this_or_that_free", "list_this_or_that_suggestions", {},
     "generate_this_or_that_post_async", {"id": "1", "question": "Q"}, "Q", "سوژهٔ این یا آن یافت نشد."),
]


@pytest.mark.parametrize("case", CASES, ids=[c[0] for c in CASES])
def test_feed_card_behaviour(case, tmp_path, monkeypatch) -> None:
    card_type, module, lister, kwargs, generator, item, label, empty = case
    feed: list = [item]
    seen: dict = {}

    def fake_list(**kw):
        seen["kwargs"] = kw
        return list(feed)

    async def fake_generate(chosen, *, fmt, progress_cb):
        seen["item"], seen["fmt"] = chosen, fmt
        return SimpleNamespace(ok=True)

    monkeypatch.setattr(importlib.import_module(f"src.xgpedia.providers.{module}"), lister, fake_list)
    monkeypatch.setattr(tw, generator, fake_generate)
    monkeypatch.setattr(rr, "record_content_used", lambda fp, ct, **kw: seen.update(used=(ct, kw["label_fa"])))

    def build(ref: str):
        return asyncio.run(rr._build_routine_post_inner(
            {"id": "x", "card_type": card_type}, target_ref=ref, db_path=tmp_path / "r.sqlite"))

    assert build("auto").ok
    assert seen == {"kwargs": kwargs, "item": item, "fmt": "4:5", "used": (card_type, label)}
    seen.clear()
    build("smoke_test")
    assert "used" not in seen
    feed.clear()
    with pytest.raises(RuntimeError, match=empty):
        build("auto")


def test_feed_cards_are_table_driven() -> None:
    assert set(rr._FEED_CARDS) == {c[0] for c in CASES}
