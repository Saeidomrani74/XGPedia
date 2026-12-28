"""PERF-04: سنجه‌ها اجرا می‌شوند، خروجی ماشین‌خوان می‌دهند و درخت پروژه را تغییر نمی‌دهند."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ENCYCLOPEDIA = ROOT / "config" / "football_encyclopedia_fa.json"


def test_perf_bench_writes_results_without_touching_tracked_config(tmp_path: Path) -> None:
    before = ENCYCLOPEDIA.read_bytes()
    out = tmp_path / "bench.json"
    proc = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "perf_bench.py"), "perf10.normalize", "perf13",
         "--repeat", "1", "--min-time", "0.001", "--json", str(out)],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=120,
    )
    assert proc.returncode == 0, proc.stderr
    results = json.loads(out.read_text(encoding="utf-8"))["results"]
    assert set(results) == {"perf10.normalize_football_persian", "perf13.dixon_coles_matrix"}
    assert all(row["us_per_op"] > 0 for row in results.values())
    assert ENCYCLOPEDIA.read_bytes() == before
