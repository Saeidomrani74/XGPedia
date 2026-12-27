"""DEBT-06 — هیچ import داخلی به نامی که وجود ندارد اشاره نکند (خطای پنهان پشت try خاموش)."""
from __future__ import annotations

import ast
import importlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
# منتظر تصمیم: فعال‌کردن لوگوی باشگاه ظاهر پیش‌فرض دو کارت را عوض می‌کند (D117)
KNOWN_DEFERRED = {"src.xgpedia.providers.pl_badges_free.club_logo_data_uri"}


def test_every_internal_import_resolves() -> None:
    broken = set()
    for path in [*(ROOT / "src").rglob("*.py"), ROOT / "run.py"]:
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
            if not (isinstance(node, ast.ImportFrom) and node.module and node.module.startswith("src.")):
                continue
            module = importlib.import_module(node.module)
            for alias in node.names:
                if alias.name == "*" or hasattr(module, alias.name):
                    continue
                try:
                    importlib.import_module(f"{node.module}.{alias.name}")
                except ImportError:
                    broken.add(f"{node.module}.{alias.name}")
    assert broken - KNOWN_DEFERRED == set()
