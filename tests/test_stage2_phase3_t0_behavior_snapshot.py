"""فاز ۳ / T0 — ابزار مقایسهٔ رفتار: دو برداشت پیاپی باید بدون اختلاف باشند."""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TOOL = ROOT / "tools" / "behavior_snapshot.py"


def _run(*args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(TOOL), *args],
        cwd=ROOT, capture_output=True, text=True, encoding="utf-8", timeout=240,
    )


def test_two_captures_are_identical_and_cover_cli_api_and_html(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    for out in (a, b):
        res = _run("capture", str(out))
        assert res.returncode == 0, res.stdout + res.stderr

    res = _run("compare", str(a), str(b))
    assert res.returncode == 0, res.stdout

    cli = json.loads((a / "cli.json").read_text(encoding="utf-8"))
    assert len(cli["subcommands"]) == 42
    api = json.loads((a / "api.json").read_text(encoding="utf-8"))
    assert "_safe_cb_answer" in api["src.xgpedia.publishers.telegram_bot"]
    assert len(list((a / "html").glob("*.html"))) >= 26


def test_compare_reports_a_changed_and_a_missing_file(tmp_path: Path) -> None:
    a, b = tmp_path / "a", tmp_path / "b"
    for out in (a, b):
        (out / "html").mkdir(parents=True)
        (out / "cli.json").write_text("{}", encoding="utf-8")
    (b / "cli.json").write_text('{"x": 1}', encoding="utf-8")
    (a / "html" / "only_a.html").write_text("x", encoding="utf-8")

    res = _run("compare", str(a), str(b))
    assert res.returncode == 1
    assert "cli.json" in res.stdout and "only_a.html" in res.stdout
