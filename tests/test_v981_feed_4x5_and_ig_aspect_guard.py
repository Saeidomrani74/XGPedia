"""تست‌های رگرسیون پچ `v0.98.1` (تبدیل روتین‌های فید از 9:16 به 4:5 و محافظ ضدبرش اینستاگرام در omnichannel)."""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image

from src.xgpedia.config import ROOT
from src.xgpedia.publishers.omnichannel import _ensure_jpeg_for_ig


def test_no_9x16_routines_in_feed_catalogs() -> None:
    for rel in ("config/automation_routines.json", "config/automation_routines_turbo.json"):
        data = json.loads((ROOT / rel).read_text(encoding="utf-8"))
        bad = [r["id"] for r in data["routines"] if r.get("fmt") == "9:16"]
        assert not bad, f"Feed catalog {rel} still has 9:16 routines: {bad}"


def test_ensure_jpeg_for_ig_fits_tall_9x16_into_4x5_without_cropping(tmp_path: Path) -> None:
    tall = tmp_path / "story_9x16.png"
    Image.new("RGB", (1080, 1920), (20, 40, 80)).save(tall)
    out = _ensure_jpeg_for_ig(tall)
    assert out.exists() and out.suffix == ".jpg"
    with Image.open(out) as im:
        assert im.size == (1080, 1350)


def test_ensure_jpeg_for_ig_keeps_4x5_unchanged(tmp_path: Path) -> None:
    feed = tmp_path / "feed_4x5.png"
    Image.new("RGB", (1080, 1350), (20, 40, 80)).save(feed)
    out = _ensure_jpeg_for_ig(feed)
    assert out.exists()
    with Image.open(out) as im:
        assert im.size == (1080, 1350)
