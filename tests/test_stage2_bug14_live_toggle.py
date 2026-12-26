"""BUG-14 — دکمهٔ «دادهٔ زنده» در استودیو ویدیو وضعیت را عوض می‌کند."""
import asyncio

from src.xgpedia.publishers import video_studio_bot_ui as ui


def test_live_data_button_toggles_both_ways(monkeypatch):
    async def noop(*a, **k):
        return None

    monkeypatch.setattr(ui, "_safe_edit", noop)
    cb = type("CB", (), {"data": "vs:cyc:live", "from_user": type("U", (), {"id": 4242})(),
                         "message": None, "answer": staticmethod(noop)})()
    seen = []
    for _ in range(2):
        asyncio.run(ui.cb_vs_cycle_home(cb))
        seen.append(ui._get_prefs(4242)["live"])
    assert seen == ["off", "on"]
