"""ARCH-08 — کمک‌تابع‌های چیدمان بدون aiogram import می‌شوند و مسیر قدیمی سالم است."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def test_layout_helpers_work_without_aiogram() -> None:
    code = (
        "import sys; sys.modules['aiogram'] = None\n"
        "from src.xgpedia.publishers import bot_layout_helpers as h\n"
        "assert h._short_mod_name('abcdefghijklmnop', 6) == 'abcde…'\n"
        "text, errors = h._build_layout_schematic([{'title_fa': 'x', 'span': 'full'}])\n"
        "assert 'x' in text and errors == []\n"
    )
    res = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                         encoding="utf-8", errors="replace", timeout=120)
    assert res.returncode == 0, res.stderr


def test_telegram_bot_reexports_the_same_functions() -> None:
    pytest.importorskip("aiogram", reason="publish extras not installed")
    from src.xgpedia.publishers import bot_layout_helpers, telegram_bot

    assert telegram_bot._build_layout_schematic is bot_layout_helpers._build_layout_schematic
    assert telegram_bot._short_mod_name is bot_layout_helpers._short_mod_name
