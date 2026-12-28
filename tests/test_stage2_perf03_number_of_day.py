"""PERF-03: «عدد روز» یک بار و بیرون از event loop تکمیل می‌شود."""
from __future__ import annotations

import asyncio
import threading

from src.xgpedia.providers import number_of_day_free as nod
from src.xgpedia.workflows import studio_modular_generators as gen


def test_hydrates_once_off_the_event_loop_and_stores_same_fact(monkeypatch) -> None:
    item = dict(nod.load_number_of_day_presets()[0], unit="عدد شاخص", headline="Haaland scored nine goals")
    monkeypatch.setattr(nod, "_translate_nod_text_fa", lambda text, **kw: "هالند نه گل زد")
    expected = nod.hydrate_number_of_day_item(dict(item))
    real, threads, seen = nod.hydrate_number_of_day_item, [], {}

    def counting(value):
        threads.append(threading.current_thread() is threading.main_thread())
        return real(value)

    def fake_insert(**kwargs):
        seen.update(kwargs)
        return 1, 1

    async def fake_render(**kwargs):
        return None

    monkeypatch.setattr(nod, "hydrate_number_of_day_item", counting)
    monkeypatch.setattr(gen, "insert_draft_post", fake_insert)
    monkeypatch.setattr(gen, "render_post_files", fake_render)
    asyncio.run(gen.generate_number_of_day_post_async(item))
    assert threads == [False]  # یک بار، در thread کاری
    assert seen["fact"] == expected
    assert "هالند نه گل زد" in seen["caption"]
