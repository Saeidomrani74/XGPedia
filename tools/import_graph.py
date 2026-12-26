"""گراف import بستهٔ `src` از روی AST (ARCH-03).

    python tools/import_graph.py

یال `top` هنگام بارگذاری ماژول اجرا می‌شود؛ یال `lazy` داخل تابع است.
بلوک‌های `if TYPE_CHECKING:` شمرده نمی‌شوند.
"""
from __future__ import annotations

import ast
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class ImportGraph:
    modules: frozenset[str]
    top: dict[str, set[str]]
    lazy: dict[str, set[str]]
    outside: list[tuple[str, str]]  # (ماژول، مقصد بیرون از src)


def _is_type_checking(node: ast.AST) -> bool:
    return isinstance(node, ast.If) and "TYPE_CHECKING" in ast.dump(node.test)


def build_graph(root: Path = ROOT) -> ImportGraph:
    sources: dict[str, tuple[Path, str]] = {}
    for path in (root / "src").rglob("*.py"):
        name = ".".join(path.relative_to(root).with_suffix("").parts)
        if name.endswith(".__init__"):
            name = package = name.removesuffix(".__init__")
        else:
            package = name.rsplit(".", 1)[0]
        sources[name] = (path, package)

    top: dict[str, set[str]] = {m: set() for m in sources}
    lazy: dict[str, set[str]] = {m: set() for m in sources}
    outside: list[tuple[str, str]] = []

    def targets(node: ast.AST, package: str) -> list[str]:
        if isinstance(node, ast.Import):
            return [a.name for a in node.names]
        if not isinstance(node, ast.ImportFrom):
            return []
        base = node.module or ""
        if node.level:
            parts = package.split(".")
            parts = parts[: len(parts) - node.level + 1]
            base = ".".join(parts + ([base] if base else []))
        return [f"{base}.{a.name}" if f"{base}.{a.name}" in sources else base for a in node.names]

    def walk(module: str, package: str, node: ast.AST, inside_function: bool) -> None:
        for child in ast.iter_child_nodes(node):
            if _is_type_checking(child):
                continue
            for target in targets(child, package):
                if target in sources and target != module:
                    (lazy if inside_function else top)[module].add(target)
                elif target.split(".")[0] in {"tools", "tests", "scripts", "run"}:
                    outside.append((module, target))
            nested = isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda))
            walk(module, package, child, inside_function or nested)

    for module, (path, package) in sources.items():
        walk(module, package, ast.parse(path.read_text(encoding="utf-8")), False)
    return ImportGraph(frozenset(sources), top, lazy, sorted(set(outside)))


def find_cycles(edges: dict[str, set[str]]) -> list[list[str]]:
    """مؤلفه‌های قویاً همبند با بیش از یک عضو (الگوریتم Tarjan)."""
    sys.setrecursionlimit(max(sys.getrecursionlimit(), 10_000))
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    stack: list[str] = []
    on_stack: set[str] = set()
    found: list[list[str]] = []

    def visit(v: str) -> None:
        index[v] = low[v] = len(index)
        stack.append(v)
        on_stack.add(v)
        for w in sorted(edges.get(v, ())):
            if w not in index:
                visit(w)
                low[v] = min(low[v], low[w])
            elif w in on_stack:
                low[v] = min(low[v], index[w])
        if low[v] == index[v]:
            component: list[str] = []
            while True:
                w = stack.pop()
                on_stack.discard(w)
                component.append(w)
                if w == v:
                    break
            if len(component) > 1:
                found.append(sorted(component))

    for vertex in sorted(edges):
        if vertex not in index:
            visit(vertex)
    return found


def main() -> int:
    graph = build_graph()
    merged = {m: graph.top[m] | graph.lazy[m] for m in graph.modules}
    cycles = find_cycles(graph.top)
    print(f"modules: {len(graph.modules)}")
    print(f"top-level edges: {sum(map(len, graph.top.values()))}")
    print(f"lazy edges: {sum(map(len, graph.lazy.values()))}")
    print(f"import-time cycles: {len(cycles)}")
    for component in cycles:
        print("  " + " <-> ".join(component))
    print("strongly connected sizes incl. lazy: " + str(sorted((len(c) for c in find_cycles(merged)), reverse=True)))
    return 1 if cycles else 0


if __name__ == "__main__":
    raise SystemExit(main())
