"""سیاههٔ U8 (QUAL-07): هر ارجاع ایستا و پویا به نام‌های نامزد حذف.

  python tools/dead_name_inventory.py <targets.json> [out.md]

targets.json: {"تسک": {"src/.../module.py": ["name", ...]}}
ارجاع «زنده» یعنی: استفاده در خود ماژول، import، دسترسی ویژگی، getattr/setattr/monkeypatch،
رشتهٔ برابر با نام (مستقیم یا آخر مسیر نقطه‌دار) یا واژه در فایل‌های غیرپایتون.
ارجاعِ درون تعریفِ یک نامزد دیگر (که با آن حذف می‌شود) شمرده نمی‌شود.
"""
from __future__ import annotations

import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", "docs", "output", "data", ".venv", ".ruff_cache", ".pytest_cache"}
TEXT_SUFFIXES = {".md", ".bat", ".ps1", ".sh", ".yml", ".yaml", ".json", ".toml", ".html", ".txt", ".ini", ".cfg"}
SELF = {"tools/dead_name_inventory.py", "tests/test_stage2_qual07_inventory.py",
        "tests/test_stage2_qual_dead_names.py", "MANIFEST.json"}


def _files() -> list[Path]:
    out = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT)
        if not p.is_file() or SKIP_DIRS & set(rel.parts) or rel.as_posix() in SELF:
            continue
        if any(part.startswith(".pytest") or part.endswith(".egg-info") for part in rel.parts):
            continue
        out.append(p)
    return out


def _module_name(rel: str) -> str:
    return rel[:-3].replace("/", ".").removesuffix(".__init__")


def _definition_names(node: ast.stmt) -> list[str]:
    if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
        return [node.name]
    if isinstance(node, ast.Assign):
        return [t.id for t in node.targets if isinstance(t, ast.Name)]
    if isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
        return [node.target.id]
    return []


def scan(targets: dict[str, list[str]]) -> dict[tuple[str, str], list[str]]:
    """برای هر (فایل، نام) فهرست ارجاع‌های زنده را برمی‌گرداند؛ فهرست خالی = قابل حذف."""
    wanted = {(rel, n) for rel, names in targets.items() for n in names}
    refs: dict[tuple[str, str], list[str]] = {key: [] for key in wanted}
    by_name: dict[str, list[tuple[str, str]]] = {}
    for key in wanted:
        by_name.setdefault(key[1], []).append(key)

    for path in _files():
        rel = path.relative_to(ROOT).as_posix()
        if path.suffix != ".py":
            if path.suffix in TEXT_SUFFIXES or path.name.startswith(".env"):
                text = path.read_text(encoding="utf-8", errors="ignore")
                for name, keys in by_name.items():
                    if re.search(rf"(?<!\w){re.escape(name)}(?!\w)", text):
                        for key in keys:
                            refs[key].append(f"{rel}: متن")
            continue
        tree = ast.parse(path.read_text(encoding="utf-8-sig"))
        aliases: dict[str, str] = {}  # نام محلی -> ماژول
        for node in ast.walk(tree):
            if isinstance(node, ast.ImportFrom) and node.module:
                for a in node.names:
                    aliases[a.asname or a.name] = f"{node.module}.{a.name}"
            elif isinstance(node, ast.Import):
                for a in node.names:
                    if a.asname:
                        aliases[a.asname] = a.name
        # بازه‌هایی که خودشان حذف می‌شوند
        removed = [
            (n.lineno, n.end_lineno or n.lineno)
            for n in tree.body
            if any((rel, x) in wanted for x in _definition_names(n))
        ]

        def dying(node: ast.AST, spans=removed) -> bool:
            line = getattr(node, "lineno", 0)
            return any(a <= line <= b for a, b in spans)

        for node in ast.walk(tree):
            if dying(node):
                continue
            where = f"{rel}:{getattr(node, 'lineno', 0)}"
            if isinstance(node, ast.Name) and isinstance(node.ctx, ast.Load):
                if (rel, node.id) in wanted:
                    refs[rel, node.id].append(f"{where}: استفاده در ماژول")
            elif isinstance(node, ast.ImportFrom) and node.module:
                for a in node.names:
                    for key in by_name.get(a.name, []):
                        if _module_name(key[0]) == node.module:
                            refs[key].append(f"{where}: import")
            elif isinstance(node, ast.Attribute) and node.attr in by_name:
                base = node.value
                target = aliases.get(base.id, "") if isinstance(base, ast.Name) else ""
                for key in by_name[node.attr]:
                    if target == _module_name(key[0]):
                        refs[key].append(f"{where}: ویژگی")
            elif isinstance(node, ast.Constant) and isinstance(node.value, str):
                tail = node.value.rsplit(".", 1)[-1]
                if node.value == tail or node.value.startswith("src."):
                    for key in by_name.get(tail, []):
                        refs[key].append(f"{where}: رشته")
    return refs


def render(groups: dict[str, dict[str, list[str]]]) -> str:
    merged: dict[str, list[str]] = {}
    for files in groups.values():
        for rel, names in files.items():
            merged.setdefault(rel, []).extend(names)
    refs = scan(merged)
    lines = ["| تسک | فایل | نام | ارجاع زنده |", "|---|---|---|---|"]
    for task, files in groups.items():
        for rel, names in files.items():
            for name in names:
                live = "؛ ".join(refs[rel, name]) or "ندارد"
                lines.append(f"| {task} | `{rel.removeprefix('src/xgpedia/')}` | `{name}` | {live} |")
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    groups = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    report = render(groups)
    if len(sys.argv) > 2:
        Path(sys.argv[2]).write_text(report, encoding="utf-8", newline="\n")
    else:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        print(report)
