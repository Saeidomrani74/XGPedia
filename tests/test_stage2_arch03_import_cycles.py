"""ARCH-03 — نبودن چرخهٔ import زمان بارگذاری، و سالم‌بودن هر سه نقطهٔ ورود ربات."""
from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


def _python(code: str, tmp_path: Path) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, "DATABASE_PATH": str(tmp_path / "arch03.sqlite"), "PYTHONDONTWRITEBYTECODE": "1"}
    return subprocess.run(
        [sys.executable, "-c", code], cwd=ROOT, env=env,
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


def test_no_import_time_cycle_in_package() -> None:
    from tools.import_graph import build_graph, find_cycles

    graph = build_graph(ROOT)
    assert find_cycles(graph.top) == []


@pytest.mark.parametrize("module", ["telegram_bot", "bot_studio_otd_news", "bot_studio_bday_transfer_tot"])
def test_bot_module_imports_on_its_own(module: str, tmp_path: Path) -> None:
    pytest.importorskip("aiogram", reason="publish extras not installed")
    res = _python(f"import src.xgpedia.publishers.{module}", tmp_path)
    assert res.returncode == 0, res.stderr


def test_python_dash_m_loads_bot_once(tmp_path: Path) -> None:
    pytest.importorskip("aiogram", reason="publish extras not installed")
    # asyncio.run جایگزین می‌شود تا ربات واقعاً اجرا نشود (حتی اگر .env توکن داشته باشد)
    code = """
import asyncio, runpy, sys

def fake_run(coro):
    main_globals = coro.cr_frame.f_globals
    coro.close()
    from src.xgpedia.publishers import telegram_bot as tb
    assert tb.main.__globals__ is main_globals, "telegram_bot was executed twice"
    for name, observer in tb.router.observers.items():
        names = [h.callback.__name__ for h in observer.handlers]
        assert len(names) == len(set(names)), (name, names)
    print("LOADED-ONCE")

asyncio.run = fake_run
runpy.run_module("src.xgpedia.publishers.telegram_bot", run_name="__main__", alter_sys=True)
"""
    res = _python(code, tmp_path)
    assert res.returncode == 0, res.stderr
    assert "LOADED-ONCE" in res.stdout


def test_shared_bot_objects_are_one_and_the_same() -> None:
    pytest.importorskip("aiogram", reason="publish extras not installed")
    from src.xgpedia.publishers import bot_core, bot_studio_bday_transfer_tot, bot_studio_otd_news, telegram_bot

    for module in (telegram_bot, bot_studio_otd_news, bot_studio_bday_transfer_tot):
        assert module.router is bot_core.router
        assert getattr(module, "log", bot_core.log) is bot_core.log
        assert module._safe_cb_answer is bot_core._safe_cb_answer


def test_studio_preview_call_reaches_telegram_bot(monkeypatch) -> None:
    pytest.importorskip("aiogram", reason="publish extras not installed")
    import asyncio

    from src.xgpedia.publishers import bot_studio_otd_news, telegram_bot

    seen: list[tuple] = []

    async def fake(bot, admin_id, res, wait_msg, note=""):
        seen.append((bot, admin_id, res, wait_msg, note))

    monkeypatch.setattr(telegram_bot, "_send_post_preview", fake)
    asyncio.run(bot_studio_otd_news._send_post_preview("b", 1, "r", "w", note="n"))
    assert seen == [("b", 1, "r", "w", "n")]
