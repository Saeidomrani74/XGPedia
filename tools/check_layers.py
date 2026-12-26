"""نگهبان مرزبندی لایه‌ها (ARCH-05). قواعد: `docs/ARCHITECTURE_LAYERS_FA.md`.

    python tools/check_layers.py                  # بررسی؛ کد خروج ۱ در صورت تخطی
    python tools/check_layers.py --write-baseline # ثبت خط پایهٔ تازه (فقط برای کاهش شمارش‌ها)
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASELINE = ROOT / "tools" / "layering_baseline.json"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.import_graph import build_graph, find_cycles  # noqa: E402

# رتبهٔ هر زیربسته یا ماژول سطح اول؛ import از رتبهٔ پایین‌تر به بالاتر «رو به بالا» است.
RANKS: dict[str, int] = {
    "config": 0, "normalization": 0,
    "db": 1, "core": 1, "analytics": 1,
    "providers": 2,
    "editorial": 3, "render": 3,
    "sync": 4, "sync_enrichments": 4, "today_workflow": 4, "workflows": 4, "daily": 4, "media": 4,
    "reports": 4, "layout_templates": 4, "design_masters": 4, "design_master_showcase": 4,
    "publishers": 5,
}
# هم‌سطح‌هایی که با وجود رتبه ممنوع‌اند (render داده را باید از بالا بگیرد).
ALSO_FORBIDDEN = {("render", "providers")}


def _layer(module: str) -> str | None:
    parts = module.split(".")
    return parts[2] if len(parts) > 2 else None  # خود `src` و `src.xgpedia` لایه نیستند


def upward_edges(root: Path) -> tuple[dict[str, list[str]], list[str]]:
    """برگشتی: یال‌های رو به بالا به تفکیک «لایه -> لایه»، و سایر تخطی‌ها."""
    graph = build_graph(root)
    problems = [f"import-time cycle: {' <-> '.join(c)}" for c in find_cycles(graph.top)]
    problems += [f"import from outside the package: {m} -> {t}" for m, t in graph.outside]
    problems += [
        f"unclassified module, add it to RANKS: {m}"
        for m in sorted(graph.modules) if _layer(m) is not None and _layer(m) not in RANKS
    ]
    found: dict[str, list[str]] = {}
    for module in sorted(graph.modules):
        for target in sorted(graph.top[module] | graph.lazy[module]):
            a, b = _layer(module), _layer(target)
            if a not in RANKS or b not in RANKS or a == b:
                continue
            if RANKS[a] < RANKS[b] or (a, b) in ALSO_FORBIDDEN:
                found.setdefault(f"{a} -> {b}", []).append(f"{module} -> {target}")
    return found, problems


def check(root: Path, baseline: dict[str, int]) -> list[str]:
    found, problems = upward_edges(root)
    for pair, edges in sorted(found.items()):
        allowed = baseline.get(pair, 0)
        if len(edges) > allowed:
            listing = "\n    ".join(edges)
            problems.append(f"upward imports {pair}: {len(edges)} > baseline {allowed}\n    {listing}")
    return problems


def load_baseline() -> dict[str, int]:
    return json.loads(BASELINE.read_text(encoding="utf-8"))


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    found, _ = upward_edges(ROOT)
    counts = {pair: len(edges) for pair, edges in found.items()}
    if args == ["--write-baseline"]:
        BASELINE.write_text(json.dumps(counts, indent=1, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
        print(f"baseline written: {sum(counts.values())} upward edges")
        return 0
    if args:
        print("usage: check_layers.py [--write-baseline]")
        return 2
    baseline = load_baseline()
    problems = check(ROOT, baseline)
    for pair, allowed in sorted(baseline.items()):
        print(f"{pair}: {counts.get(pair, 0)} (baseline {allowed})")
    print("\n".join(problems) if problems else "layering OK")
    return 1 if problems else 0


if __name__ == "__main__":
    raise SystemExit(main())
