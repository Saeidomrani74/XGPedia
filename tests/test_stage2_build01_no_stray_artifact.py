"""Stage Two - Phase 1 / BUILD-01: no stray build artifact in the project root.

فایل صفر‌بایتی ``{out.resolve()}`` در ریشهٔ درخت H0، باقی‌ماندهٔ چسباندن خط ``print``
پایان ``tools/build_handoff_zip.py`` در یک شل ویندوزی بود (خط ۶۵ همان فایل تنها منبع
این عبارت است). این تست تکرار آن وضعیت را متوقف می‌کند.
"""
from __future__ import annotations

from src.xgpedia.config import ROOT

STRAY_ARTIFACT_NAME = "{out.resolve()}"


def test_checkout_has_no_stray_artifact_file() -> None:
    """در ریشهٔ پروژه فایلی با نام ``{out.resolve()}`` وجود نداشته باشد."""
    stray = ROOT / STRAY_ARTIFACT_NAME
    assert not stray.exists(), f"stray zero-byte file present at project root: {stray}"
