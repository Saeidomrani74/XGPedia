"""تست‌های پاک‌سازی F401 و گردش‌کار اصلاحیهٔ پست (`Corrections Workflow` — v0.83.1)."""
from __future__ import annotations

import ast
import tempfile
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]


def test_v831_corrections_workflow_logs_and_formats_notice():
    from src.xgpedia import db as db_mod
    from src.xgpedia.core.corrections import build_correction_notice_fa, record_post_correction

    doc_p = ROOT / "docs" / "CORRECTIONS_WORKFLOW_FA.md"
    assert doc_p.exists() and "correct-post" in doc_p.read_text(encoding="utf-8")

    notice = build_correction_notice_fa(42, "اصلاح xG پس از بازبینی رسمی", old_value="1.42", new_value="1.58")
    assert "پست #42" in notice and "1.42" in notice and "1.58" in notice and len(notice) <= 1024

    with tempfile.TemporaryDirectory() as td:
        db_path = Path(td) / "corr.sqlite"
        with patch.object(db_mod, "DATABASE_PATH", db_path):
            db_mod.init_db()
            with db_mod.db() as conn:
                conn.execute(
                    "INSERT INTO posts (post_id, fixture_id, post_type, target_platform, content_version, status, title, caption, created_at) "
                    "VALUES (42, 'fdo:42', 'post_match', 'telegram', 1, 'published', 't', 'c', '2026-11-27T12:00:00Z')"
                )
            res = record_post_correction(42, "اصلاح xG رسمی", admin_id=777, old_value="1.42", new_value="1.58")
            assert res["post_id"] == 42
            with db_mod.db() as conn:
                row = conn.execute(
                    "SELECT action, admin_user_id FROM moderation_logs WHERE post_id = 42 AND action LIKE 'correction:%'"
                ).fetchone()
            assert row is not None and str(row["admin_user_id"]) == "777" and "1.58" in row["action"]


def test_v831_zero_top_level_unused_imports_f401():
    py_files = sorted(list((ROOT / "src").rglob("*.py")) + [ROOT / "run.py"])
    leaks: dict[str, list[str]] = {}
    for p in py_files:
        src = p.read_text(encoding="utf-8")
        lines = src.splitlines()
        tree = ast.parse(src, filename=str(p))
        used = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
        all_names: set[str] = set()
        for n in tree.body:
            if isinstance(n, ast.Assign):
                for t in n.targets:
                    if isinstance(t, ast.Name) and t.id == "__all__" and isinstance(n.value, (ast.List, ast.Tuple)):
                        for elt in n.value.elts:
                            if isinstance(elt, ast.Constant) and isinstance(elt.value, str):
                                all_names.add(elt.value)
        bad: list[str] = []
        for n in tree.body:
            if isinstance(n, (ast.Import, ast.ImportFrom)):
                if isinstance(n, ast.ImportFrom) and n.module == "__future__":
                    continue
                end_ln = getattr(n, "end_lineno", n.lineno) or n.lineno
                stmt_txt = "\n".join(lines[n.lineno - 1 : end_ln])
                if "noqa" in stmt_txt.lower():
                    continue
                for alias in n.names:
                    if alias.name == "*":
                        continue
                    bound = alias.asname or alias.name.split(".")[0]
                    if bound not in used and bound not in all_names:
                        bad.append(f"L{n.lineno}:{bound}")
        if bad:
            leaks[str(p.relative_to(ROOT))] = bad
    assert leaks == {}, f"Top-level F401 unused imports found: {leaks}"
