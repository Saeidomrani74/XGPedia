"""D221 — ویدیوی انتقال بدون دادهٔ واقعی ساخته نمی‌شود و دادهٔ زنده به آن می‌رسد."""
from __future__ import annotations

import asyncio
from pathlib import Path

import pytest

from src.xgpedia.media import video_live_feeder as vlf
from src.xgpedia.media import video_studio as vs
from src.xgpedia.providers import transfer_radar_free

_FULL = {"player_fa": "بازیکن الف", "from_fa": "باشگاه ب", "to_fa": "باشگاه ج"}


@pytest.mark.parametrize("payload", [None, {}, *({k: v for k, v in _FULL.items() if k != drop} for drop in _FULL)])
def test_missing_transfer_data_raises(payload: dict | None) -> None:
    with pytest.raises(ValueError, match="دادهٔ انتقال"):
        vs.build_storyboard_for_template("transfer_radar_flash", payload=payload)


def test_persian_only_payload_borrows_no_sample_crest(monkeypatch: pytest.MonkeyPatch) -> None:
    asked: list[str] = []
    monkeypatch.setattr(vs, "_find_crest", lambda name: asked.append(name))
    vs.build_storyboard_for_template("transfer_radar_flash", payload=dict(_FULL))
    assert asked == ["باشگاه ب", "باشگاه ج"]


def test_render_returns_readable_error(tmp_path: Path) -> None:
    res = asyncio.run(vs.render_studio_template_async("transfer_radar_flash", output_mp4=tmp_path / "x.mp4"))
    assert res.ok is False
    assert "دادهٔ انتقال" in res.error
    assert not (tmp_path / "x.mp4").exists()


def test_live_feeder_reads_the_live_list(monkeypatch: pytest.MonkeyPatch) -> None:
    item = {"player": {"name": "بازیکن الف"}, "from": {"name": "باشگاه ب"}, "to": {"name": "باشگاه ج"}}
    monkeypatch.setattr(
        transfer_radar_free, "list_transfer_items", lambda **_: {"live": [item], "presets": []}
    )
    payload = vlf.fetch_live_payload_for_template("transfer_radar_flash")
    assert payload is not None
    assert payload["player_fa"] == "بازیکن الف"
