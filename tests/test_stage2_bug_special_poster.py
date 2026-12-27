"""پوستر ویژه همیشه در مرحلهٔ رندر شکست می‌خورد (`modules` پذیرفته نمی‌شد) — D91."""
from __future__ import annotations

import asyncio
from pathlib import Path

from src.xgpedia import db as dbmod
from src.xgpedia.render import render_png
from src.xgpedia.render.card_kit import special_poster_card
from src.xgpedia.workflows.studio_generators import generate_special_poster_post_async


def test_special_poster_renders_and_receives_theme_and_modules(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(dbmod, "DATABASE_PATH", tmp_path / "sp.sqlite")
    real_render = special_poster_card.render_special_poster_html
    seen: dict = {}

    def spy(data, **kwargs):
        seen.update(kwargs)
        return real_render(data, **kwargs)

    async def fake_png(html_path, img_path, width, height, img_fmt):
        Path(img_path).write_bytes(b"img")

    monkeypatch.setattr(special_poster_card, "render_special_poster_html", spy)
    monkeypatch.setattr(render_png, "render", fake_png)
    modules: list[dict] = []
    res = asyncio.run(generate_special_poster_post_async(
        {"id": "sp1", "headline": "دربی"}, theme="classic", custom_modules=modules, out_dir=tmp_path / "out",
    ))

    assert res.ok, f"{res.failed_stage}: {res.error_detail}"
    assert res.html_path.read_text(encoding="utf-8").lstrip().lower().startswith("<!doctype")
    assert seen["theme"] == "classic" and seen["modules"] is modules
