"""DOC-01: کلیدهای `.env.example` باید دقیقاً همان‌هایی باشند که کد می‌خواند. خروج 1 = واگرایی."""
from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
_KEY = re.compile(r"[A-Z][A-Z0-9]*(_[A-Z0-9]+)+")
# خوانندهٔ این‌ها بیرون از کد پروژه است
EXTERNAL = frozenset({"PYTHONUNBUFFERED"})


def scan(root: Path = ROOT) -> tuple[list[str], list[str]]:
    """(خوانده‌شده و مستندنشده، مستندشده و خوانده‌نشده)."""
    example = (root / ".env.example").read_text(encoding="utf-8")
    documented = set(re.findall(r"^#?\s*([A-Z][A-Z0-9_]{3,})=", example, re.M))
    files = [root / "run.py", root / "check_env.py",
             *(root / "src").rglob("*.py"), *(root / "tools").rglob("*.py")]
    read: set[str] = set()      # آرگومان مستقیم یک خوانندهٔ env
    literals: set[str] = set()  # نام‌هایی که از راه فهرست/متغیر خوانده می‌شوند
    for path in files:
        if path.name == Path(__file__).name:
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and _KEY.fullmatch(node.value):
                literals.add(node.value)
            if isinstance(node, ast.Call):
                target, arg = node.func, node.args[0] if node.args else None
            elif isinstance(node, ast.Subscript):
                target, arg = node.value, node.slice
            else:
                continue
            if ("env" in ast.unparse(target).lower() and isinstance(arg, ast.Constant)
                    and isinstance(arg.value, str) and _KEY.fullmatch(arg.value)):
                read.add(arg.value)
    return sorted(read - documented), sorted(documented - read - literals - EXTERNAL)


def main() -> int:
    undocumented, unread = scan()
    for key in undocumented:
        print(f"undocumented: {key}")
    for key in unread:
        print(f"unread: {key}")
    if not (undocumented or unread):
        print(".env.example OK")
    return 1 if (undocumented or unread) else 0


if __name__ == "__main__":
    sys.exit(main())
