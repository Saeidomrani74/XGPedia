"""DOC-01: اسناد زنده نباید لینک، لنگر یا مسیر کهنه داشته باشند."""
from __future__ import annotations

from pathlib import Path

from tools.check_doc_links import scan


def _write(root: Path, rel: str, text: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def test_repository_docs_are_clean():
    assert scan() == []


def test_detects_stale_references(tmp_path):
    _write(tmp_path, "src/xgpedia/mod.py", "def real():\n    pass\n")
    _write(tmp_path, "docs/a.md", "# تیتر یک\n")
    _write(tmp_path, "README.md", "\n".join([
        "[ok](docs/a.md#تیتر-یک) `mod.py` `xgpedia/mod.py::real` `xgpedia/mod.py:2` `data/x.json`",
        "[x](docs/none.md)",
        "[x](docs/a.md#gone)",
        "`docs/OLD.md`",
        "`xgpedia/mod.py:9`",
        "`xgpedia/mod.py::ghost`",
        r"```",
        r"python tools\gone.py",
        r"```",
    ]))
    problems = scan(tmp_path)
    assert [p.split(": ", 1)[0] for p in problems] == [f"README.md:{n}" for n in (2, 3, 4, 5, 6, 8)]


def test_history_keeps_old_paths_and_archive_is_skipped(tmp_path):
    _write(tmp_path, "docs/decisions.md", "`docs/OLD.md` [x](gone.md)\n")
    _write(tmp_path, "docs/archive/old.md", "[x](gone.md) `docs/OLD.md`\n")
    assert scan(tmp_path) == ["docs/decisions.md:1: missing file: gone.md"]


def test_local_tool_folders_are_skipped(tmp_path):
    _write(tmp_path, ".zcode/plans/plan.md", "`docs/ROADMAP.md`\n")
    _write(tmp_path, ".github/note.md", "`docs/ROADMAP.md`\n")
    assert scan(tmp_path) == [".github/note.md:1: missing path: docs/ROADMAP.md"]
