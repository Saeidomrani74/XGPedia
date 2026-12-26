"""ARCH-05 — یال‌های رو به بالا بین لایه‌ها نباید زیاد شوند و چرخهٔ زمان import نباید برگردد."""
from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _tree(tmp_path: Path, files: dict[str, str]) -> Path:
    for rel, body in {"__init__.py": "", "xgpedia/__init__.py": "", **files}.items():
        path = tmp_path / "src" / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(body, encoding="utf-8")
    return tmp_path


def test_repository_respects_the_recorded_baseline() -> None:
    from tools.check_layers import check, load_baseline

    assert check(ROOT, load_baseline()) == []


def test_new_upward_import_fails_even_when_lazy(tmp_path: Path) -> None:
    from tools.check_layers import check

    root = _tree(tmp_path, {
        "xgpedia/core/a.py": "def f():\n    from src.xgpedia.providers import p\n",
        "xgpedia/providers/p.py": "",
    })
    problems = check(root, {})
    assert len(problems) == 1 and "core -> providers" in problems[0] and "core.a" in problems[0]
    assert check(root, {"core -> providers": 1}) == []


def test_import_time_cycle_and_unclassified_module_fail(tmp_path: Path) -> None:
    from tools.check_layers import check

    root = _tree(tmp_path, {
        "xgpedia/core/a.py": "from src.xgpedia.core import b\n",
        "xgpedia/core/b.py": "from src.xgpedia.core import a\n",
        "xgpedia/brand_new.py": "",
    })
    text = "\n".join(check(root, {}))
    assert "cycle" in text and "brand_new" in text
