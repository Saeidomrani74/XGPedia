"""G4-A — نام‌های حذف‌شده برنمی‌گردند و موارد نگه‌داشته‌شده می‌مانند."""
from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TARGETS = json.loads((ROOT / "docs/inventory/qual07_targets.json").read_text(encoding="utf-8"))
DONE = ["QUAL-04", "QUAL-05", "QUAL-08", "QUAL-07"]


def _bindings(rel: str) -> set[str]:
    names: set[str] = set()
    for node in ast.parse((ROOT / rel).read_text(encoding="utf-8-sig")).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            names.add(node.name)
        elif isinstance(node, (ast.Import, ast.ImportFrom)):
            names.update(a.asname or a.name for a in node.names)
        elif isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            names.update(t.id for t in targets if isinstance(t, ast.Name))
    return names


@pytest.mark.parametrize(
    ("rel", "name"), [(rel, n) for task in DONE for rel, ns in TARGETS[task].items() for n in ns]
)
def test_removed_name_stays_removed(rel: str, name: str) -> None:
    assert name not in _bindings(rel)


def test_build02_kept_items_still_exist() -> None:
    assert {"FONT_FILES", "FONTS_DIR"} <= _bindings("src/xgpedia/render/cards.py")
    assert "_metrics_module_html" in _bindings("src/xgpedia/render/card_kit/special_poster_card.py")
    assert "_PLAYER_FA_MAP" in _bindings("src/xgpedia/providers/injury_free.py")


@pytest.mark.parametrize("module", ["bot_studio_otd_news", "bot_studio_bday_transfer_tot"])
def test_studio_handlers_stay_registered_without_re_exports(module: str) -> None:
    from src.xgpedia.publishers import telegram_bot

    registered = {
        h.callback.__module__.rsplit(".", 1)[-1]
        for observer in telegram_bot.router.observers.values()
        for h in observer.handlers
    }
    assert module in registered
