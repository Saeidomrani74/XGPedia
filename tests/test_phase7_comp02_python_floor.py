"""فاز ۷ / COMP-02 — مفسر پایین‌تر از ۳٫۱۲ پیش از هر import پروژه با پیام روشن متوقف می‌شود."""
from __future__ import annotations

import io
import runpy
import sys
import tokenize
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
_ENTRY_POINTS = (ROOT / "run.py", ROOT / "tests" / "conftest.py")


@pytest.mark.parametrize("path", _ENTRY_POINTS, ids=lambda p: p.name)
def test_entry_point_rejects_python_311(path: Path, monkeypatch) -> None:
    monkeypatch.setattr(sys, "version_info", (3, 11, 9, "final", 0))
    with pytest.raises(SystemExit) as exc:
        runpy.run_path(str(path), run_name="__main__")
    assert "3.12" in str(exc.value.code)


@pytest.mark.parametrize("path", _ENTRY_POINTS, ids=lambda p: p.name)
def test_entry_point_has_no_pep701_only_fstring(path: Path) -> None:
    """خود فایلِ محافظ باید روی ۳٫۱۱ parse شود؛ وگرنه پیام هرگز دیده نمی‌شود."""
    quotes: list[str] = []
    for tok in tokenize.generate_tokens(io.StringIO(path.read_text(encoding="utf-8")).readline):
        kind = tokenize.tok_name[tok.type]
        if kind in ("STRING", "FSTRING_START"):
            quote = tok.string.lstrip("rRbBuUfF")[0]
            assert quote not in quotes, f"{path.name}:{tok.start[0]}"
            if kind == "FSTRING_START":
                quotes.append(quote)
        elif kind == "FSTRING_END":
            quotes.pop()


def test_ci_matrix_covers_declared_versions_and_windows() -> None:
    workflow = (ROOT / ".github" / "workflows" / "pr_ci.yml").read_text(encoding="utf-8")
    assert 'python-version: ["3.12", "3.14"]' in workflow
    assert "windows-latest" in workflow
