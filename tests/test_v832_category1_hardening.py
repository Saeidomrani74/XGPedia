"""تست‌های رگرسیون سخت‌سازی دستهٔ ۱ (v0.83.2: R20، D-09، D-10، D-11، R25، .gitignore)."""
from __future__ import annotations

import asyncio
import os
from pathlib import Path
from unittest.mock import patch

import pytest


def test_r20_x_adapter_never_returns_ok_for_dropped_media_by_default(tmp_path: Path) -> None:
    from src.xgpedia.publishers.omnichannel import XTwitterAdapter

    img = tmp_path / "card.png"
    img.write_bytes(b"PNG")
    ad = XTwitterAdapter()
    with patch.dict(os.environ, {}, clear=False):
        os.environ.pop("XGPEDIA_X_ALLOW_TEXT_ONLY", None)
        out_p = asyncio.run(ad.publish_photo(img, "کپشن تست"))
        out_v = asyncio.run(ad.publish_video(img, "کپشن ویدیو"))
    assert out_p.ok is False and out_p.skipped is True
    assert out_v.ok is False and out_v.skipped is True


def test_d09_dead_fallback_chain_removed_and_400_excluded_from_failover() -> None:
    from src.xgpedia.editorial import llm_provider as lp

    assert not hasattr(lp, "FallbackChain")
    assert 400 not in lp.FAILOVER_STATUS
    assert 429 in lp.FAILOVER_STATUS and 503 in lp.FAILOVER_STATUS


def test_d09_tehran_tz_unified_in_config() -> None:
    from src.xgpedia.config import TEHRAN_TZ
    from src.xgpedia.workflows import scheduling

    assert scheduling.TEHRAN_TZ is TEHRAN_TZ


def test_d10_safe_xml_rejects_doctype_and_entity() -> None:
    from src.xgpedia.core.safe_xml import safe_xml_fromstring

    root = safe_xml_fromstring("<rss><channel><title>XGPedia</title></channel></rss>")
    assert root.tag == "rss"

    with pytest.raises(ValueError, match="DOCTYPE"):
        safe_xml_fromstring('<!DOCTYPE foo [<!ENTITY xxe SYSTEM "file:///etc/passwd">]><rss/>')


def test_d10_all_sha1_calls_marked_non_security() -> None:
    root = Path(__file__).resolve().parents[1]
    bad = []
    for p in sorted((root / "src").rglob("*.py")):
        for i, l in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "hashlib.sha1(" in l and "usedforsecurity=False" not in l:
                bad.append(f"{p.relative_to(root)}:{i}")
    assert bad == [], f"sha1 without usedforsecurity=False: {bad}"


def test_d11_video_pipeline_waits_after_kill_and_closes_stderr() -> None:
    root = Path(__file__).resolve().parents[1]
    src = (root / "src/xgpedia/media/video_pipeline.py").read_text(encoding="utf-8")
    assert "proc.wait(timeout=5)" in src
    assert "if not err_fh.closed:" in src


def test_r25_render_png_closes_page_and_pool_on_timeout() -> None:
    root = Path(__file__).resolve().parents[1]
    src = (root / "src/xgpedia/render/render_png.py").read_text(encoding="utf-8")
    assert "await asyncio.wait_for(pg.close(), timeout=5.0)" in src
    assert "await asyncio.wait_for(render(html_path, out_path, w, h, fmt), timeout=45.0)" in src


def test_gitignore_includes_pytest_tmp_run() -> None:
    root = Path(__file__).resolve().parents[1]
    assert ".pytest_tmp_run/" in (root / ".gitignore").read_text(encoding="utf-8")
