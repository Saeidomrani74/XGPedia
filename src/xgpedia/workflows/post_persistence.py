"""گام‌های مشترک ثبت و رندر پست استودیویی (ARCH-01).

تولیدکننده‌ها آماده‌سازی داده و مدیریت خطای هر مرحله را خودشان نگه می‌دارند؛
این‌جا فقط ثبت پیش‌نویس، ساخت فایل‌ها و تغییر وضعیت است.
"""
from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from src.xgpedia.config import ROOT
from src.xgpedia.db import db
from src.xgpedia.workflows.result_types import PostGenerationResult
from src.xgpedia.core.atomic_io import write_text_atomic

RENDER_TIMEOUT_S = 45.0


def insert_draft_post(
    *,
    fixture_key: str,
    post_type: str,
    platform: str,
    title: str,
    caption: str,
    draft: dict[str, Any],
    fact: dict[str, Any],
) -> tuple[int, int]:
    """ردیف `draft` تازه در `posts`؛ برمی‌گرداند `(post_id, content_version)`."""
    now_iso = datetime.now(timezone.utc).isoformat()
    with db() as conn:
        row = conn.execute(
            "SELECT COALESCE(MAX(content_version), 0) AS mv FROM posts "
            "WHERE fixture_id = ? AND post_type = ? AND target_platform = ?",
            (fixture_key, post_type, platform),
        ).fetchone()
        ver = int(row["mv"] if row else 0) + 1
        cur = conn.execute(
            """INSERT INTO posts
               (fixture_id, post_type, target_platform, content_version, status, title, caption, draft_json, fact_json, created_at)
               VALUES (?, ?, ?, ?, 'draft', ?, ?, ?, ?, ?)""",
            (
                fixture_key, post_type, platform, ver, title, caption,
                json.dumps(draft, ensure_ascii=False),
                json.dumps(fact, ensure_ascii=False), now_iso,
            ),
        )
        return int(cur.lastrowid), ver


async def render_post_files(
    *,
    post_id: int,
    version: int,
    fixture_key: str,
    title: str,
    caption: str,
    name: str,
    formats: dict[str, tuple[int, int]],
    fmt: str,
    platform: str,
    out_dir: Path | None,
    render_html: Callable[[], str],
) -> PostGenerationResult:
    """HTML، تصویر و کپشن را می‌سازد و پست را `awaiting_approval` می‌کند.

    خطا به فراخواننده می‌رسد تا پیام مرحلهٔ خودش را بسازد. `name` بخش پایانی نام فایل است.
    """
    import asyncio
    from src.xgpedia.render.render_png import render as render_png_async

    target_out = Path(out_dir or (ROOT / "output"))
    target_out.mkdir(parents=True, exist_ok=True)
    w, hgt = formats.get(fmt, formats["4:5"])
    stem = f"post_{post_id}_v{version}_{name}"
    html_path = target_out / f"{stem}_{w}x{hgt}.html"
    write_text_atomic(html_path, render_html(), encoding="utf-8")

    img_fmt = "jpeg" if platform == "instagram" else "png"
    img_path = target_out / f"{stem}_{w}x{hgt}.{img_fmt}"
    await asyncio.wait_for(
        render_png_async(str(html_path), str(img_path), w, hgt, img_fmt),
        timeout=RENDER_TIMEOUT_S,
    )

    cap_path = target_out / f"post_{post_id}_v{version}_caption.txt"
    write_text_atomic(cap_path, caption, encoding="utf-8")

    with db() as conn:
        conn.execute("UPDATE posts SET status = 'awaiting_approval' WHERE post_id = ?", (post_id,))

    return PostGenerationResult(
        ok=True,
        fixture_id=fixture_key,
        post_id=post_id,
        content_version=version,
        title=title,
        image_path=img_path,
        html_path=html_path,
        caption_path=cap_path,
    )
