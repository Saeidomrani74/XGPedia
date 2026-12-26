"""ARCH-06 — کد داخل `src` هیچ چیزی از بیرون بسته (`tools/` و …) import نمی‌کند."""
from __future__ import annotations

import warnings
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOVED = ("design_masters.py", "design_master_showcase.py")


def test_src_imports_nothing_from_outside_the_package() -> None:
    from tools.import_graph import build_graph

    assert build_graph(ROOT).outside == []


def test_tool_shims_expose_the_same_objects() -> None:
    from src.xgpedia import design_master_showcase, design_masters
    from tools import design_master_showcase as showcase_shim
    from tools import export_design_masters as shim

    assert shim.MASTER_EXPORTERS is design_masters.MASTER_EXPORTERS
    assert shim.export_design_masters is design_masters.export_design_masters
    assert shim._render_master_pre_match is design_masters._render_master_pre_match
    assert shim.main is design_masters.main
    assert showcase_shim.build_interactive_master_html is design_master_showcase.build_interactive_master_html
    assert showcase_shim.CARD_CATALOG_META is design_master_showcase.CARD_CATALOG_META


@pytest.mark.parametrize("name", MOVED)
def test_moved_modules_compile_without_warnings(name: str) -> None:
    path = ROOT / "src" / "xgpedia" / name
    with warnings.catch_warnings():
        warnings.simplefilter("error", SyntaxWarning)
        compile(path.read_text(encoding="utf-8"), str(path), "exec")
